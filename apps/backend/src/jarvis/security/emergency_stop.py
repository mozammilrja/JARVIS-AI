"""Emergency Stop (EMERGENCY-STOP.md, SEC-010, UI-011).

Engaging the stop cancels every registered in-flight task (LLM streams, tool runs),
cancels pending approvals, and puts the backend into lockdown: new tool executions
and chat generations are rejected with ERR_SEC_EMERGENCY_STOP_ACTIVE until the user
explicitly clears it.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from jarvis.errors import EmergencyStopActive
from jarvis.util import now_iso

log = logging.getLogger(__name__)


class EmergencyStop:
    def __init__(self) -> None:
        self._engaged_at: str | None = None
        self._reason: str | None = None
        self._tasks: set[asyncio.Task[Any]] = set()

    @property
    def engaged(self) -> bool:
        return self._engaged_at is not None

    def status(self) -> dict[str, Any]:
        return {
            "engaged": self.engaged,
            "engaged_at": self._engaged_at,
            "reason": self._reason,
            "inflight_tasks": len(self._tasks),
        }

    def guard(self) -> None:
        if self.engaged:
            raise EmergencyStopActive("Emergency Stop is active; clear it before running new actions.")

    def track(self, task: asyncio.Task[Any]) -> None:
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    def engage(self, reason: str = "user") -> int:
        self._engaged_at = now_iso()
        self._reason = reason
        cancelled = 0
        for task in list(self._tasks):
            if not task.done():
                task.cancel("emergency_stop")
                cancelled += 1
        log.warning("Emergency stop engaged (%s); cancelled %d task(s)", reason, cancelled)
        return cancelled

    async def cancel_inflight(self) -> None:
        """Cancel tracked tasks without entering lockdown (used on graceful shutdown)."""
        tasks = [t for t in self._tasks if not t.done()]
        for t in tasks:
            t.cancel("shutdown")
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    def clear(self) -> None:
        self._engaged_at = None
        self._reason = None
