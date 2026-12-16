from __future__ import annotations

import asyncio
import hashlib
import math
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from jarvis.ai.providers.base import ChatChunk, LLMProvider, ModelInfo
from jarvis.app import build_services, create_app
from jarvis.config import Settings
from jarvis.desktop.platform import DesktopApp, PlatformAdapter

TOKEN = "t" * 43


class FakeProvider(LLMProvider):
    """Deterministic scripted provider for isolated tests (real Ollama is covered by integration tests)."""

    provider_id = "fake"
    provider_type = "ollama"
    is_local = True

    def __init__(self) -> None:
        self.script: list[list[ChatChunk]] = []
        self.calls: list[dict[str, Any]] = []
        self.delay = 0.0
        self.embed_calls = 0
        self.embed_offline = False

    async def health(self) -> dict[str, Any]:
        return {"online": True, "version": "fake", "loaded_models": []}

    async def list_models(self) -> list[ModelInfo]:
        return [
            ModelInfo(name="qwen2.5:3b", provider_id="fake", capabilities=("completion", "tools")),
            ModelInfo(name="nomic-embed-text:latest", provider_id="fake", capabilities=("embedding",)),
        ]

    async def chat_stream(
        self,
        model: str,
        messages: list[dict[str, Any]],
        *,
        tools: Any = None,
        options: Any = None,
        keep_alive: Any = None,
    ) -> AsyncIterator[ChatChunk]:
        self.calls.append({"model": model, "messages": messages, "tools": tools})
        round_ = self.script.pop(0) if self.script else [ChatChunk(delta="ok"), ChatChunk(done=True)]
        for chunk in round_:
            if self.delay:
                await asyncio.sleep(self.delay)
            yield chunk

    async def embed(self, model: str, texts: list[str]) -> list[list[float]]:
        """Deterministic hashed bag-of-words vectors (unit length) so vector search is testable."""
        self.embed_calls += 1
        if self.embed_offline:
            from jarvis.errors import ProviderOffline

            raise ProviderOffline("fake offline")
        out = []
        for t in texts:
            v = [0.0] * 768
            for w in t.lower().split():
                v[int(hashlib.sha256(w.strip(".,!?").encode()).hexdigest(), 16) % 768] += 1.0
            n = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / n for x in v])
        return out

    async def unload(self, model: str) -> None:
        return None


class FakePlatform(PlatformAdapter):
    platform_id = "fake"

    def __init__(self) -> None:
        self.launched: list[str] = []
        self.volume = {"percent": 40, "muted": False}

    def capabilities(self) -> dict[str, bool]:
        return {
            "apps.discover": True,
            "apps.launch": True,
            "notify": True,
            "audio.volume": True,
            "display.brightness": False,
            "power.actions": True,
        }

    def describe(self) -> dict[str, Any]:
        return {"platform": "fake", "capabilities": self.capabilities()}

    def discover_apps(self) -> list[DesktopApp]:
        return [
            DesktopApp("org.gnome.Calculator.desktop", "Calculator", "gnome-calculator", None, (), "x"),
            DesktopApp("firefox.desktop", "Firefox", "firefox", None, (), "x"),
        ]

    async def launch_app(self, desktop_id: str) -> dict[str, Any]:
        self.launched.append(desktop_id)
        return {"launched": desktop_id}

    async def notify(self, title: str, body: str) -> None:
        return None

    async def get_volume(self) -> dict[str, Any]:
        return dict(self.volume)

    async def set_volume(self, percent: int | None, mute: bool | None) -> dict[str, Any]:
        if percent is not None:
            self.volume["percent"] = percent
        if mute is not None:
            self.volume["muted"] = mute
        return dict(self.volume)

    async def set_brightness(self, percent: int) -> dict[str, Any]:
        raise AssertionError("should be blocked by capability check")

    async def power_action(self, action: str) -> None:
        self.power = action


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    root = tmp_path / "approved"
    root.mkdir()
    (root / "notes.md").write_text("hello jarvis")
    return root


@pytest.fixture
def settings(tmp_path: Path, workspace: Path) -> Settings:
    base = tmp_path / "xdg"
    return Settings(
        data_dir=base / "data",
        config_dir=base / "config",
        cache_dir=base / "cache",
        state_dir=base / "state",
        approved_fs_roots=(workspace,),
        metrics_interval_s=0.2,
        mutating_rate_per_min=1000,
    )


@pytest.fixture
def provider() -> FakeProvider:
    return FakeProvider()


@pytest.fixture
def platform() -> FakePlatform:
    return FakePlatform()


@pytest.fixture
def services(settings: Settings, provider: FakeProvider, platform: FakePlatform):  # type: ignore[no-untyped-def]
    return build_services(settings, provider=provider, platform=platform)


@pytest.fixture
def client(settings: Settings, services):  # type: ignore[no-untyped-def]
    app = create_app(settings, TOKEN, services=services, start_background=False)
    with TestClient(app, base_url="http://127.0.0.1:8000") as c:
        c.headers["Authorization"] = f"Bearer {TOKEN}"
        yield c
