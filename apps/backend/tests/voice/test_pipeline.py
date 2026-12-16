"""Deterministic in-memory PCM and WebSocket tests. Never open an OS audio device."""

from __future__ import annotations

import asyncio
import contextlib
import time
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from jarvis.ai.providers.base import ChatChunk
from jarvis.app import Services
from jarvis.errors import PolicyDenied
from jarvis.voice import models, pipewire, service
from jarvis.voice.models import VoiceConfig, VoiceProfile
from jarvis.voice.service import Endpoint
from tests.conftest import TOKEN, FakePlatform, FakeProvider

BASE = "/api/v1/voice"
SOCKET = "ws://127.0.0.1:8000/ws/v1/events"


def until(predicate: Callable[[], bool]) -> None:
    deadline = time.monotonic() + 3
    while not predicate():
        assert time.monotonic() < deadline
        time.sleep(0.005)


class Audio:
    """A deterministic 32 ms stream with a speech/silence switch."""

    def __init__(self) -> None:
        self.inputs: list[str | None] = []
        self.open = False
        self.speech = True
        self.wake = False
        self.playing = False
        self.played: list[bytes] = []
        self.hold = False
        self.frames = 0

    @contextlib.asynccontextmanager
    async def capture(self, cfg: VoiceConfig) -> AsyncIterator[Audio]:
        self.inputs.append(cfg.input)
        self.open = True
        try:
            yield self
        finally:
            self.open = False

    async def readexactly(self, size: int) -> bytes:
        await asyncio.sleep(0.002)
        self.frames += 1
        return (b"\x01" if self.speech else b"\0") * size

    def process(self, frame: bytes, armed: bool) -> tuple[float, float]:
        if armed and self.wake:
            self.wake = False
            return 0, 1
        return float(frame[0]), 0

    async def play(self, data: bytes, rate: int, device: str | None) -> None:
        self.played.append(data)
        assert rate == 22050
        self.playing = True
        try:
            if self.hold:
                await asyncio.Event().wait()
        finally:
            self.playing = False


@pytest.fixture(autouse=True)
def audio(monkeypatch: pytest.MonkeyPatch, services: Services) -> Audio:
    audio = Audio()
    root = services.voice.root
    (root / "whisper" / "small").mkdir(parents=True)
    (root / "piper").mkdir()
    for filename in ("config.json", "vocabulary.txt", "model.bin", "tokenizer.json"):
        (root / "whisper" / "small" / filename).touch()
    for ext in (".onnx", ".onnx.json"):
        (root / "piper" / f"en_demo{ext}").touch()

    async def devices() -> list[dict[str, str]]:
        return [{"id": "5", "name": "Synthetic", "kind": "input"}]

    monkeypatch.setattr(pipewire, "capture", audio.capture)
    monkeypatch.setattr(pipewire, "devices", devices)
    monkeypatch.setattr(pipewire, "play", audio.play)
    monkeypatch.setattr(models, "Detector", lambda *args: audio)
    monkeypatch.setattr(models, "transcribe", lambda *args: models.Transcript("test", "en"))
    monkeypatch.setattr(models, "synthesize", lambda root, profile, text: (text.encode(), 22050))
    return audio


def auth(ws: Any) -> None:
    ws.send_json({"type": "auth", "token": TOKEN})
    assert ws.receive_json()["type"] == "auth.ok"


def request_capture(client: TestClient, ws: Any, mode: str = "enable") -> str:
    status = client.post(f"{BASE}/control", json={"action": mode}).json()
    assert not status["mic_active"]
    sid = status["session_id"]
    ws.send_json({"type": "voice.indicator", "session_id": sid})
    return sid


