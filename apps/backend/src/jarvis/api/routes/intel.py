"""Technology intelligence endpoints (OPENAPI.yaml: /intel/*)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from jarvis.app import svc_of

router = APIRouter(tags=["intel"])


class SourceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Annotated[str, Field(min_length=1, max_length=120)]
    category: Annotated[str, Field(min_length=1, max_length=40)]
    source_type: Literal["rss", "atom", "github_api", "cve_nvd"]
    url: Annotated[str, Field(min_length=10, max_length=2000)]
    poll_interval_minutes: Annotated[int, Field(ge=15, le=1440)] = 60


class SourcePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_enabled: bool | None = None
    poll_interval_minutes: Annotated[int, Field(ge=15, le=1440)] | None = None


@router.get("/intel/sources")
async def sources(request: Request) -> dict[str, Any]:
    return {"sources": await svc_of(request).intel.list_sources()}


@router.post("/intel/sources", status_code=201)
async def add_source(body: SourceIn, request: Request) -> dict[str, Any]:
    return await svc_of(request).intel.add_source(
        body.name, body.category, body.source_type, body.url, body.poll_interval_minutes
    )


@router.post("/intel/sources/defaults")
async def add_defaults(request: Request) -> dict[str, Any]:
    return {"sources": await svc_of(request).intel.add_default_sources()}


@router.patch("/intel/sources/{source_id}")
async def patch_source(source_id: str, body: SourcePatch, request: Request) -> dict[str, Any]:
    return await svc_of(request).intel.update_source(source_id, body.is_enabled, body.poll_interval_minutes)


@router.delete("/intel/sources/{source_id}", status_code=204)
async def delete_source(source_id: str, request: Request) -> Response:
    await svc_of(request).intel.delete_source(source_id)
    return Response(status_code=204)


class SyncIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_ids: list[str] | None = None
    force: bool = True


@router.post("/intel/sync")
async def sync(body: SyncIn, request: Request) -> dict[str, Any]:
    return await svc_of(request).intel.sync(body.source_ids, body.force)


@router.get("/intel/items")
async def items(
    request: Request,
    q: Annotated[str | None, Query(max_length=200)] = None,
    category: Annotated[str | None, Query(max_length=40)] = None,
    source_type: Annotated[str | None, Query(pattern="^(rss|atom|github_api|cve_nvd)$")] = None,
    bookmarked: bool | None = None,
    unread: bool | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict[str, Any]:
    return {
        "items": await svc_of(request).intel.list_items(
            q=q,
            category=category,
            source_type=source_type,
            bookmarked=bookmarked,
            unread=unread,
            limit=limit,
            offset=offset,
        )
    }


class ItemPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_read: bool | None = None
    is_bookmarked: bool | None = None


@router.patch("/intel/items/{item_id}")
async def patch_item(item_id: str, body: ItemPatch, request: Request) -> dict[str, Any]:
    return await svc_of(request).intel.mark(item_id, body.is_read, body.is_bookmarked)


@router.post("/intel/items/{item_id}/summarize")
async def summarize_item(item_id: str, request: Request) -> dict[str, Any]:
    return await svc_of(request).intel.summarize(item_id)


@router.post("/intel/items/{item_id}/save")
async def save_item(item_id: str, request: Request) -> dict[str, Any]:
    return await svc_of(request).intel.save_to_knowledge(item_id)


@router.post("/intel/briefing")
async def tech_briefing(request: Request, hours: Annotated[int, Query(ge=1, le=168)] = 24) -> dict[str, Any]:
    return await svc_of(request).intel.tech_briefing(hours)


@router.get("/intel/briefings")
async def briefings(request: Request) -> dict[str, Any]:
    rows = await svc_of(request).db.fetchall(
        "SELECT id, briefing_type, title, markdown_content, created_at FROM intel_briefings"
        " ORDER BY created_at DESC LIMIT 30"
    )
    return {"briefings": rows}
