"""In-process async event bus (EVENT-DRIVEN-ARCHITECTURE.md).

Subscribers receive events through bounded queues (256 items, PERF-009). Ephemeral
high-frequency topics drop the oldest queued item under congestion; critical topics
are never dropped (the oldest non-critical item is evicted instead).
"""

from __future__ import annotations

import asyncio
import fnmatch
import logging
from collections import deque
from dataclasses import dataclass, field
from typing import Any

from jarvis.util import new_id, now_iso

log = logging.getLogger(__name__)

QUEUE_SIZE = 256
CRITICAL_TOPICS = (
    "approval.requested",
    "approval.resolved",
    "security.emergency_stop",
    "security.emergency_stop.cleared",
    "chat.stream.completed",
    "chat.stream.error",
    "chat.stream.cancelled",
)


@dataclass
class Event:
    topic: str
    payload: dict[str, Any]
    id: str = field(default_factory=new_id)
    ts: str = field(default_factory=now_iso)
    correlation_id: str | None = None

    def to_wire(self) -> dict[str, Any]:
        return {
            "type": "event",
            "topic": self.topic,
            "id": self.id,
            "ts": self.ts,
            "correlation_id": self.correlation_id,
            "payload": self.payload,
        }


class Subscription:
    """Bounded per-subscriber buffer with priority-aware eviction."""

    def __init__(self, patterns: list[str]) -> None:
        self.patterns = patterns
        self._items: deque[Event] = deque()
        self._ready = asyncio.Event()
        self.dropped = 0

    def matches(self, topic: str) -> bool:
        return any(fnmatch.fnmatchcase(topic, p) for p in self.patterns)

    def offer(self, event: Event) -> None:
        if len(self._items) >= QUEUE_SIZE:
            victim = next((e for e in self._items if e.topic not in CRITICAL_TOPICS), None)
            if victim is None and event.topic not in CRITICAL_TOPICS:
                self.dropped += 1
                return  # buffer full of critical events: drop the new ephemeral one
            self._items.remove(victim if victim is not None else self._items[0])
            self.dropped += 1
        self._items.append(event)
        self._ready.set()

    async def get(self) -> Event:
        while not self._items:
            self._ready.clear()
            await self._ready.wait()
        return self._items.popleft()

    def __len__(self) -> int:
        return len(self._items)


class EventBus:
    def __init__(self) -> None:
        self._subs: set[Subscription] = set()

    def subscribe(self, patterns: list[str]) -> Subscription:
        sub = Subscription(patterns)
        self._subs.add(sub)
        return sub

    def unsubscribe(self, sub: Subscription) -> None:
        self._subs.discard(sub)

    def publish(self, topic: str, payload: dict[str, Any], correlation_id: str | None = None) -> Event:
        event = Event(topic=topic, payload=payload, correlation_id=correlation_id)
        for sub in list(self._subs):
            if sub.matches(topic):
                sub.offer(event)
        return event

    @property
    def subscriber_count(self) -> int:
        return len(self._subs)
