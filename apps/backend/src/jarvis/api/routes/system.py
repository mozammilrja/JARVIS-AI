from __future__ import annotations

import asyncio
import json
from typing import Any

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, ConfigDict

from jarvis import __version__
from jarvis.app import svc_of
from jarvis.errors import NotFound, ValidationFailed

router = APIRouter(tags=["system"])

SETTINGS_WRITABLE = {
    "ai.default_chat_model": str,
    "ai.keep_alive": str,
    "ui.theme": str,
    "ui.onboarding_complete": bool,
    "ui.reduced_motion": bool,
    "hardware.vram_mb": int,
    "memory.auto_extract": bool,
    "memory.embedding_model": str,
    "intel.stack_keywords": list,
}


@router.get("/health")
async def health(request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    return {"status": "ok" if svc.ready else "starting", "version": __version__}


@router.get("/ready")
async def ready(request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    ollama = await svc.provider.health()
    return {
        "ready": svc.ready,
        "version": __version__,
        "started_at": svc.started_at,
        "database": {"path": str(svc.settings.db_path), "vector_search": svc.db.vec_available},
        "ai": {"provider": svc.provider.provider_id, **ollama},
        "platform": svc.platform.describe(),
        "emergency_stop": svc.estop.status(),
        "tools_registered": len(svc.registry),
        "keyring_available": await svc.keyring.available(),
        "approved_fs_roots": [str(p) for p in svc.path_guard.roots],
    }


@router.get("/settings")
async def get_settings(request: Request) -> dict[str, Any]:
    rows = await svc_of(request).db.fetchall("SELECT key, value_json, category, updated_at FROM app_settings")
    return {r["key"]: json.loads(r["value_json"]) for r in rows}


class SettingsPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    values: dict[str, Any]


@router.patch("/settings")
async def patch_settings(body: SettingsPatch, request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    for key, value in body.values.items():
        typ = SETTINGS_WRITABLE.get(key)
        if typ is None:
            raise ValidationFailed(f"Setting {key!r} is not writable here.", details={"key": key})
        if value is not None and not isinstance(value, typ):
            raise ValidationFailed(f"Setting {key!r} must be {typ.__name__}.", details={"key": key})
        if isinstance(value, list) and not (
            len(value) <= 50 and all(isinstance(v, str) and 0 < len(v) <= 40 for v in value)
        ):
            raise ValidationFailed(f"Setting {key!r} must be up to 50 short strings.", details={"key": key})
        await svc.models.set_setting(key, value, category=key.split(".")[0])
    return await get_settings(request)


@router.get("/system/metrics")
async def metrics(request: Request, history_minutes: int = Query(0, ge=0, le=1440)) -> dict[str, Any]:
    svc = svc_of(request)
    current = svc.monitor.latest or await asyncio.to_thread(svc.monitor.sample)
    history: list[dict[str, Any]] = []
    if history_minutes:
        history = await svc.db.fetchall(
            "SELECT * FROM system_metrics_snapshots WHERE recorded_at >= strftime('%Y-%m-%dT%H:%M:%fZ','now',?)"
            " ORDER BY recorded_at ASC",
            (f"-{history_minutes} minutes",),
        )
    return {"current": current, "history": history}


@router.get("/system/processes")
async def processes(
    request: Request, sort_by: str = Query("memory", pattern="^(memory|cpu)$"), limit: int = Query(15, ge=1, le=100)
) -> dict[str, Any]:
    svc = svc_of(request)
    return {"processes": await asyncio.to_thread(svc.monitor.top_processes, limit, sort_by)}


@router.get("/system/alerts")
async def alerts(request: Request, include_acknowledged: bool = False) -> dict[str, Any]:
    rows = await svc_of(request).db.fetchall(
        "SELECT * FROM system_alerts WHERE (? OR is_acknowledged = 0) ORDER BY created_at DESC LIMIT 100",
        (int(include_acknowledged),),
    )
    return {"alerts": rows}


@router.post("/system/alerts/{alert_id}/acknowledge")
async def ack_alert(alert_id: str, request: Request) -> dict[str, Any]:
    n = await svc_of(request).db.execute("UPDATE system_alerts SET is_acknowledged = 1 WHERE id = ?", (alert_id,))
    if not n:
        raise NotFound("Alert not found.")
    return {"acknowledged": alert_id}
