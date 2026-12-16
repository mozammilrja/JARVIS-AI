"""Memory & knowledge endpoints (OPENAPI.yaml: /memories, /knowledge, /memory/backup)."""

from __future__ import annotations

import asyncio
import hashlib
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query, Request, Response
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field

from jarvis.app import svc_of
from jarvis.errors import NotFound
from jarvis.util import new_id, now_iso

router = APIRouter(tags=["memory"])

MemoryTypeQ = Annotated[str | None, Query(pattern="^(working|episodic|semantic|procedural)$")]


class MemoryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: Annotated[str, Field(min_length=1, max_length=4000)]
    memory_type: Literal["working", "episodic", "semantic", "procedural"] = "semantic"
    summary: Annotated[str, Field(max_length=1000)] | None = None
    importance: Annotated[int, Field(ge=1, le=10)] = 5
    is_pinned: bool = False
    workspace_id: Annotated[str, Field(max_length=64)] | None = None
    expires_at: Annotated[str, Field(max_length=40)] | None = None


class MemoryPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: Annotated[str, Field(min_length=1, max_length=4000)] | None = None
    summary: Annotated[str, Field(max_length=1000)] | None = None
    importance: Annotated[int, Field(ge=1, le=10)] | None = None
    is_pinned: bool | None = None
    memory_type: Literal["working", "episodic", "semantic", "procedural"] | None = None
    expires_at: Annotated[str, Field(max_length=40)] | None = None
    status: Literal["active"] | None = None  # accepting a proposal


class SearchBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: Annotated[str, Field(min_length=1, max_length=1000)]
    k: Annotated[int, Field(ge=1, le=50)] = 10
    memory_types: list[Literal["working", "episodic", "semantic", "procedural"]] | None = None
    include_proposed: bool = False


class Confirm(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirm: Literal["PURGE"]


@router.get("/memories")
async def list_memories(
    request: Request,
    memory_type: MemoryTypeQ = None,
    status: Annotated[str, Query(pattern="^(active|proposed)$")] = "active",
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict[str, Any]:
    mem = svc_of(request).memory
    return {"memories": await mem.list(memory_type=memory_type, status=status, limit=limit, offset=offset)}


@router.post("/memories", status_code=201)
async def create_memory(body: MemoryCreate, request: Request) -> dict[str, Any]:
    return await svc_of(request).memory.create(**body.model_dump())


@router.post("/memories/search")
async def search_memories(body: SearchBody, request: Request) -> dict[str, Any]:
    results = await svc_of(request).memory.search(
        body.query, k=body.k, memory_types=body.memory_types, include_proposed=body.include_proposed
    )
    return {"results": results}


@router.patch("/memories/{memory_id}")
async def patch_memory(memory_id: str, body: MemoryPatch, request: Request) -> dict[str, Any]:
    mem = svc_of(request).memory
    changes = body.model_dump(exclude_none=True)
    status = changes.pop("status", None)
    row = await mem.update(memory_id, changes)
    if status:
        row = await mem.set_status(memory_id, status)
    return row


@router.delete("/memories/{memory_id}", status_code=204)
async def delete_memory(memory_id: str, request: Request) -> Response:
    await svc_of(request).memory.delete(memory_id)
    return Response(status_code=204)


@router.get("/memories/export")
async def export_memories(
    request: Request, fmt: Annotated[str, Query(alias="format", pattern="^(json|markdown)$")] = "json"
) -> PlainTextResponse:
    body = await svc_of(request).memory.export("markdown" if fmt == "markdown" else "json")
    media = "text/markdown" if fmt == "markdown" else "application/json"
    return PlainTextResponse(body, media_type=media)


@router.post("/memories/purge")
async def purge_memories(body: Confirm, request: Request) -> dict[str, Any]:
    """Instant purge (MEMORY-012). POL-14: explicit typed confirmation from the UI + audit."""
    svc = svc_of(request)
    n = await svc.memory.purge_all()
    await svc.audit.record(
        correlation_id=new_id(),
        actor="user",
        event_type="memory.purged",
        risk_tier="critical",
        outcome="allowed",
        details={"count": n, "policy": "POL-14"},
    )
    return {"purged": n}


class IndexBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    root: Annotated[str, Field(min_length=1, max_length=4096)]
    workspace_id: Annotated[str, Field(max_length=64)] | None = None


@router.post("/knowledge/index", status_code=202)
async def index_knowledge(body: IndexBody, request: Request) -> dict[str, Any]:
    job = svc_of(request).knowledge.start_index(body.root, body.workspace_id)
    return job.public()


@router.get("/knowledge/jobs/{job_id}")
async def index_job(job_id: str, request: Request) -> dict[str, Any]:
    job = svc_of(request).knowledge.jobs.get(job_id)
    if job is None:
        raise NotFound("Index job not found.", details={"job_id": job_id})
    return job.public()


@router.get("/knowledge/documents")
async def documents(request: Request) -> dict[str, Any]:
    return {"documents": await svc_of(request).knowledge.list_documents()}


@router.delete("/knowledge/documents/{document_id}", status_code=204)
async def delete_document(document_id: str, request: Request) -> Response:
    await svc_of(request).knowledge.delete_document(document_id)
    return Response(status_code=204)


class KnowledgeSearch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: Annotated[str, Field(min_length=1, max_length=1000)]
    k: Annotated[int, Field(ge=1, le=30)] = 8


@router.post("/knowledge/search")
async def knowledge_search(body: KnowledgeSearch, request: Request) -> dict[str, Any]:
    return {"results": await svc_of(request).knowledge.search(body.query, k=body.k)}


@router.post("/memory/backup", status_code=201)
async def backup(request: Request) -> dict[str, Any]:
    """Consistent SQLite snapshot + SHA-256 sidecar file (MEMORY-013)."""
    svc = svc_of(request)
    backups = svc.settings.data_dir / "backups"
    stamp = now_iso().replace(":", "").replace("-", "").split(".")[0]
    dest = backups / f"jarvis-{stamp}.db"

    def run() -> str:
        backups.mkdir(mode=0o700, exist_ok=True)
        svc.db.backup_to(dest)
        dest.chmod(0o600)
        digest = hashlib.sha256(dest.read_bytes()).hexdigest()
        side = dest.with_suffix(".db.sha256")
        side.write_text(f"{digest}  {dest.name}\n")
        side.chmod(0o600)
        return digest

    svc.estop.guard()
    digest = await asyncio.to_thread(run)
    await svc.audit.record(
        correlation_id=new_id(),
        actor="user",
        event_type="memory.backup_created",
        risk_tier="low",
        outcome="allowed",
        details={"file": dest.name},
    )
    return {"path": str(dest), "sha256": digest, "created_at": now_iso()}


@router.post("/conversations/{conversation_id}/memory/extract")
async def extract(conversation_id: str, request: Request) -> dict[str, Any]:
    """Propose memories from the recent turns; they stay 'proposed' until accepted (MEMORY-010)."""
    return {"proposals": await svc_of(request).extractor.propose(conversation_id)}


@router.post("/conversations/{conversation_id}/memory/summarize", status_code=201)
async def summarize(conversation_id: str, request: Request) -> dict[str, Any]:
    """Store an episodic summary of the conversation (MEMORY-002)."""
    return await svc_of(request).extractor.summarize(conversation_id)
