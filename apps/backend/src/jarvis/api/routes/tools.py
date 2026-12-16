from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field

from jarvis.app import svc_of
from jarvis.errors import NotFound
from jarvis.util import new_id

router = APIRouter(tags=["tools"])


@router.get("/tools")
async def list_tools(request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    caps = svc.platform.capabilities()
    out = []
    for t in svc.registry.all():
        d = t.describe()
        d["available"] = t.requires_capability is None or caps.get(t.requires_capability, False)
        d["override"] = (
            "disabled"
            if t.name in svc.executor.overrides.disabled
            else "force_approval"
            if t.name in svc.executor.overrides.force_approval
            else None
        )
        out.append(d)
    return {"tools": out}


class ExecuteBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tool: Annotated[str, Field(min_length=3, max_length=120)]
    args: dict[str, Any] = Field(default_factory=dict)


@router.post("/tools/execute")
async def execute(body: ExecuteBody, request: Request) -> dict[str, Any]:
    """Direct user-initiated tool call (UI buttons). Same pipeline as agent calls."""
    return await svc_of(request).executor.execute(body.tool, body.args, actor="user")


class OverrideBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Annotated[str, Field(pattern="^(default|force_approval|disabled)$")]


@router.put("/tools/{tool_name}/override")
async def set_override(tool_name: str, body: OverrideBody, request: Request) -> dict[str, Any]:
    """Users may only tighten policy (TOOL-REGISTRY.md §4.2)."""
    svc = svc_of(request)
    if tool_name not in svc.registry:
        raise NotFound("Tool not found.")
    ov = svc.executor.overrides
    ov.force_approval.discard(tool_name)
    ov.disabled.discard(tool_name)
    if body.mode == "force_approval":
        ov.force_approval.add(tool_name)
    elif body.mode == "disabled":
        ov.disabled.add(tool_name)
    await svc.models.set_setting(
        "security.tool_overrides",
        {"force_approval": sorted(ov.force_approval), "disabled": sorted(ov.disabled)},
        category="tool_policy",
    )
    await svc.audit.record(
        correlation_id=new_id(),
        actor="user",
        event_type="policy.tool_override_changed",
        risk_tier="critical",
        outcome="allowed",
        target_resource=tool_name,
        details={"mode": body.mode},
    )
    return {"tool": tool_name, "mode": body.mode}
