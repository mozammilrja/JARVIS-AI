"""Native PipeWire I/O. Only typed node serials may reach a media command."""

from __future__ import annotations

import asyncio
import contextlib
import json
from collections.abc import AsyncIterator

from jarvis.errors import JarvisError, NotFound
from jarvis.security import safe_exec
from jarvis.voice.models import FRAME, RATE, VoiceConfig


async def devices() -> list[dict[str, str]]:
    results = []
    try:
        result = await safe_exec.run(["pw-dump"], limit_s=2, output_cap=4 * 1024 * 1024)
        if result.returncode or result.truncated:
            return []
        for node in json.loads(result.stdout):
            props = (node.get("info") or {}).get("props", {})
            role = {"Audio/Source": "input", "Audio/Sink": "output"}.get(props.get("media.class"))
            serial = str(props.get("object.serial"))
            if role and serial.isdigit():
                name = props.get("node.description") or props.get("node.name") or serial
                results.append(dict(kind=role, id=serial, name=str(name)))
    except (JarvisError, TimeoutError, OSError, ValueError):
        return []
    return results


def _args(rate: int, device: str | None) -> list[str]:
    args = ["--raw", "--latency", "20ms", "--channels", "1", "--format", "s16", "--rate", str(rate)]
    if device:
        args.extend(["--target", device])
    return [*args, "-"]


@contextlib.asynccontextmanager
async def capture(cfg: VoiceConfig) -> AsyncIterator[asyncio.StreamReader]:
    proc = await safe_exec.open_capture(["pw-record", *_args(RATE, cfg.input)])
    assert proc.stdout is not None
    try:
        yield proc.stdout
    except (asyncio.IncompleteReadError, TimeoutError) as exc:
        raise NotFound("Microphone disconnected or unavailable.") from exc
    finally:
        await safe_exec.terminate(proc, grace_s=0.02)


async def read_frame(stream: asyncio.StreamReader) -> bytes:
    return await asyncio.wait_for(stream.readexactly(FRAME), timeout=2)


async def play(audio: bytes, rate: int, device: str | None) -> None:
    result = await safe_exec.run(
        ["pw-play", *_args(rate, device)], stdin_data=audio, limit_s=3 + len(audio) / (2 * rate)
    )
    if result.returncode:
        raise NotFound("Audio output is unavailable.")
