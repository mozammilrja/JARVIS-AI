from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict

from jarvis.app import svc_of
from jarvis.errors import NotFound
from jarvis.util import new_id, now_iso

router = APIRouter(tags=["desktop"])


@router.get("/desktop/capabilities")
async def capabilities(request: Request) -> dict[str, Any]:
    return svc_of(request).platform.describe()


@router.get("/desktop/apps")
async def list_apps(request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    approved = {r["desktop_id"]: r for r in await svc.db.fetchall("SELECT * FROM approved_applications")}
    apps = await asyncio.to_thread(svc.platform.discover_apps)
    return {
        "apps": [
            {
                "desktop_id": a.desktop_id,
                "name": a.name,
                "icon": a.icon,
                "categories": list(a.categories),
                "allowed": bool(approved.get(a.desktop_id, {}).get("is_allowed", 0)),
                "vision_excluded": bool(approved.get(a.desktop_id, {}).get("is_vision_excluded", 0)),
            }
            for a in apps
        ]
    }


class AppPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_allowed: bool | None = None
    is_vision_excluded: bool | None = None


@router.patch("/desktop/apps/{desktop_id}")
async def patch_app(desktop_id: str, body: AppPatch, request: Request) -> dict[str, Any]:
    """Allowlist changes are security-policy changes (POL-14) and are audit-logged."""
    svc = svc_of(request)
    app = next((a for a in await asyncio.to_thread(svc.platform.discover_apps) if a.desktop_id == desktop_id), None)
    if app is None:
        raise NotFound("Application not found.")
    now = now_iso()
    existing = await svc.db.fetchone("SELECT * FROM approved_applications WHERE desktop_id = ?", (desktop_id,))
    allowed = body.is_allowed if body.is_allowed is not None else bool(existing and existing["is_allowed"])
    excluded = (
        body.is_vision_excluded
        if body.is_vision_excluded is not None
        else bool(existing and existing["is_vision_excluded"])
    )
    await svc.db.execute(
        "INSERT INTO approved_applications(id, desktop_id, display_name, exec_path, is_allowed, is_vision_excluded,"
        " discovered_at, updated_at) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(desktop_id) DO UPDATE SET"
        " is_allowed = excluded.is_allowed, is_vision_excluded = excluded.is_vision_excluded,"
        " updated_at = excluded.updated_at",
        (new_id(), desktop_id, app.name, app.exec_path, int(allowed), int(excluded), now, now),
    )
    await svc.audit.record(
        correlation_id=new_id(),
        actor="user",
        event_type="policy.app_allowlist_changed",
        risk_tier="critical",
        outcome="allowed",
        target_resource=desktop_id,
        details={"is_allowed": allowed, "is_vision_excluded": excluded},
    )
    return {"desktop_id": desktop_id, "allowed": allowed, "vision_excluded": excluded}
