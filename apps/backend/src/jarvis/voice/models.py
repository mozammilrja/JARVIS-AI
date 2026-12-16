"""Offline voice assets and bounded PCM transforms. No model IDs are repository URLs."""

from __future__ import annotations

import importlib.util
import math
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from jarvis.errors import NotFound
from jarvis.security.safe_exec import filter_pcm

IDENTIFIER = r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}$"
Asset = Annotated[str, Field(pattern=IDENTIFIER)]
Device = Annotated[str, Field(pattern=r"^[0-9]{1,20}$")]
Language = Literal["en", "hi", "hinglish"]
FRAME = 1024  # 512 signed 16-bit samples
RATE = 16000


class VoiceConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    input: Device | None = None
    output: Device | None = None
    threshold: float = Field(default=0.5, ge=0.3, le=0.8)
    wake_model: Asset = "hey_jarvis"
    whisper_model: Asset = "small"
    language: Literal["auto", "hi", "en", "hinglish"] = "auto"
    noise_suppression: bool = False


class VoiceProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    id: Asset | None = None
    name: str = Field(min_length=1, max_length=80)
    engine: Literal["piper"] = "piper"
    voice_model_id: Asset
    language_code: Language = "en"
    speech_speed: float = Field(default=1, ge=0.75, le=2)
    is_default: bool = False


def asset(root: Path, kind: str, name: str) -> Path:
    """Only accept locally provisioned assets; never follow a link out of model storage."""
    if not re.fullmatch(IDENTIFIER, name):
        raise NotFound("Invalid voice model name.")
    folder = root / kind
    base = folder / name
    if kind == "whisper":
        files = [base / file for file in ("config.json", "model.bin", "tokenizer.json", "vocabulary.txt")]
    else:
        base = folder / f"{name}.onnx"
        files = [base]
        if kind == "piper":
            files.append(folder / f"{name}.onnx.json")
    if (
        root.is_symlink()
        or folder.is_symlink()
        or base.is_symlink()
        or any(p.is_symlink() or not p.is_file() for p in files)
        or (kind == "whisper" and any(p.is_symlink() for p in base.iterdir()))
    ):
        raise NotFound(f"Install the local {kind} model '{name}' in JARVIS model storage.")
    return base


def inventory(root: Path) -> dict[str, list[str]]:
    items: dict[str, list[str]] = {"wake": [], "whisper": [], "piper": []}
    if importlib.util.find_spec("openwakeword"):
        items["wake"].append("hey_jarvis")
    for kind in ("wakeword", "piper", "whisper"):
        folder = root / kind
        if root.is_symlink() or folder.is_symlink() or not folder.is_dir():
            continue
        for p in sorted(folder.iterdir()):
            if kind != "whisper" and p.suffix != ".onnx":
                continue
            name = p.name if kind == "whisper" else p.stem
            try:
                asset(root, kind, name)
            except NotFound:
                continue
            key = "wake" if kind == "wakeword" else kind
            if name not in items[key]:
                items[key].append(name)
    return items


def preprocess(pcm: bytes, rate: int = RATE, denoise: bool = False) -> bytes:
    samples = np.frombuffer(filter_pcm(pcm, rate, denoise), dtype="<i2").astype(np.float32)
    if not samples.size:
        return b""
    rms = math.sqrt(float(np.mean(samples * samples)))
    return np.clip(samples * min(8, 3276.8 / max(rms, 1)), -32768, 32767).astype("<i2").tobytes()


