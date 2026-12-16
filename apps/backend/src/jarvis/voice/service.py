"""One opt-in voice session per backend, owned by a live indicator socket."""

from __future__ import annotations

import asyncio
import contextlib
import math
import re
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, ValidationError

from jarvis.ai.chat import ChatService
from jarvis.errors import JarvisError, NotFound, PolicyDenied, ValidationFailed
from jarvis.security.audit import AuditLog
from jarvis.util import new_id, now_iso
from jarvis.voice import models, pipewire
from jarvis.voice.models import RATE, VoiceConfig, VoiceProfile

ACK_TIMEOUT = 1.0
LEASE = 3.0
CAP_BYTES = 30 * RATE * 2
PRE_ROLL_BYTES = 9600


class Control(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["enable", "stop", "ptt_start", "ptt_end", "barge_in", "mute", "unmute", "configure"]
    config: VoiceConfig | None = None


class Endpoint:
    """Hysteresis, endpoint silence and continuous speech interrupt thresholds."""

    def __init__(self) -> None:
        self.spoken = False
        self.silence = 0
        self.barge_frames = 0

    def feed(self, probability: float) -> None:
        if probability >= 0.5:
            self.spoken = True
        self.silence = self.silence + 1 if probability < 0.35 else 0
        self.barge_frames = self.barge_frames + 1 if probability >= 0.75 else 0

    @property
    def complete(self) -> bool:
        return self.spoken and self.silence >= 22

    @property
    def interrupt(self) -> bool:
        return self.barge_frames >= 3


class VoiceService:
    def __init__(self, root: Path, chat: ChatService, audit: AuditLog):
        self.root = root
        self.chat = chat
        self.audit = audit
        self.bus = chat.bus
        self.estop = chat.estop
        self.cfg = VoiceConfig()
        self.session_id: str | None = None
        self.owner: str | None = None
        self.last_ack = 0.0
        self.ack = asyncio.Event()
        self.state = "idle"
        self.error: str | None = None
        self.continuous = False
        self.mic = False
        self.release = False
        self.session: asyncio.Task[None] | None = None
        self.turn: asyncio.Task[None] | None = None
        self.conversation_id: str | None = None
        self.lock = asyncio.Lock()
        self.frames = ThreadPoolExecutor(1, thread_name_prefix="voice-frames")
        self.stt = ThreadPoolExecutor(1, thread_name_prefix="voice-stt")
        self.tts = ThreadPoolExecutor(1, thread_name_prefix="voice-tts")
        self.idle_timer: asyncio.TimerHandle | None = None

    async def restore(self) -> None:
        try:
            self.cfg = VoiceConfig.model_validate(await self.chat.models.get_setting("voice.config", {}))
        except ValidationError:
            self.error = "Invalid saved device settings. Voice defaults restored."

    async def close(self) -> None:
        await self.stop()
        if self.idle_timer:
            self.idle_timer.cancel()
        for pool in (self.frames, self.stt, self.tts):
            pool.shutdown(wait=False, cancel_futures=True)
        models.unload_models()

    async def profiles(self) -> list[VoiceProfile]:
        rows = await self.chat.db.fetchall("SELECT * FROM voice_profiles WHERE engine='piper' ORDER BY name")
        return [
            VoiceProfile.model_validate(
                {**{k: r[k] for k in VoiceProfile.model_fields}, "is_default": bool(r["is_default"])}
            )
            for r in rows
        ]

    async def save(self, profile: VoiceProfile) -> VoiceProfile:
        await asyncio.to_thread(models.asset, self.root, "piper", profile.voice_model_id)
        if not profile.id:
            profile = profile.model_copy(update={"id": new_id()})
        sql = (
            "INSERT INTO voice_profiles(id,name,engine,voice_model_id,language_code,speech_speed,is_default,created_at)"
            " VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,"
            "voice_model_id=excluded.voice_model_id,language_code=excluded.language_code,"
            "speech_speed=excluded.speech_speed,is_default=excluded.is_default"
        )
        commands = []
        if profile.is_default:
            commands.append(("UPDATE voice_profiles SET is_default=0 WHERE language_code=?", (profile.language_code,)))
        commands.append(
            (
                sql,
                (
                    profile.id,
                    profile.name,
                    profile.engine,
                    profile.voice_model_id,
                    profile.language_code,
                    profile.speech_speed,
                    int(profile.is_default),
                    now_iso(),
                ),
            )
        )
        try:
            await self.chat.db.transaction(commands)
        except sqlite3.IntegrityError as exc:
            raise ValidationFailed("Choose a unique voice name.") from exc
        return profile

    def status(self) -> dict[str, Any]:
        return {
            "state": "muted" if self.estop.engaged else self.state,
            "mic_active": self.mic,
            "continuous": self.continuous,
            "error": self.error,
            "session_id": self.session_id,
            "config": self.cfg.model_dump(),
        }

    def change(self, state: str) -> None:
        self.state = state
        self.bus.publish("voice.state.changed", self.status())

    def acknowledge(self, sid: str, connection: str) -> None:
        if sid == self.session_id and self.owner in (None, connection) and not self.estop.engaged:
            self.owner = connection
            self.last_ack = time.monotonic()
            self.ack.set()

    def disconnect(self, connection: str) -> None:
        if self.owner == connection and self.session:
            self.error = "Indicator disconnected. Voice stopped."
            self.session.cancel()

    async def stop(self) -> None:
        if self.session:
            self.session.cancel()
            await asyncio.gather(self.session, return_exceptions=True)

    async def control(self, command: Control) -> dict[str, Any]:
        async with self.lock:
            action = command.action
            if action in ("stop", "mute"):
                await self.stop()
                if action == "mute":
                    self.change("muted")
                return self.status()
            if action == "ptt_end":
                if not self.continuous:
                    self.release = True
                return self.status()
            self.estop.guard()
            if action == "unmute":
                if self.state == "muted":
                    self.change("idle")
                return self.status()
            if action == "barge_in":
                if self.turn:
                    self.turn.cancel()
                return self.status()
            if action == "configure":
                if not command.config:
                    raise ValidationFailed("Voice configuration required.")
                cfg = command.config
                if cfg.input or cfg.output:
                    devices = await pipewire.devices()
                    for kind, serial in (("input", cfg.input), ("output", cfg.output)):
                        if serial and not any(d["id"] == serial and d["kind"] == kind for d in devices):
                            raise NotFound("Select a connected audio device.")
                if cfg.wake_model != "hey_jarvis":
                    await asyncio.to_thread(models.asset, self.root, "wakeword", cfg.wake_model)
                restart = self.continuous and self.session is not None
                await self.stop()
                await self.chat.models.set_setting("voice.config", cfg.model_dump(), "voice")
                self.cfg = cfg
                if not restart:
                    self.change(self.state)
                    return self.status()
                action = "enable"
            if self.state == "muted":
                raise PolicyDenied("Unmute before starting voice.")
            await self.stop()
            await asyncio.to_thread(models.asset, self.root, "whisper", self.cfg.whisper_model)
            await self.audit.record(
                correlation_id=new_id(),
                actor="user",
                event_type="voice.capture.requested",
                risk_tier="medium",
                outcome="allowed",
                details={"activation": action},
            )
            self.estop.guard()
            self.ack.clear()
            self.release = False
            self.continuous = action == "enable"
            self.error = None
            self.conversation_id = None
            self.session_id = new_id()
            self.session = asyncio.create_task(self._run(), name="voice-session")
            self.session.add_done_callback(self._ended)
            self.estop.track(self.session)
            self.change("idle" if self.continuous else "listening")
            return self.status()

    def _ended(self, task: asyncio.Task[None]) -> None:
        if task is not self.session:
            return
        self.session = self.session_id = self.owner = None
        self.continuous = self.mic = False
        self.change("idle")
        self._schedule_unload()

    def _schedule_unload(self) -> None:
        if self.idle_timer:
            self.idle_timer.cancel()
        self.idle_timer = asyncio.get_running_loop().call_later(300, models.unload_models)

    async def _run(self) -> None:
        try:
            try:
                await asyncio.wait_for(self.ack.wait(), ACK_TIMEOUT)
            except TimeoutError:
                self.error = "No visible microphone indicator. Voice stopped."
                return
            worker = asyncio.create_task(self._capture())
            try:
                while not worker.done():
                    remaining = LEASE - (time.monotonic() - self.last_ack)
                    if remaining <= 0:
                        self.error = "Microphone indicator expired. Voice stopped."
                        return
                    await asyncio.wait([worker], timeout=remaining)
                await worker
            finally:
                worker.cancel()
                await asyncio.gather(worker, return_exceptions=True)
        except ImportError:
            self.error = "Install the JARVIS voice dependencies to enable offline speech."
        except JarvisError as exc:
            self.error = exc.message
        except Exception:
            self.error = "Voice failed. Check PipeWire devices, FFmpeg and local models."

    async def _capture(self) -> None:
        loop = asyncio.get_running_loop()
        detector = await loop.run_in_executor(self.frames, models.Detector, self.root, self.cfg, self.continuous)
        if self.release or self.estop.engaged or time.monotonic() - self.last_ack >= LEASE:
            return
        partial: asyncio.Task[None] | None = None
        try:
            self.mic = True
            self.change(self.state)
            async with pipewire.capture(self.cfg) as stream:
                utterance = bytearray()
                preroll = bytearray()
                endpoint = Endpoint()
                deadline = 0.0
                next_partial = 0.8
                refractory = 0.0
                count = 0
                while not self.release:
                    frame = await pipewire.read_frame(stream)
                    now = time.monotonic()
                    count += 1
                    preroll.extend(frame)
                    del preroll[:-PRE_ROLL_BYTES]
                    probability, wake = await loop.run_in_executor(
                        self.frames, detector.process, frame, self.state == "idle"
                    )
                    if count % 3 == 0:
                        rms = math.sqrt(float(np.mean(np.frombuffer(frame, dtype="<i2").astype(np.float32) ** 2)))
                        self.bus.publish(
                            "voice.audio.level",
                            {"rms_db": 20 * math.log10(max(1, rms) / 32768), "vad_speech_prob": probability},
                        )
                    if self.turn:
                        endpoint.feed(probability)
                        interrupt = self.state == "speaking" and endpoint.interrupt
                        if interrupt:
                            self.turn.cancel()
                        if not self.turn.done() and not interrupt:
                            continue
                        with contextlib.suppress(asyncio.CancelledError):
                            await self.turn
                        self.turn = None
                        endpoint = Endpoint()
                        deadline = now + 8
                        self.change("listening")
                        if interrupt:
                            utterance.extend(preroll)
                            endpoint.feed(probability)
                        continue
                    if self.state == "idle":
                        if wake and now >= refractory:
                            self.bus.publish(
                                "voice.wake_word.detected",
                                {"wake_word": self.cfg.wake_model, "confidence": wake, "timestamp": now_iso()},
                            )
                            refractory = now + 2
                            deadline = now + 5
                            utterance.extend(preroll)
                            self.change("listening")
                        continue
                    endpoint.feed(probability)
                    utterance.extend(frame)
                    if self.continuous and not endpoint.spoken and now >= deadline:
                        utterance.clear()
                        endpoint = Endpoint()
                        self.change("idle")
                        continue
                    if len(utterance) >= CAP_BYTES or (self.continuous and endpoint.complete):
                        if not self.continuous:
                            break
                        if partial:
                            partial.cancel()
                        self.turn = asyncio.create_task(self._reply(bytes(utterance)))
                        utterance.clear()
                        endpoint = Endpoint()
                        next_partial = 0.8
                    elif (
                        endpoint.spoken
                        and len(utterance) >= next_partial * RATE * 2
                        and (not partial or partial.done())
                    ):
                        next_partial += 0.8
                        partial = asyncio.create_task(self._partial(bytes(utterance)))
            self.mic = False
            if partial:
                partial.cancel()
            if endpoint.spoken:
                self.turn = asyncio.create_task(self._reply(bytes(utterance)))
                await self.turn
            else:
                self.error = "No speech detected."
        finally:
            self.mic = False
            for work in (partial, self.turn):
                if work:
                    work.cancel()
                    await asyncio.gather(work, return_exceptions=True)
            self.turn = None

    async def _partial(self, pcm: bytes) -> None:
        with contextlib.suppress(Exception):
            result = await asyncio.get_running_loop().run_in_executor(
                self.stt, models.transcribe, self.root, self.cfg, pcm, True
            )
            if result.text:
                self.bus.publish("voice.transcript.partial", {"text": result.text, "language": result.language})

    async def _reply(self, pcm: bytes) -> None:
        self.change("transcribing")
        result = await asyncio.get_running_loop().run_in_executor(self.stt, models.transcribe, self.root, self.cfg, pcm)
        if not result.confident:
            self.error = "Speech unclear. Please repeat."
            return
        self.error = None
        self.bus.publish(
            "voice.transcript.final", {"text": result.text, "language": result.language, "duration_ms": len(pcm) // 32}
        )
        self.change("thinking")
        if not self.conversation_id:
            self.conversation_id = (await self.chat.create_conversation("Voice conversation", "concise"))["id"]
        cid = self.conversation_id
        sub = self.bus.subscribe(["chat.stream.*"])
        try:
            turn = await self.chat.send_message(cid, result.text, voice=True)
            models_available = await asyncio.to_thread(models.inventory, self.root)
            profile = models.pick_profile(result.language, await self.profiles(), models_available["piper"])
            pending = ""
            async with asyncio.timeout(180):
                while True:
                    event = await sub.get()
                    if event.payload.get("message_id") != turn["assistant_message_id"]:
                        continue
                    if event.topic == "chat.stream.delta":
                        pending += event.payload["delta"]
                        if profile and (pending.rstrip().endswith((".", "!", "?", "।")) or len(pending.split()) >= 25):
                            await self._speak(profile, pending)
                            pending = ""
                    elif event.topic == "chat.stream.completed":
                        if not profile:
                            self.error = "No matching Piper voice. Read the reply in chat."
                        elif pending.strip():
                            await self._speak(profile, pending)
                        break
                    elif event.topic in ("chat.stream.error", "chat.stream.cancelled"):
                        self.error = "Voice reply interrupted. Check the chat conversation."
                        break
        finally:
            self.bus.unsubscribe(sub)
            await self.chat.cancel(cid)
            self._schedule_unload()

    async def _speak(self, profile: VoiceProfile, text: str) -> None:
        text = re.sub(r"```.*?(?:```|$)", "code shown in chat", text, flags=re.S)
        text = re.sub(r"https?://\S+|[`*_#]", "", text).strip()
        if not text:
            return
        uid = new_id()
        reason = "cancelled"
        try:
            pcm, rate = await asyncio.get_running_loop().run_in_executor(
                self.tts, models.synthesize, self.root, profile, text[:800]
            )
            self.change("speaking")
            self.bus.publish(
                "voice.tts.started", {"profile_id": profile.id or profile.voice_model_id, "utterance_id": uid}
            )
            await pipewire.play(pcm, rate, self.cfg.output)
            reason = "completed"
        except asyncio.CancelledError:
            if self.continuous and not self.estop.engaged:
                reason = "barge_in"
            raise
        except Exception:
            self.error = "Speech output unavailable. Read the reply in chat."
        finally:
            self.bus.publish("voice.tts.stopped", {"utterance_id": uid, "reason": reason})
