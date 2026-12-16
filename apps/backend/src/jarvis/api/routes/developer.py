"""Developer endpoints (OPENAPI.yaml: /developer/*, /mcp/*)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from jarvis.app import svc_of
from jarvis.util import new_id

router = APIRouter(tags=["developer"])


class WorkspaceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    root_path: Annotated[str, Field(min_length=1, max_length=4096)]
    name: Annotated[str, Field(max_length=120)] | None = None


@router.get("/developer/workspaces")
async def workspaces(request: Request) -> dict[str, Any]:
    return {"workspaces": await svc_of(request).developer.list_workspaces()}


@router.post("/developer/workspaces", status_code=201)
async def register(body: WorkspaceIn, request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    ws = await svc.developer.register(body.root_path, body.name)
    await svc.audit.record(
        correlation_id=new_id(),
        actor="user",
        event_type="developer.workspace_registered",
        risk_tier="medium",
        outcome="allowed",
        target_resource=ws["root_path"],
    )
    return ws


@router.delete("/developer/workspaces/{workspace_id}", status_code=204)
async def remove(workspace_id: str, request: Request) -> Response:
    await svc_of(request).developer.remove(workspace_id)
    return Response(status_code=204)


@router.get("/developer/workspaces/{workspace_id}/scan")
async def scan(workspace_id: str, request: Request) -> dict[str, Any]:
    return await svc_of(request).developer.scan(workspace_id)


@router.get("/developer/workspaces/{workspace_id}/runners")
async def runners(workspace_id: str, request: Request) -> dict[str, Any]:
    dev = svc_of(request).developer
    root, _ = await dev.guard_for(workspace_id)
    return {"runners": dev.detect_runners(root)}


@router.get("/developer/adapters")
async def adapters(request: Request) -> dict[str, Any]:
    return {"adapters": await svc_of(request).developer.probe_adapters()}


@router.get("/developer/docker/containers")
async def containers(request: Request) -> dict[str, Any]:
    return {"containers": await svc_of(request).developer.docker_containers()}


@router.get("/developer/docker/containers/{container}/logs")
async def container_logs(
    container: str, request: Request, tail: Annotated[int, Query(ge=1, le=2000)] = 200
) -> dict[str, Any]:
    return await svc_of(request).developer.docker_logs(container, tail)


@router.post("/developer/workspaces/{workspace_id}/vulnerabilities")
async def vulnerabilities(workspace_id: str, request: Request) -> dict[str, Any]:
    """User-triggered online OSV.dev lookup (sends package names + versions only)."""
    return await svc_of(request).developer.check_vulnerabilities(workspace_id)


class McpServerIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Annotated[str, Field(min_length=1, max_length=48)]
    command: Annotated[str, Field(min_length=1, max_length=1000)]
    args: Annotated[list[Annotated[str, Field(max_length=2000)]], Field(max_length=40)] = []


class Consent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirm: Literal[True]


class Trust(BaseModel):
    model_config = ConfigDict(extra="forbid")
    trusted: bool


@router.get("/mcp/servers")
async def mcp_servers(request: Request) -> dict[str, Any]:
    return {"servers": await svc_of(request).mcp.list_servers()}


@router.post("/mcp/servers", status_code=201)
async def mcp_add(body: McpServerIn, request: Request) -> dict[str, Any]:
    return await svc_of(request).mcp.add_server(body.name, body.command, body.args)


@router.post("/mcp/servers/{server_id}/enable")
async def mcp_enable(server_id: str, body: Consent, request: Request) -> dict[str, Any]:
    """POL-13: the user reviewed the exact command line in SCR-084 and confirmed."""
    svc = svc_of(request)
    server = await svc.mcp.enable(server_id)
    await svc.audit.record(
        correlation_id=new_id(),
        actor="user",
        event_type="mcp.server_enabled",
        risk_tier="high",
        outcome="approved",
        target_resource=server["name"],
        details={"command": server["command_or_url"], "args": server["args"], "tools": server["tools"]},
    )
    return server


@router.post("/mcp/servers/{server_id}/disable")
async def mcp_disable(server_id: str, request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    await svc.mcp.disable(server_id)
    return next(s for s in await svc.mcp.list_servers() if s["id"] == server_id)


@router.put("/mcp/servers/{server_id}/trust")
async def mcp_trust(server_id: str, body: Trust, request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    await svc.mcp.set_trusted(server_id, body.trusted)
    await svc.audit.record(
        correlation_id=new_id(),
        actor="user",
        event_type="mcp.server_trust_changed",
        risk_tier="high",
        outcome="allowed",
        target_resource=server_id,
        details={"trusted": body.trusted},
    )
    return next(s for s in await svc.mcp.list_servers() if s["id"] == server_id)


@router.delete("/mcp/servers/{server_id}", status_code=204)
async def mcp_remove(server_id: str, request: Request) -> Response:
    await svc_of(request).mcp.remove_server(server_id)
    return Response(status_code=204)
