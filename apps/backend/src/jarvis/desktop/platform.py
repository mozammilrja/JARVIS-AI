"""Platform desktop adapters (COMPUTER-CONTROL.md, CROSS-PLATFORM-STRATEGY.md, ADR-007).

``PlatformAdapter`` is the port every OS implements. ``LinuxGnomeAdapter`` uses only
user-level, supported interfaces: .desktop discovery + ``gtk-launch``, PipeWire
``wpctl``, logind ``Session.SetBrightness``, ``notify-send``, logind power methods,
and xdg-desktop-portal capability probing. No root, no shell strings: every
subprocess receives an argv list.
"""

from __future__ import annotations

import asyncio
import configparser
import logging
import os
import re
import shutil
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jarvis.errors import CapabilityUnsupported, ToolFailed

log = logging.getLogger(__name__)

_DESKTOP_ID_RE = re.compile(r"^[A-Za-z0-9._-]+\.desktop$")
_FIELD_CODE_RE = re.compile(r"%[fFuUdDnNickvm]")


@dataclass(frozen=True)
class DesktopApp:
    desktop_id: str
    name: str
    exec_path: str
    icon: str | None
    categories: tuple[str, ...]
    source: str


async def run_argv(argv: list[str], limit_s: float = 10.0) -> tuple[int, str, str]:
    """Run a fixed argv (never through a shell) and capture output."""
    if not argv or shutil.which(argv[0]) is None:
        raise CapabilityUnsupported(f"Executable {argv[0] if argv else ''!r} is not available.")
    proc = await asyncio.create_subprocess_exec(
        *argv,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        out, err = await asyncio.wait_for(proc.communicate(), limit_s)
    except TimeoutError:
        proc.kill()
        await proc.wait()
        raise
    return proc.returncode or 0, out.decode(errors="replace"), err.decode(errors="replace")


class PlatformAdapter(ABC):
    platform_id: str = "unknown"

    @abstractmethod
    def capabilities(self) -> dict[str, bool]: ...

    @abstractmethod
    def describe(self) -> dict[str, Any]: ...

    @abstractmethod
    def discover_apps(self) -> list[DesktopApp]: ...

    @abstractmethod
    async def launch_app(self, desktop_id: str) -> dict[str, Any]: ...

    @abstractmethod
    async def notify(self, title: str, body: str) -> None: ...

    @abstractmethod
    async def get_volume(self) -> dict[str, Any]: ...

    @abstractmethod
    async def set_volume(self, percent: int | None, mute: bool | None) -> dict[str, Any]: ...

    @abstractmethod
    async def set_brightness(self, percent: int) -> dict[str, Any]: ...

    @abstractmethod
    async def power_action(self, action: str) -> None: ...


class UnsupportedPlatformAdapter(PlatformAdapter):
    """Placeholder for Windows/macOS until their adapters land (ADR-007); every action reports unsupported."""

    platform_id = "unsupported"

    def capabilities(self) -> dict[str, bool]:
        return {}

    def describe(self) -> dict[str, Any]:
        return {"platform": self.platform_id, "capabilities": {}}

    def discover_apps(self) -> list[DesktopApp]:
        return []

    async def launch_app(self, desktop_id: str) -> dict[str, Any]:
        raise CapabilityUnsupported("App launching is not supported on this platform yet.")

    async def notify(self, title: str, body: str) -> None:
        raise CapabilityUnsupported("Notifications are not supported on this platform yet.")

    async def get_volume(self) -> dict[str, Any]:
        raise CapabilityUnsupported("Volume control is not supported on this platform yet.")

    async def set_volume(self, percent: int | None, mute: bool | None) -> dict[str, Any]:
        raise CapabilityUnsupported("Volume control is not supported on this platform yet.")

    async def set_brightness(self, percent: int) -> dict[str, Any]:
        raise CapabilityUnsupported("Brightness control is not supported on this platform yet.")

    async def power_action(self, action: str) -> None:
        raise CapabilityUnsupported("Power actions are not supported on this platform yet.")


class LinuxGnomeAdapter(PlatformAdapter):
    platform_id = "linux-gnome"

    def __init__(self) -> None:
        self.session_type = os.environ.get("XDG_SESSION_TYPE", "unknown")
        self.desktop = os.environ.get("XDG_CURRENT_DESKTOP", "unknown")
        self._backlight = _find_backlight()
        self._caps = self._detect()

    def _detect(self) -> dict[str, bool]:
        has = lambda b: shutil.which(b) is not None  # noqa: E731
        return {
            "session.wayland": self.session_type == "wayland",
            "session.x11": self.session_type == "x11",
            "apps.discover": True,
            "apps.launch": has("gtk-launch"),
            # Wayland gives clients no API to close other apps' windows; GNOME requires an extension.
            "apps.close": False,
            "window.manage": False,
            "notify": has("notify-send"),
            "audio.volume": has("wpctl"),
            "display.brightness": self._backlight is not None and has("busctl"),
            "power.actions": has("systemctl"),
            "portal.dbus": has("gdbus"),
        }

    def capabilities(self) -> dict[str, bool]:
        return dict(self._caps)

    def describe(self) -> dict[str, Any]:
        return {
            "platform": self.platform_id,
            "session_type": self.session_type,
            "desktop": self.desktop,
            "backlight": self._backlight[0] if self._backlight else None,
            "capabilities": self.capabilities(),
        }

    # ---------- applications ----------
    def discover_apps(self) -> list[DesktopApp]:
        apps: dict[str, DesktopApp] = {}
        for base in _xdg_data_dirs():
            app_dir = base / "applications"
            if not app_dir.is_dir():
                continue
            for path in sorted(app_dir.rglob("*.desktop")):
                desktop_id = str(path.relative_to(app_dir)).replace("/", "-")
                if desktop_id in apps:  # earlier XDG dirs take precedence
                    continue
                app = _parse_desktop_file(path, desktop_id)
                if app:
                    apps[desktop_id] = app
        return sorted(apps.values(), key=lambda a: a.name.lower())

    async def launch_app(self, desktop_id: str) -> dict[str, Any]:
        if not _DESKTOP_ID_RE.match(desktop_id):
            raise ToolFailed("Invalid desktop id.")
        argv = ["gtk-launch", desktop_id.removesuffix(".desktop")]
        code, _out, err = await run_argv(argv, limit_s=15)
        if code != 0:
            raise ToolFailed(f"gtk-launch exited {code}: {err.strip()[:200]}")
        return {"launched": desktop_id}

    async def notify(self, title: str, body: str) -> None:
        code, _o, err = await run_argv(["notify-send", "--app-name=JARVIS", "--", title, body])
        if code != 0:
            raise ToolFailed(f"notify-send failed: {err.strip()[:200]}")

    # ---------- audio / display ----------
    async def get_volume(self) -> dict[str, Any]:
        code, out, err = await run_argv(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"])
        if code != 0:
            raise ToolFailed(f"wpctl failed: {err.strip()[:200]}")
        m = re.search(r"Volume:\s*([0-9.]+)", out)
        return {"percent": round(float(m.group(1)) * 100) if m else None, "muted": "MUTED" in out}

    async def set_volume(self, percent: int | None, mute: bool | None) -> dict[str, Any]:
        if percent is not None:
            await run_argv(["wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", f"{percent / 100:.2f}"])
        if mute is not None:
            await run_argv(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1" if mute else "0"])
        return await self.get_volume()

    async def set_brightness(self, percent: int) -> dict[str, Any]:
        if not self._backlight:
            raise CapabilityUnsupported("No controllable backlight found.")
        name, max_value = self._backlight
        value = max(1, round(max_value * percent / 100))
        code, _o, err = await run_argv(
            [
                "busctl",
                "call",
                "--system",
                "org.freedesktop.login1",
                "/org/freedesktop/login1/session/auto",
                "org.freedesktop.login1.Session",
                "SetBrightness",
                "ssu",
                "backlight",
                name,
                str(value),
            ]
        )
        if code != 0:
            raise ToolFailed(f"logind SetBrightness failed: {err.strip()[:200]}")
        return {"percent": percent, "device": name}

    async def power_action(self, action: str) -> None:
        if action not in ("suspend", "poweroff", "reboot"):
            raise ToolFailed("Unsupported power action.")
        code, _o, err = await run_argv(["systemctl", action], limit_s=20)
        if code != 0:
            raise ToolFailed(f"systemctl {action} failed: {err.strip()[:200]}")


def _xdg_data_dirs() -> list[Path]:
    home = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    dirs = [
        home,
        *(Path(p) for p in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":") if p),
    ]
    dirs.append(Path("/var/lib/snapd/desktop"))
    seen: list[Path] = []
    for d in dirs:
        if d not in seen:
            seen.append(d)
    return seen


def _parse_desktop_file(path: Path, desktop_id: str) -> DesktopApp | None:
    parser = configparser.RawConfigParser(strict=False, interpolation=None)
    parser.optionxform = str  # type: ignore[assignment,method-assign]
    try:
        parser.read(path, encoding="utf-8")
    except (configparser.Error, UnicodeDecodeError, OSError):
        return None
    if not parser.has_section("Desktop Entry"):
        return None
    entry = parser["Desktop Entry"]
    if entry.get("Type") != "Application" or entry.get("NoDisplay", "false").lower() == "true":
        return None
    if entry.get("Hidden", "false").lower() == "true" or not entry.get("Exec"):
        return None
    exec_line = _FIELD_CODE_RE.sub("", entry.get("Exec", "")).strip()
    return DesktopApp(
        desktop_id=desktop_id,
        name=entry.get("Name", desktop_id),
        exec_path=exec_line[:500],
        icon=entry.get("Icon"),
        categories=tuple(c for c in entry.get("Categories", "").split(";") if c),
        source=str(path),
    )


def _find_backlight() -> tuple[str, int] | None:
    base = Path("/sys/class/backlight")
    if not base.is_dir():
        return None
    for dev in sorted(base.iterdir()):
        try:
            return dev.name, int((dev / "max_brightness").read_text().strip())
        except (OSError, ValueError):
            continue
    return None


def detect_platform() -> PlatformAdapter:
    import sys

    if sys.platform.startswith("linux"):
        return LinuxGnomeAdapter()
    return UnsupportedPlatformAdapter()