def test_default_no_capture_or_hidden_start(client: TestClient, audio: Audio, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(service, "ACK_TIMEOUT", 0.05)
    status = client.get(f"{BASE}/status").json()
    assert not status["mic_active"] and not status["continuous"] and status["session_id"] is None
    with client.websocket_connect(SOCKET) as ws:
        auth(ws)
        client.post(f"{BASE}/control", json={"action": "enable"})
        ws.send_json({"type": "voice.indicator", "session_id": "stale"})
        until(lambda: client.get(f"{BASE}/status").json()["session_id"] is None)
    assert not audio.inputs and "indicator" in client.get(f"{BASE}/status").json()["error"]


def test_indicator_bound_to_connection(client: TestClient, audio: Audio) -> None:
    with client.websocket_connect(SOCKET) as second:
        auth(second)
        with client.websocket_connect(SOCKET) as ws:
            auth(ws)
            sid = request_capture(client, ws)
            until(lambda: audio.open)
            second.send_json({"type": "voice.indicator", "session_id": sid})
        until(lambda: not audio.open)
        assert client.get(f"{BASE}/status").json()["session_id"] is None


@pytest.mark.parametrize("stop", ["expired", "emergency", "socket", "mute"])
def test_guardian_teardown(client: TestClient, audio: Audio, stop: str, monkeypatch: pytest.MonkeyPatch) -> None:
    if stop == "expired":
        monkeypatch.setattr(service, "LEASE", 0.1)
    with client.websocket_connect(SOCKET) as ws:
        auth(ws)
        request_capture(client, ws)
        until(lambda: audio.open)
        if stop == "emergency":
            client.post("/api/v1/security/emergency-stop", json={"action": "engage"})
            assert client.post(f"{BASE}/control", json={"action": "ptt_start"}).status_code == 409
        elif stop == "mute":
            assert client.post(f"{BASE}/control", json={"action": "mute"}).json()["state"] == "muted"
            assert client.post(f"{BASE}/control", json={"action": "enable"}).status_code == 403
        elif stop == "socket":
            ws.send_json({"type": "voice.stop"})
        until(lambda: not audio.open)
        until(lambda: client.get(f"{BASE}/status").json()["session_id"] is None)
    assert not audio.played


def test_hot_switch_needs_new_indicator(client: TestClient, audio: Audio) -> None:
    with client.websocket_connect(SOCKET) as ws:
        auth(ws)
        first = request_capture(client, ws)
        until(lambda: audio.open)
        updated = client.post(f"{BASE}/control", json={"action": "configure", "config": {"input": "5"}}).json()
        assert not audio.open and updated["session_id"] != first
        ws.send_json({"type": "voice.indicator", "session_id": updated["session_id"]})
        until(lambda: audio.open)
        assert audio.inputs == [None, "5"]


def test_ptt_partial_final_audio_and_tools_disabled(
    client: TestClient, audio: Audio, provider: FakeProvider, platform: FakePlatform
) -> None:
    provider.script = [
        [
            ChatChunk(
                delta="Hello.", tool_calls=[{"function": {"name": "desktop.set_volume", "arguments": {"percent": 99}}}]
            ),
            ChatChunk(done=True),
        ]
    ]
    with client.websocket_connect(SOCKET) as ws:
        auth(ws)
        ws.send_json({"type": "subscribe", "topics": ["voice.*"]})
        assert ws.receive_json()["type"] == "subscribed"
        request_capture(client, ws, "ptt_start")
        until(lambda: audio.frames >= 30)
        client.post(f"{BASE}/control", json={"action": "ptt_end"})
        until(lambda: bool(audio.played))
        until(lambda: client.get(f"{BASE}/status").json()["session_id"] is None)
        events = []
        while True:
            ev = ws.receive_json()
            if ev.get("type") != "event":
                break
            events.append(ev["topic"])
            if ev["topic"] == "voice.state.changed" and not ev["payload"]["session_id"]:
                break
    assert "voice.transcript.partial" in events and "voice.transcript.final" in events
    assert "voice.audio.level" in events and "voice.tts.stopped" in events
    assert not audio.open and audio.played == [b"Hello."]
    assert provider.calls[0]["tools"] is None and platform.volume["percent"] == 40


def test_continuous_vad_barge_in_and_followup(client: TestClient, audio: Audio, provider: FakeProvider) -> None:
    provider.delay = 0.02
    provider.script = [
        [ChatChunk(delta="Sentence."), *[ChatChunk(delta=" More") for _ in range(100)], ChatChunk(done=True)]
    ]
    audio.hold = True
    audio.wake = True
    with client.websocket_connect(SOCKET) as ws:
        auth(ws)
        request_capture(client, ws)
        until(lambda: audio.frames >= 10)
        audio.speech = False
        until(lambda: audio.playing)
        audio.speech = True
        until(lambda: not audio.playing)
        until(lambda: client.get(f"{BASE}/status").json()["state"] == "listening")
        assert audio.open
        conversation = client.get("/api/v1/conversations").json()["conversations"][0]
        msgs = client.get("/api/v1/conversations/" + conversation["id"]).json()["messages"]
        assert msgs[-1]["status"] == "cancelled"
        audio.hold = False
        audio.speech = False
        until(lambda: len(audio.played) == 2)
        assert len(provider.calls) == 2 and audio.open


def test_profiles_validation_defaults_and_paths(client: TestClient, services: Services, tmp_path: Path) -> None:
    initial = {"name": "speaker", "voice_model_id": "en_demo", "is_default": True}
    for invalid in (
        {"speech_speed": 0.74},
        {"speech_speed": 2.01},
        {"voice_model_id": "../other"},
        {"engine": "unsafe"},
    ):
        assert client.post(f"{BASE}/profiles", json=initial | invalid).status_code == 422
    for index, speed in enumerate((0.75, 2)):
        result = client.post(f"{BASE}/profiles", json=initial | {"name": str(index), "speech_speed": speed})
        assert result.status_code == 201
    profiles = client.get(f"{BASE}/profiles").json()["profiles"]
    assert [p["is_default"] for p in profiles] == [False, True]
    symlink = services.voice.root / "piper" / "en_demo.onnx"
    symlink.unlink()
    symlink.symlink_to(tmp_path)
    assert client.post(f"{BASE}/profiles", json=initial).status_code == 404
    assert client.get(f"{BASE}/status").json()["models"]["piper"] == []


def test_invalid_config_missing_assets(client: TestClient, audio: Audio) -> None:
    for config in ({"input": "-p"}, {"wake_model": "../external"}, {"threshold": 0.9}, {"continuous": True}):
        assert client.post(f"{BASE}/control", json={"action": "configure", "config": config}).status_code == 422
    assert client.post(f"{BASE}/control", json={"action": "configure", "config": {"output": "5"}}).status_code == 404
    assert (
        client.post(f"{BASE}/control", json={"action": "configure", "config": {"whisper_model": "absent"}}).status_code
        == 200
    )
    assert client.post(f"{BASE}/control", json={"action": "ptt_start"}).status_code == 404
    assert not audio.inputs


def test_endpoint_hysteresis_and_language_routing() -> None:
    endpoint = Endpoint()
    for _ in range(2):
        endpoint.feed(0.8)
    assert not endpoint.interrupt
    endpoint.feed(0.8)
    assert endpoint.interrupt
    endpoint.feed(0.4)
    for _ in range(21):
        endpoint.feed(0.1)
    assert not endpoint.complete
    endpoint.feed(0.1)
    assert endpoint.complete
    assert models.language_of("मेरी meeting", "hi", 0.9) == "hinglish"
    assert models.language_of("नमस्ते", "hi", 0.9) == "hi"
    p = VoiceProfile(name="Selected", voice_model_id="hi_demo", language_code="hi")
    assert models.pick_profile("hinglish", [p], ["en_demo", "hi_demo"]) == p


async def test_remote_provider_denied(
    services: Services, provider: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(provider, "base_url", "https://localhost.example", raising=False)
    with pytest.raises(PolicyDenied):
        await services.chat.send_message("unused", "private", voice=True)
    assert not provider.calls
    services.db.close()
