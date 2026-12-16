"""SafeExecutor — the only subprocess path in the backend (SEC-003, SEC-009).

Rules enforced here (SECURITY-ARCHITECTURE.md, AGENTS.md §4):
* argv lists only — never a shell, never string interpolation;
* the executable's basename must be on an explicit allowlist and resolve on PATH;
* arguments are bounded (count, length) and may not contain NUL bytes;
* a scrubbed environment (no inherited secrets such as API keys);
* hard wall-clock timeout that kills the whole process group;
* stdout/stderr capped (excess is discarded and reported as truncated).
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import shutil
import signal
import subprocess
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from jarvis.errors import CapabilityUnsupported, PolicyDenied, ToolTimeout

ALLOWED_EXECUTABLES: frozenset[str] = frozenset(
    {
        # desktop / system (PlatformAdapter)
        "gtk-launch",
        "notify-send",
        "wpctl",
        "busctl",
        "systemctl",
        "xdg-open",
        "gdbus",
        "gsettings",
        # developer tools (Phase 7) — read-only or approval-gated subcommands only
        "git",
        "docker",
        "claude",
        "codex",
        "cursor",
        "code",
        "agy",
        "antigravity",
        # media / vision (Phases 3, 6)
        "ffmpeg",
        "pw-record",
        "pw-play",
        "pw-dump",
        "tesseract",
    }
)

ENV_PASSTHROUGH = (
    "PATH",
    "HOME",
    "USER",
    "LANG",
    "LC_ALL",
    "XDG_RUNTIME_DIR",
    "XDG_DATA_DIRS",
    "XDG_CURRENT_DESKTOP",
    "XDG_SESSION_TYPE",
    "DBUS_SESSION_BUS_ADDRESS",
    "WAYLAND_DISPLAY",
    "DISPLAY",
)

ChildProcess = asyncio.subprocess.Process
MAX_ARGS = 64
MAX_ARG_LEN = 8192
DEFAULT_OUTPUT_CAP = 1024 * 1024


@dataclass(frozen=True)
class ExecResult:
    returncode: int
    stdout: str
    stderr: str
    truncated: bool
    duration_ms: int


def validate_argv(
    argv: list[str], allowed: frozenset[str] = ALLOWED_EXECUTABLES, search_path: str | None = None
) -> str:
    """Returns the resolved executable path or raises."""
    if not argv:
        raise PolicyDenied("Empty command.")
    if len(argv) > MAX_ARGS:
        raise PolicyDenied("Too many arguments.")
    for a in argv:
        if not isinstance(a, str) or "\x00" in a or len(a) > MAX_ARG_LEN:
            raise PolicyDenied("Invalid argument.")
    exe = argv[0]
    if "/" in exe or exe not in allowed:
        raise PolicyDenied(f"Executable {exe!r} is not on the allowlist.", details={"executable": exe})
    resolved = shutil.which(exe, path=search_path)
    if resolved is None:
        raise CapabilityUnsupported(f"Executable {exe!r} is not available.")
    return resolved


def scrubbed_env(extra: Mapping[str, str] | None = None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k in ENV_PASSTHROUGH}
    env.setdefault("LANG", "C.UTF-8")
    if extra:
        env.update(extra)
    return env


async def _read_capped(stream: asyncio.StreamReader | None, cap: int) -> tuple[bytes, bool]:
    if stream is None:
        return b"", False
    buf = bytearray()
    truncated = False
    while chunk := await stream.read(65536):
        room = cap - len(buf)
        if room > 0:
            buf.extend(chunk[:room])
        if len(chunk) > room:
            truncated = True
    return bytes(buf), truncated


async def run(
    argv: list[str],
    *,
    limit_s: float = 10.0,
    cwd: Path | None = None,
    env: Mapping[str, str] | None = None,
    stdin_data: bytes | None = None,
    output_cap: int = DEFAULT_OUTPUT_CAP,
    allowed: frozenset[str] = ALLOWED_EXECUTABLES,
) -> ExecResult:
    resolved = validate_argv(argv, allowed, (env or {}).get("PATH"))
    started = time.monotonic()
    proc = await asyncio.create_subprocess_exec(
        resolved,
        *argv[1:],
        stdin=asyncio.subprocess.PIPE if stdin_data is not None else asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=str(cwd) if cwd else None,
        env=scrubbed_env(env),
        start_new_session=True,
    )

    async def _drive() -> tuple[tuple[bytes, bool], tuple[bytes, bool]]:
        if stdin_data is not None and proc.stdin is not None:
            proc.stdin.write(stdin_data)
            with contextlib.suppress(BrokenPipeError, ConnectionResetError):
                await proc.stdin.drain()
            proc.stdin.close()
        out, err = await asyncio.gather(_read_capped(proc.stdout, output_cap), _read_capped(proc.stderr, output_cap))
        await proc.wait()
        return out, err

    try:
        (out, t1), (err, t2) = await asyncio.wait_for(_drive(), limit_s)
    except (TimeoutError, asyncio.CancelledError) as exc:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGKILL)
        await proc.wait()
        if isinstance(exc, asyncio.CancelledError):
            raise
        raise ToolTimeout(f"{argv[0]} timed out after {limit_s:g}s.", details={"executable": argv[0]}) from exc
    return ExecResult(
        returncode=proc.returncode or 0,
        stdout=out.decode(errors="replace"),
        stderr=err.decode(errors="replace"),
        truncated=t1 or t2,
        duration_ms=int((time.monotonic() - started) * 1000),
    )


async def spawn_approved(argv: list[str], *, env: Mapping[str, str] | None = None) -> ChildProcess:
    """Start a long-lived child (MCP server, plugin) whose exact argv the user approved
    (POL-13). Still no shell, scrubbed env, own process group, bounded argv."""
    if not argv or len(argv) > MAX_ARGS or any("\x00" in a or len(a) > MAX_ARG_LEN for a in argv):
        raise PolicyDenied("Invalid command.")
    exe = argv[0] if "/" in argv[0] else shutil.which(argv[0], path=(env or {}).get("PATH"))
    if not exe or not await asyncio.to_thread(os.path.isfile, exe):
        raise CapabilityUnsupported(f"Executable {argv[0]!r} is not available.")
    return await asyncio.create_subprocess_exec(
        exe,
        *argv[1:],
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=scrubbed_env(env),
        start_new_session=True,
        limit=4 * 1024 * 1024,
    )


async def terminate(proc: ChildProcess, grace_s: float = 3.0) -> None:
    if proc.returncode is not None:
        return
    with contextlib.suppress(ProcessLookupError):
        os.killpg(proc.pid, signal.SIGTERM)
    try:
        await asyncio.wait_for(proc.wait(), grace_s)
    except TimeoutError:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGKILL)
        await proc.wait()


async def open_capture(argv: list[str]) -> ChildProcess:
    """The only long-lived PCM input. Caller owns the indicator lease and must terminate on exit."""
    resolved = validate_argv(argv, frozenset({"pw-record"}))
    return await asyncio.create_subprocess_exec(
        resolved,
        *argv[1:],
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        env=scrubbed_env(),
        start_new_session=True,
        limit=32768,
    )


def filter_pcm(pcm: bytes, rate: int, denoise: bool) -> bytes:
    """Bound mono PCM input and output by sample count. Only callable on the voice worker thread."""
    if not 8000 <= rate <= 96000 or len(pcm) > rate * 2 * 31:
        raise PolicyDenied("Audio rate or clip length outside limits.")
    filters = "highpass=f=70,afftdn=nf=-25" if denoise else "highpass=f=70"
    argv = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-f",
        "s16le",
        "-ac",
        "1",
        "-ar",
        str(rate),
        "-i",
        "pipe:0",
        "-af",
        filters,
        "-ar",
        "16000",
        "-f",
        "s16le",
        "-t",
        "31",
        "pipe:1",
    ]
    argv[0] = validate_argv(argv)
    try:
        return subprocess.run(
            argv,
            input=pcm,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=scrubbed_env(),
            check=True,
            timeout=5,
        ).stdout
    except subprocess.TimeoutExpired as exc:
        raise ToolTimeout("Voice preprocessing timed out.") from exc
