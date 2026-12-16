"""Automation & plugin endpoints (OPENAPI.yaml: /workflows/*, /automation/jobs/*, /plugins/*)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Header, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from jarvis.app import svc_of
from jarvis.util import new_id

router = APIRouter(tags=["automation"])
Strict = ConfigDict(extra="forbid")
RunStatus = Literal["queued", "running", "awaiting_approval", "completed", "failed", "cancelled", "emergency_stopped"]


class WorkflowIn(BaseModel):
    model_config = Strict
    name: Annotated[str, Field(min_length=1, max_length=120)]
    description: Annotated[str, Field(max_length=1000)] = ""
    dag: dict[str, Any]
    trigger: dict[str, Any] = {"type": "manual"}
    is_enabled: bool = True
    max_concurrency: Annotated[int, Field(ge=1, le=4)] = 1


class DefinitionIn(BaseModel):
    model_config = Strict
    dag: dict[str, Any]
    trigger: dict[str, Any] = {"type": "manual"}
    name: Annotated[str, Field(min_length=1, max_length=120)] | None = None
    description: Annotated[str, Field(max_length=1000)] | None = None


class WorkflowPatch(BaseModel):
    model_config = Strict
    name: Annotated[str, Field(min_length=1, max_length=120)] | None = None
    description: Annotated[str, Field(max_length=1000)] | None = None
    is_enabled: bool | None = None
    max_concurrency: Annotated[int, Field(ge=1, le=4)] | None = None


class ValidateIn(BaseModel):
    model_config = Strict
    dag: dict[str, Any]
    trigger: dict[str, Any] = {"type": "manual"}


class DraftIn(BaseModel):
    model_config = Strict
    prompt: Annotated[str, Field(min_length=5, max_length=2000)]


class InstantiateIn(BaseModel):
    model_config = Strict
    name: Annotated[str, Field(min_length=1, max_length=120)] | None = None


class RunIn(BaseModel):
    model_config = Strict
    input: dict[str, Any] = {}
    idempotency_key: Annotated[str, Field(min_length=8, max_length=128)] | None = None


class RollbackIn(BaseModel):
    model_config = Strict
    version: Annotated[int, Field(ge=1)]


class JobPatch(BaseModel):
    model_config = Strict
    is_enabled: bool | None = None
    cron_expression: Annotated[str, Field(min_length=6, max_length=100)] | None = None
    timezone: Annotated[str, Field(max_length=64)] | None = None


# ---- workflows (static paths first so they are not captured by /workflows/{workflow_id})
@router.get("/workflows")
async def list_workflows(request: Request) -> dict[str, Any]:
    return {"workflows": await svc_of(request).workflows.list()}


@router.post("/workflows", status_code=201)
async def create_workflow(body: WorkflowIn, request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    wf = await svc.workflows.create(**body.model_dump())
    await svc.audit.record(
        correlation_id=new_id(),
        actor="user",
        event_type="workflow.created",
        risk_tier=wf["max_risk_tier"] or "low",
        outcome="allowed",
        target_resource=wf["id"],
        details={"name": wf["name"], "trigger": wf["trigger"].get("type")},
    )
    return wf


@router.post("/workflows/validate")
async def validate(body: ValidateIn, request: Request) -> dict[str, Any]:
    from jarvis.errors import ValidationFailed

    try:
        _, tier = svc_of(request).workflows.validate(body.dag, body.trigger)
    except ValidationFailed as exc:
        return {"valid": False, "errors": exc.details.get("errors", []), "max_risk_tier": None}
    return {"valid": True, "errors": [], "max_risk_tier": tier.value}


@router.post("/workflows/draft")
async def draft(body: DraftIn, request: Request) -> dict[str, Any]:
    """WorkflowAgent: NL → validated definition. Not saved; the user reviews it in the builder."""
    return await svc_of(request).workflows.draft_from_prompt(body.prompt)


@router.get("/workflows/templates")
async def templates(request: Request) -> dict[str, Any]:
    return {"templates": svc_of(request).workflows.templates()}


@router.post("/workflows/templates/{key}/instantiate", status_code=201)
async def instantiate(key: str, body: InstantiateIn, request: Request) -> dict[str, Any]:
    return await svc_of(request).workflows.instantiate(key, body.name)


@router.get("/workflows/runs")
async def list_runs(
    request: Request,
    workflow_id: str | None = Query(None, max_length=64),
    status: RunStatus | None = None,
    limit: int = Query(50, ge=1, le=200),
) -> dict[str, Any]:
    return {"runs": await svc_of(request).workflows.list_runs(workflow_id=workflow_id, status=status, limit=limit)}


@router.get("/workflows/runs/{run_id}")
async def get_run(run_id: str, request: Request) -> dict[str, Any]:
    return await svc_of(request).workflows.get_run(run_id)


@router.post("/workflows/runs/{run_id}/cancel")
async def cancel_run(run_id: str, request: Request) -> dict[str, Any]:
    return await svc_of(request).workflows.cancel_run(run_id)


@router.post("/workflows/runs/{run_id}/resume", status_code=202)
async def resume_run(run_id: str, request: Request) -> dict[str, Any]:
    return await svc_of(request).workflows.resume_run(run_id)


@router.get("/workflows/{workflow_id}")
async def get_workflow(workflow_id: str, request: Request) -> dict[str, Any]:
    return await svc_of(request).workflows.get(workflow_id)


@router.put("/workflows/{workflow_id}")
async def update_workflow(workflow_id: str, body: DefinitionIn, request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    wf = await svc.workflows.update_definition(workflow_id, **body.model_dump())
    await svc.audit.record(
        correlation_id=new_id(),
        actor="user",
        event_type="workflow.version_created",
        risk_tier=wf["max_risk_tier"] or "low",
        outcome="allowed",
        target_resource=workflow_id,
        details={"version": wf["version"]},
    )
    return wf


@router.patch("/workflows/{workflow_id}")
async def patch_workflow(workflow_id: str, body: WorkflowPatch, request: Request) -> dict[str, Any]:
    return await svc_of(request).workflows.patch(workflow_id, body.model_dump(exclude_none=True))


@router.delete("/workflows/{workflow_id}", status_code=204)
async def delete_workflow(workflow_id: str, request: Request) -> Response:
    svc = svc_of(request)
    await svc.workflows.delete(workflow_id)
    await svc.audit.record(
        correlation_id=new_id(),
        actor="user",
        event_type="workflow.deleted",
        risk_tier="medium",
        outcome="allowed",
        target_resource=workflow_id,
    )
    return Response(status_code=204)


@router.get("/workflows/{workflow_id}/versions")
async def versions(workflow_id: str, request: Request) -> dict[str, Any]:
    return {"versions": await svc_of(request).workflows.versions(workflow_id)}


@router.get("/workflows/{workflow_id}/versions/{version}")
async def version(workflow_id: str, version: int, request: Request) -> dict[str, Any]:
    return await svc_of(request).workflows.version(workflow_id, version)


@router.get("/workflows/{workflow_id}/diff")
async def diff(
    workflow_id: str,
    request: Request,
    from_version: int = Query(..., alias="from", ge=1),
    to_version: int = Query(..., alias="to", ge=1),
) -> dict[str, Any]:
    return await svc_of(request).workflows.diff(workflow_id, from_version, to_version)


@router.post("/workflows/{workflow_id}/rollback")
async def rollback(workflow_id: str, body: RollbackIn, request: Request) -> dict[str, Any]:
    return await svc_of(request).workflows.rollback(workflow_id, body.version)


@router.post("/workflows/{workflow_id}/runs", status_code=202)
async def run_workflow(
    workflow_id: str,
    body: RunIn,
    request: Request,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key", max_length=128)] = None,
) -> dict[str, Any]:
    return await svc_of(request).workflows.trigger(
        workflow_id,
        source="manual",
        run_input=body.input,
        idempotency_key=body.idempotency_key or idempotency_key,
    )


# ---- scheduled jobs
@router.get("/automation/jobs")
async def jobs(request: Request) -> dict[str, Any]:
    return {"jobs": await svc_of(request).workflows.list_jobs()}


@router.patch("/automation/jobs/{job_id}")
async def patch_job(job_id: str, body: JobPatch, request: Request) -> dict[str, Any]:
    return await svc_of(request).workflows.update_job(job_id, body.model_dump(exclude_none=True))


@router.post("/automation/jobs/{job_id}/run", status_code=202)
async def run_job(job_id: str, request: Request) -> dict[str, Any]:
    return await svc_of(request).workflows.run_job_now(job_id)


# ---- plugins
class PathIn(BaseModel):
    model_config = Strict
    path: Annotated[str, Field(min_length=1, max_length=4096)]


class InstallIn(PathIn):
    confirm: Literal[True]
    manifest_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class Consent(BaseModel):
    model_config = Strict
    confirm: Literal[True]


class PermissionsIn(BaseModel):
    model_config = Strict
    granted_permissions: Annotated[list[Literal["network", "fs.read"]], Field(max_length=2)]


class PublishersIn(BaseModel):
    model_config = Strict
    fingerprints: Annotated[list[Annotated[str, Field(pattern=r"^[0-9a-f]{32}$")]], Field(max_length=50)]


async def _audit(request: Request, event: str, target: str, details: dict[str, Any], tier: str = "high") -> None:
    await svc_of(request).audit.record(
        correlation_id=new_id(),
        actor="user",
        event_type=event,
        risk_tier=tier,
        outcome="approved" if tier in ("high", "critical") else "allowed",
        target_resource=target,
        details=details,
    )


@router.get("/plugins")
async def plugins(request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    return {"plugins": await svc.plugins.list(), "trusted_publishers": await svc.plugins.trusted_publishers()}


@router.put("/plugins/publishers")
async def publishers(body: PublishersIn, request: Request) -> dict[str, Any]:
    keys = await svc_of(request).plugins.set_trusted_publishers(body.fingerprints)
    await _audit(request, "plugin.publishers_changed", "plugins", {"fingerprints": keys})
    return {"trusted_publishers": keys}


@router.post("/plugins/inspect")
async def inspect(body: PathIn, request: Request) -> dict[str, Any]:
    return (await svc_of(request).plugins.inspect(body.path)).public()


@router.post("/plugins/install", status_code=201)
async def install(body: InstallIn, request: Request) -> dict[str, Any]:
    """POL-13: the user reviewed this exact manifest (hash) and its permissions in SCR-084."""
    plugin = await svc_of(request).plugins.install(body.path, body.manifest_sha256)
    await _audit(
        request,
        "plugin.installed",
        plugin["key"],
        {"version": plugin["version"], "permissions": plugin["granted_permissions"], "sha256": body.manifest_sha256},
    )
    return plugin


@router.post("/plugins/{plugin_id}/enable")
async def enable(plugin_id: str, body: Consent, request: Request) -> dict[str, Any]:
    plugin = await svc_of(request).plugins.enable(plugin_id)
    details = {"tools": plugin["tools"], "permissions": plugin["granted_permissions"]}
    await _audit(request, "plugin.enabled", plugin["key"], details)
    return plugin


@router.post("/plugins/{plugin_id}/disable")
async def disable(plugin_id: str, request: Request) -> dict[str, Any]:
    plugin = await svc_of(request).plugins.disable(plugin_id)
    await _audit(request, "plugin.disabled", plugin["key"], {}, tier="low")
    return plugin


@router.put("/plugins/{plugin_id}/permissions")
async def permissions(plugin_id: str, body: PermissionsIn, request: Request) -> dict[str, Any]:
    plugin = await svc_of(request).plugins.set_permissions(plugin_id, list(body.granted_permissions))
    await _audit(request, "plugin.permissions_changed", plugin["key"], {"granted": plugin["granted_permissions"]})
    return plugin


@router.delete("/plugins/{plugin_id}", status_code=204)
async def uninstall(plugin_id: str, request: Request) -> Response:
    svc = svc_of(request)
    plugin = await svc.plugins.get(plugin_id)
    await svc.plugins.uninstall(plugin_id)
    await _audit(request, "plugin.uninstalled", plugin["key"], {"version": plugin["version"]})
    return Response(status_code=204)
