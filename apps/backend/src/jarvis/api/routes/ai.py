from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Query, Request

from jarvis.app import svc_of

router = APIRouter(tags=["ai"])


@router.get("/ai/providers")
async def providers(request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    health = await svc.provider.health()
    return {
        "providers": [
            {
                "id": svc.provider.provider_id,
                "provider_type": svc.provider.provider_type,
                "is_local": svc.provider.is_local,
                "is_enabled": True,
                "requires_cloud_consent": False,
                **health,
            }
        ],
        "cloud_providers": {
            "status": "not_configured",
            "note": "OpenAI/Anthropic/Gemini adapters are Phase 2 work; cloud use will require keyring-stored keys "
            "and per-request consent (POL-11).",
        },
    }


@router.get("/ai/models")
async def models(request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    installed = await svc.provider.list_models()
    listed = [asdict(m) for m in installed if m.is_local]
    return {
        "models": listed,
        "recommendation": await svc.models.recommend(installed),
        "default_chat_model": await svc.models.get_setting("ai.default_chat_model"),
    }


@router.post("/ai/models/{model_name}/unload")
async def unload(model_name: str, request: Request) -> dict[str, Any]:
    await svc_of(request).provider.unload(model_name)
    return {"unloaded": model_name}


@router.get("/ai/usage")
async def usage(request: Request, days: int = Query(30, ge=1, le=365)) -> dict[str, Any]:
    db = svc_of(request).db
    window = (f"-{days} days",)
    totals = await db.fetchall(
        "SELECT model_name, is_local, COUNT(*) AS requests, SUM(prompt_tokens) AS prompt_tokens,"
        " SUM(completion_tokens) AS completion_tokens, CAST(AVG(latency_ms) AS INTEGER) AS avg_latency_ms,"
        " SUM(estimated_cost_usd) AS cost_usd FROM ai_usage_logs"
        " WHERE created_at >= strftime('%Y-%m-%dT%H:%M:%fZ','now',?) GROUP BY model_name, is_local",
        window,
    )
    return {"days": days, "by_model": totals}