class Detector:
    """Silero uses 512 samples per window. openWakeWord needs 1280."""

    def __init__(self, root: Path, cfg: VoiceConfig, continuous: bool):
        import openwakeword

        self.vad = openwakeword.VAD()
        self.pending = bytearray()
        self.wake = None
        self.hits = 0
        self.threshold = cfg.threshold
        if continuous:
            path = (
                openwakeword.models["hey_jarvis"]["model_path"]
                if cfg.wake_model == "hey_jarvis"
                else str(asset(root, "wakeword", cfg.wake_model))
            )
            self.wake = openwakeword.Model([path])

    def process(self, frame: bytes, armed: bool) -> tuple[float, float]:
        samples = np.frombuffer(frame, dtype="<i2")
        if not armed:
            self.pending.clear()
            self.hits = 0
            return float(self.vad.predict(samples, frame_size=512)), 0
        self.pending.extend(frame)
        if self.wake and len(self.pending) >= 2560:
            block = bytes(self.pending[:2560])
            del self.pending[:2560]
            value = float(max(self.wake.predict(np.frombuffer(block, dtype="<i2")).values()))
            self.hits = self.hits + 1 if value >= self.threshold else 0
            if self.hits >= 2:
                self.hits = 0
                self.vad.reset_states()
                return 0, value
        return 0, 0


@dataclass(frozen=True)
class Transcript:
    text: str
    language: str
    confident: bool = True


def language_of(text: str, detected: str, confidence: float) -> str:
    mixed = re.search("[\u0900-\u097f]", text) and re.search("[a-zA-Z]", text)
    if mixed or confidence < 0.75 or detected not in ("hi", "en"):
        return "hinglish"
    return detected


@lru_cache(maxsize=1)
def _whisper(path: Path) -> Any:
    from faster_whisper import WhisperModel

    return WhisperModel(str(path), device="cpu", compute_type="int8", cpu_threads=2, local_files_only=True)


def transcribe(root: Path, cfg: VoiceConfig, pcm: bytes, partial: bool = False) -> Transcript:
    model = _whisper(asset(root, "whisper", cfg.whisper_model))
    if not partial:
        pcm = preprocess(pcm, denoise=cfg.noise_suppression)
    language = None if cfg.language == "auto" else ("hi" if cfg.language == "hinglish" else cfg.language)
    segments, info = model.transcribe(
        np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768,
        beam_size=1 if partial else 5,
        language=language,
        condition_on_previous_text=False,
        initial_prompt="Mera calendar check karo." if cfg.language == "hinglish" else None,
        temperature=0.0 if partial else [0.0, 0.2, 0.4],
    )
    parts = list(segments)
    text = "".join(s.text for s in parts).strip()
    confident = bool(text) and all(s.avg_logprob >= -1 and s.no_speech_prob <= 0.6 for s in parts)
    detected = language_of(text, info.language, info.language_probability) if cfg.language == "auto" else cfg.language
    return Transcript(text, detected, confident)


def pick_profile(language: str, profiles: list[VoiceProfile], installed: list[str]) -> VoiceProfile | None:
    languages = [language] if language != "hinglish" else ["hinglish", "hi", "en"]
    for lang in languages:
        choices = [p for p in profiles if p.language_code == lang and p.voice_model_id in installed]
        if choices:
            return max(choices, key=lambda p: p.is_default)
        for model in installed:
            if model.startswith(lang + "_"):
                return VoiceProfile(name=model, language_code=lang, voice_model_id=model)
    return None


@lru_cache(maxsize=1)
def _piper(path: Path) -> Any:
    from piper_tts import PiperVoice

    return PiperVoice.load(path)


def synthesize(root: Path, profile: VoiceProfile, text: str) -> tuple[bytes, int]:
    from piper_tts import SynthesisConfig

    voice = _piper(asset(root, "piper", profile.voice_model_id))
    if voice.config.phoneme_type.value != "espeak":
        raise NotFound("Choose an offline eSpeak-based Piper voice.")
    cfg = SynthesisConfig(length_scale=1 / profile.speech_speed)
    audio = b"".join(c.audio_int16_bytes for c in voice.synthesize(text, syn_config=cfg))
    return audio, voice.config.sample_rate


def unload_models() -> None:
    _piper.cache_clear()
    _whisper.cache_clear()
