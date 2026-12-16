from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from jarvis.app import svc_of
from jarvis.errors import JarvisError, ValidationFailed
from jarvis.util import new_id

router = APIRouter(tags=["security"])


@router.get("/approvals")
async def approvals(
    request: Request,
    status: Annotated[str | None, Query(pattern="^(pending|approved|rejected|expired|cancelled)$")] = None,
) -> dict[str, Any]:
    return {"approvals": await svc_of(request).approvals.list(status)}


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    approve: bool
    note: Annotated[str, Field(max_length=500)] | None = None


@router.post("/approvals/{approval_id}/decision")
async def decide(approval_id: str, body: Decision, request: Request) -> dict[str, Any]:
    """Approve/reject. On approval the exact pending call is executed once (args bound by hash)."""
    svc = svc_of(request)
    approval = await svc.approvals.decide(approval_id, body.approve, body.note)
    await svc.audit.record(
        correlation_id=approval["correlation_id"],
        actor="user",
        event_type="approval.approved" if body.approve else "approval.rejected",
        risk_tier=approval["risk_tier"],
        outcome="approved" if body.approve else "denied",
        target_resource=approval["tool_name"],
        details={"approval_id": approval_id},
    )
    execution: dict[str, Any] | None = None
    if body.approve:
        try:
            execution = await svc.executor.run_approved(approval_id)
        except JarvisError as exc:
            execution = {"error": {"code": exc.code, "message": exc.message}}
        if execution is not None:
            svc.bus.publish(
                "chat.tool.finished",
                {"approval_id": approval_id, "tool": approval["tool_name"], "outcome": "approved", "result": execution},
                approval["correlation_id"],
            )
    else:
        svc.executor.forget(approval_id)
    return {"approval": approval, "execution": execution}


@router.get("/audit")
async def audit(
    request: Request, limit: int = Query(100, ge=1, le=500), before_seq: int | None = Query(None, ge=1)
) -> dict[str, Any]:
    return {"entries": await svc_of(request).audit.list(limit, before_seq)}


@router.get("/audit/verify")
async def audit_verify(request: Request) -> dict[str, Any]:
    return await svc_of(request).audit.verify_chain()


class EStopBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Annotated[str, Field(pattern="^(engage|clear)$")] = "engage"
    reason: Annotated[str, Field(max_length=200)] = "user"


@router.post("/security/emergency-stop")
async def emergency_stop(request: Request, body: EStopBody | None = None) -> dict[str, Any]:
    svc = svc_of(request)
    body = body or EStopBody()
    cid = new_id()
    if body.action == "engage":
        cancelled = svc.estop.engage(body.reason)
        pending = await svc.approvals.cancel_all_pending()
        svc.bus.publish(
            "security.emergency_stop",
            {**svc.estop.status(), "cancelled_tasks": cancelled, "cancelled_approvals": pending},
            cid,
        )
        await svc.audit.record(
            correlation_id=cid,
            actor="user",
            event_type="security.emergency_stop",
            risk_tier="critical",
            outcome="emergency_stopped",
            details={"cancelled_tasks": cancelled, "cancelled_approvals": pending},
        )
    else:
        svc.estop.clear()
        svc.bus.publish("security.emergency_stop.cleared", svc.estop.status(), cid)
        await svc.audit.record(
            correlation_id=cid,
            actor="user",
            event_type="security.emergency_stop_cleared",
            risk_tier="critical",
            outcome="allowed",
        )
    return svc.estop.status()


@router.get("/security/emergency-stop")
async def estop_status(request: Request) -> dict[str, Any]:
    return svc_of(request).estop.status()


class RootsBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    roots: Annotated[list[Annotated[str, Field(min_length=1, max_length=4096)]], Field(max_length=50)]


@router.get("/security/fs-roots")
async def get_roots(request: Request) -> dict[str, Any]:
    return {"roots": [str(p) for p in svc_of(request).path_guard.roots]}


def _validate_roots(raw_roots: list[str]) -> list[str]:
    resolved: list[str] = []
    home = Path.home().resolve()
    for raw in raw_roots:
        p = Path(raw).expanduser()
        if not p.is_absolute() or ".." in p.parts:
            raise ValidationFailed(f"Root must be an absolute path without '..': {raw}")
        real = Path(os.path.realpath(p))
        if not real.is_dir():
            raise ValidationFailed(f"Root is not an existing directory: {raw}")
        if real in (Path("/"), home) or real.is_relative_to("/etc") or real.is_relative_to("/proc"):
            raise ValidationFailed(f"Root is too broad or sensitive: {real}")
        resolved.append(str(real))
    return resolved


@router.put("/security/fs-roots")
async def put_roots(body: RootsBody, request: Request) -> dict[str, Any]:
    """Replace the user-approved filesystem roots (POL-14 policy change; audit-logged)."""
    svc = svc_of(request)
    resolved = await asyncio.to_thread(_validate_roots, body.roots)
    await svc.models.set_setting("security.approved_fs_roots", resolved, category="security")
    svc.path_guard.set_roots([*svc.settings.approved_fs_roots, *(Path(r) for r in resolved)])
    await svc.audit.record(
        correlation_id=new_id(),
        actor="user",
        event_type="policy.fs_roots_changed",
        risk_tier="critical",
        outcome="allowed",
        details={"roots": resolved},
    )
    return {"roots": [str(p) for p in svc.path_guard.roots]}
