"""WebSocket event channel (WEBSOCKET-SPECIFICATION.md, API-003).

Auth is the first frame ({"type":"auth","token":...}) within 2 s; failure closes with
4001. Then the client subscribes to topic patterns and may send commands
(chat.cancel, security.emergency_stop). Server pings every 15 s.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from jarvis.security.auth import token_matches
from jarvis.util import new_id
from jarvis.voice.service import Control

router = APIRouter()

AUTH_TIMEOUT_S = 2.0
PING_INTERVAL_S = 15.0
ALLOWED_TOPIC_PREFIXES = (
    "chat.",
    "voice.",
    "approval.",
    "system.",
    "workflow.",
    "security.",
    "tool.",
    "memory.",
    "knowledge.",
    "productivity.",
    "mcp.",
    "intel.",
    "plugin.",
)


@router.websocket("/ws/v1/events")
async def events(ws: WebSocket) -> None:
    svc = ws.app.state.svc
    await ws.accept()
    try:
        first = await asyncio.wait_for(ws.receive_json(), timeout=AUTH_TIMEOUT_S)
    except (TimeoutError, WebSocketDisconnect, json.JSONDecodeError, KeyError):
        await ws.close(code=4001)
        return
    if (
        not isinstance(first, dict)
        or first.get("type") != "auth"
        or not token_matches(ws.app.state.token, first.get("token"))
    ):
        await ws.close(code=4001)
        return
    session_id = new_id()
    await ws.send_json({"type": "auth.ok", "session_id": session_id, "emergency_stop": svc.estop.status()})
    sub = svc.bus.subscribe([])

    async def pump() -> None:
        while True:
            event = await sub.get()
            await ws.send_json(event.to_wire())

    async def pinger() -> None:
        while True:
            await asyncio.sleep(PING_INTERVAL_S)
            await ws.send_json({"type": "ping"})

    tasks = [asyncio.create_task(pump()), asyncio.create_task(pinger())]
    try:
        while True:
            msg: Any = await ws.receive_json()
            if not isinstance(msg, dict):
                continue
            kind = msg.get("type")
            if kind == "subscribe":
                topics = [
                    t for t in msg.get("topics", []) if isinstance(t, str) and t.startswith(ALLOWED_TOPIC_PREFIXES)
                ]
                sub.patterns = topics[:32]
                await ws.send_json({"type": "subscribed", "topics": sub.patterns})
            elif kind == "voice.indicator" and isinstance(msg.get("session_id"), str):
                svc.voice.acknowledge(msg["session_id"], session_id)
            elif kind == "voice.stop":
                await svc.voice.control(Control(action="stop"))
            elif kind == "voice.barge_in":
                if not svc.estop.engaged:
                    await svc.voice.control(Control(action="barge_in"))
            elif kind == "chat.cancel" and isinstance(msg.get("conversation_id"), str):
                await svc.chat.cancel(msg["conversation_id"])
            elif kind == "security.emergency_stop":
                cancelled = svc.estop.engage("websocket")
                pending = await svc.approvals.cancel_all_pending()
                svc.bus.publish(
                    "security.emergency_stop",
                    {**svc.estop.status(), "cancelled_tasks": cancelled, "cancelled_approvals": pending},
                )
                await svc.audit.record(
                    correlation_id=new_id(),
                    actor="user",
                    event_type="security.emergency_stop",
                    risk_tier="critical",
                    outcome="emergency_stopped",
                    details={"via": "websocket", "cancelled_tasks": cancelled},
                )
            elif kind == "pong":
                pass
    except (WebSocketDisconnect, json.JSONDecodeError, RuntimeError):
        pass
    finally:
        svc.voice.disconnect(session_id)
        for t in tasks:
            t.cancel()
        for t in tasks:
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await t
        svc.bus.unsubscribe(sub)
