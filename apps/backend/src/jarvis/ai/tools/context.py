from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from jarvis.config import Settings
    from jarvis.db.database import Database
    from jarvis.desktop.platform import PlatformAdapter
    from jarvis.events.bus import EventBus
    from jarvis.security.path_guard import PathGuard
    from jarvis.system.monitor import SystemMonitor


@dataclass
class ToolContext:
    """Dependencies handed to a tool handler for one invocation."""

    correlation_id: str
    actor: str
    db: Database
    bus: EventBus
    settings: Settings
    path_guard: PathGuard
    platform: PlatformAdapter
    monitor: SystemMonitor
    extras: dict[str, Any] | None = None
    services: Any = None  # jarvis.app.Services (feature services for domain tools)
