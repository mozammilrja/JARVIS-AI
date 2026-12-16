"""Offline synthetic voice baseline. Neither opens a live audio device nor contacts a server."""

from __future__ import annotations

import hashlib
import io
import json
import platform
import time
import unicodedata
import wave
from pathlib import Path

import numpy as np
from jarvis.voice import models
from jarvis.voice.service import Endpoint

ROOT = Path(__file__).resolve().parents[1] / ".jarvis" / "poc" / "models"
RATE = models.RATE
FRAME = models.FRAME
FIXTURES = {
    "wake": "Hey Jarvis!",
    "en": "Please read my calendar for tomorrow.",
    "hi": "कल का मौसम कैसा रहेगा?",
    "hinglish": "मेरी meeting का time क्या है?",
}


def words(text: str) -> list[str]:
    return "".join(
        " " if unicodedata.category(c).startswith("P") else c
        for c in unicodedata.normalize("NFC", text).lower()
    ).split()


def error_rate(reference: list[str], hypothesis: list[str]) -> float:
    row = list(range(len(hypothesis) + 1))
    for i, word in enumerate(reference, 1):
        updated = [i]
        for j, token in enumerate(hypothesis, 1):
            updated.append(
                min(row[j] + 1, updated[-1] + 1, row[j - 1] + (token != word))
            )
        row = updated
    return round(row[-1] / len(reference), 4)


def fixture(language: str, text: str) -> tuple[bytes, dict]:
    voice = (
        "en_US-lessac-medium" if language in ("en", "wake") else "hi_IN-pratham-medium"
    )
    profile = models.VoiceProfile(name=voice, voice_model_id=voice)
    start = time.perf_counter()
    data, rate = models.synthesize(ROOT, profile, text)
    duration = time.perf_counter() - start
    samples = models.preprocess(data, rate)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "NONE"))
        wav.writeframes(bytes(RATE * 3) + samples + bytes(RATE * 2))
    buf.seek(0)
    with wave.open(buf, "rb") as wav:
        pcm = wav.readframes(wav.getnframes())
    return pcm, {
        "reference": text,
        "voice": voice,
        "wav_sha256": hashlib.sha256(buf.getvalue()).hexdigest(),
        "synthesis_ms": round(duration * 1000, 2),
        "rtf": round(duration * 2 * rate / len(data), 3),
        "utterance_ms": round(len(samples) / 32, 2),
    }


def boundaries(pcm: bytes, positive: bool) -> dict:
    detector = models.Detector(ROOT, models.VoiceConfig(), True)
    endpoint = Endpoint()
    amplitude = np.abs(np.frombuffer(pcm, dtype="<i2").astype(float))
    offsets = np.where(amplitude >= amplitude.max() * 0.02)[0]
    onset = offsets[0] / 16
    end = offsets[-1] / 16
    trigger = interrupt = finish = None
    costs = []
    for i in range(0, len(pcm) - FRAME + 1, FRAME):
        frame = pcm[i : i + FRAME]
        t = time.perf_counter()
        _, wake = detector.process(frame, True)
        costs.append((time.perf_counter() - t) * 1000)
        if wake and trigger is None:
            trigger = (i + FRAME) / 32
        probability = float(
            detector.vad.predict(np.frombuffer(frame, dtype="<i2"), frame_size=512)
        )
        endpoint.feed(probability)
        if endpoint.interrupt and interrupt is None:
            interrupt = (i + FRAME) / 32
        if endpoint.complete and finish is None:
            finish = (i + FRAME) / 32
    return {
        "expected_wake": positive,
        "detected": trigger is not None,
        "trigger_minus_end_ms": None
        if trigger is None
        else round(float(trigger - end), 2),
        "vad_interrupt_minus_onset_ms": None
        if interrupt is None
        else round(float(interrupt - onset), 2),
        "vad_endpoint_minus_end_ms": None
        if finish is None
        else round(float(finish - end), 2),
        "detector_p95_ms": round(float(np.percentile(costs, 95)), 3),
        "clip_s": len(pcm) / 32000,
    }


def main() -> None:
    metadata = {}
    audio = {}
    for lang, text in FIXTURES.items():
        audio[lang], metadata[lang] = fixture(lang, text)
        metadata[lang].update(boundaries(audio[lang], lang == "wake"))
    negative = [m for m in metadata.values() if not m["expected_wake"]]
    positive = [m for m in metadata.values() if m["expected_wake"]]
    summary = {
        "false_reject_ratio": sum(not x["detected"] for x in positive) / len(positive),
        "false_accepts": sum(x["detected"] for x in negative),
        "negative_seconds": sum(x["clip_s"] for x in negative),
    }
    results = {}
    for model in ("tiny", "base", "small"):
        scores = {}
        for lang in ("en", "hi", "hinglish"):
            config = models.VoiceConfig(whisper_model=model, language=lang)
            start = time.perf_counter()
            transcript = models.transcribe(ROOT, config, audio[lang])
            elapsed = (time.perf_counter() - start) * 1000
            ref = words(FIXTURES[lang])
            hyp = words(transcript.text)
            scores[lang] = {
                "text": transcript.text,
                "confident": transcript.confident,
                "stt_ms": round(elapsed, 2),
                "raw_wer": error_rate(ref, hyp),
                "cer": error_rate(list("".join(ref)), list("".join(hyp))),
            }
        results[model] = scores
    print(
        json.dumps(
            {
                "python": platform.python_version(),
                "os": platform.freedesktop_os_release()["PRETTY_NAME"],
                "mode": "CPU int8, 2 threads. Synthetic PCM only. First invocation per model includes loading.",
                "boundaries": "Offsets vs 2% peak amplitude. No live capture, WS, or output device timing.",
                "fixtures": metadata,
                "wake": summary,
                "stt": results,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
