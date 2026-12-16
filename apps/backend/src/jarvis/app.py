"""Application factory and service container (BACKEND-ARCHITECTURE.md §3)."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from jarvis import __version__
from jarvis.ai.chat import ChatService
from jarvis.ai.models import ModelService
from jarvis.ai.providers.base import LLMProvider
from jarvis.ai.providers.ollama import OllamaProvider
from jarvis.ai.tools.builtin.core import register_core_tools
from jarvis.ai.tools.builtin.developer import register_developer_tools
from jarvis.ai.tools.builtin.memory import register_memory_tools
from jarvis.ai.tools.builtin.productivity import register_productivity_tools
from jarvis.ai.tools.builtin.workflow import register_workflow_tools
from jarvis.ai.tools.context import ToolContext
from jarvis.ai.tools.executor import ToolExecutor
from jarvis.ai.tools.registry import ToolRegistry
from jarvis.automation.engine import WorkflowService
from jarvis.config import Settings
from jarvis.db.backup import create_backup
from jarvis.db.database import Database
from jarvis.desktop.platform import PlatformAdapter, detect_platform
from jarvis.developer.mcp import MCPManager
from jarvis.developer.service import DeveloperService
from jarvis.errors import JarvisError
from jarvis.events.bus import EventBus
from jarvis.intel.service import IntelService
from jarvis.memory.extraction import MemoryExtractor
from jarvis.memory.knowledge import KnowledgeService
from jarvis.memory.retrieval import Embedder
from jarvis.memory.service import MemoryService
from jarvis.plugins.manager import PluginManager
from jarvis.productivity.service import ProductivityService
from jarvis.security.approvals import ApprovalEngine
from jarvis.security.audit import AuditLog
from jarvis.security.auth import SecurityMiddleware
from jarvis.security.emergency_stop import EmergencyStop
from jarvis.security.keyring import KeyringStore
from jarvis.security.path_guard import PathGuard
from jarvis.system.monitor import SystemMonitor
from jarvis.util import new_id, now_iso
from jarvis.vision.service import purge, register_vision, retention
from jarvis.voice.service import VoiceService

log = logging.getLogger(__name__)
METRICS_RETENTION_DAYS = 30


@dataclass
class Services:
    settings: Settings
    db: Database
    bus: EventBus
    audit: AuditLog
    approvals: ApprovalEngine
    estop: EmergencyStop
    path_guard: PathGuard
    platform: PlatformAdapter
    monitor: SystemMonitor
    registry: ToolRegistry
    executor: ToolExecutor
    provider: LLMProvider
    models: ModelService
    chat: ChatService
    voice: VoiceService
    keyring: KeyringStore
    memory: MemoryService
    knowledge: KnowledgeService
    extractor: MemoryExtractor
    productivity: ProductivityService
    intel: IntelService
    developer: DeveloperService
    mcp: MCPManager
    workflows: WorkflowService
    plugins: PluginManager
    started_at: str
    ready: bool = False


def build_services(
    settings: Settings, *, provider: LLMProvider | None = None, platform: PlatformAdapter | None = None
) -> Services:
    settings.ensure_dirs()
    db = Database(settings.db_path)
    db.migrate()
    bus = EventBus()
    audit = AuditLog(db)
    approvals = ApprovalEngine(db, bus, settings.approval_ttl_s)
    estop = EmergencyStop()
    path_guard = PathGuard(list(settings.approved_fs_roots))
    platform = platform or detect_platform()
    monitor = SystemMonitor(db, bus, settings.metrics_interval_s, settings.metrics_persist_every)
    registry = ToolRegistry()
    register_core_tools(registry)
    register_vision(registry)
    register_memory_tools(registry)
    register_productivity_tools(registry)
    register_developer_tools(registry)
    provider = provider or OllamaProvider(settings.ollama_url)

    holder: dict[str, Services] = {}

    def ctx_factory(cid: str, actor: str) -> ToolContext:
        return ToolContext(
            correlation_id=cid,
            actor=actor,
            db=db,
            bus=bus,
            settings=settings,
            path_guard=path_guard,
            platform=platform,
            monitor=monitor,
            services=holder.get("svc"),
        )

    executor = ToolExecutor(registry, approvals, audit, estop, ctx_factory)
    models = ModelService(db, provider)
    embedder = Embedder(provider, models)
    memory = MemoryService(db, bus, embedder)
    knowledge = KnowledgeService(db, bus, embedder, path_guard, estop)
    chat = ChatService(db, bus, provider, registry, executor, estop, models, memory)
    extractor = MemoryExtractor(db, provider, models, memory)

    async def auto_extract(cid: str) -> None:
        if await models.get_setting("memory.auto_extract", False):
            await extractor.propose(cid)

    chat.post_turn_hooks.append(auto_extract)
    productivity = ProductivityService(db, bus, platform, knowledge, monitor)
    intel = IntelService(db, bus, provider, models, knowledge, platform)
    developer = DeveloperService(db, bus, path_guard)
    mcp = MCPManager(db, bus, registry)
    workflows = WorkflowService(
        db,
        bus,
        registry,
        executor,
        approvals,
        estop,
        audit,
        provider,
        models,
        developer,
        approval_ttl_s=settings.approval_ttl_s,
    )
    register_workflow_tools(registry, workflows)
    plugins = PluginManager(db, bus, registry, settings.data_dir, path_guard)

    async def retention_cleanup() -> dict[str, int]:
        expired = await memory.expire()
        cutoff = (datetime.now(UTC) - timedelta(days=METRICS_RETENTION_DAYS)).isoformat()
        metrics = await db.execute("DELETE FROM system_metrics_snapshots WHERE recorded_at < ?", (cutoff,))
        return {"memories_expired": expired, "metrics_pruned": metrics}

    async def backup_job() -> dict[str, Any]:
        return await create_backup(db, settings.data_dir)

    workflows.system_handlers.update(
        {
            "intel_sync": lambda: intel.sync(force=False),
            "briefing": productivity.daily_briefing,
            "retention_cleanup": retention_cleanup,
            "backup": backup_job,
        }
    )
    svc = Services(
        settings=settings,
        db=db,
        bus=bus,
        audit=audit,
        approvals=approvals,
        estop=estop,
        path_guard=path_guard,
        platform=platform,
        monitor=monitor,
        registry=registry,
        executor=executor,
        provider=provider,
        models=models,
        chat=chat,
        voice=VoiceService(settings.data_dir / "models", chat, audit),
        keyring=KeyringStore(),
        memory=memory,
        knowledge=knowledge,
        extractor=extractor,
        productivity=productivity,
        intel=intel,
        developer=developer,
        mcp=mcp,
        workflows=workflows,
        plugins=plugins,
        started_at=now_iso(),
    )
    holder["svc"] = svc
    return svc


async def load_persisted_state(svc: Services) -> None:
    """Register the active provider, then restore user roots and tool overrides from app_settings."""
    base_url = getattr(svc.provider, "base_url", None)
    await svc.db.execute(
        "INSERT INTO ai_providers(id, name, provider_type, base_url, is_local, is_enabled, requires_cloud_consent,"
        " updated_at) VALUES (?,?,?,?,?,1,?,?) ON CONFLICT(id) DO UPDATE SET base_url = excluded.base_url,"
        " updated_at = excluded.updated_at",
        (
            svc.provider.provider_id,
            svc.provider.provider_id,
            svc.provider.provider_type,
            base_url,
            int(svc.provider.is_local),
            int(not svc.provider.is_local),
            now_iso(),
        ),
    )
    roots = await svc.models.get_setting("security.approved_fs_roots", None)
    if roots:
        merged = [*svc.settings.approved_fs_roots, *(Path(r) for r in roots)]
        svc.path_guard.set_roots(merged)
    overrides = await svc.models.get_setting("security.tool_overrides", {}) or {}
    svc.executor.overrides.force_approval = set(overrides.get("force_approval", []))
    svc.executor.overrides.disabled = set(overrides.get("disabled", []))


def create_app(
    settings: Settings, token: str, *, services: Services | None = None, start_background: bool = True
) -> FastAPI:
    svc = services or build_services(settings)

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        await load_persisted_state(svc)
        await svc.voice.restore()
        await purge(svc)
        if start_background:
            await svc.monitor.start()
            await svc.productivity.start()
            await svc.mcp.restore()
            await svc.plugins.restore()
        await svc.workflows.start(background=start_background)
        await svc.audit.record(
            correlation_id=new_id(),
            actor="system",
            event_type="app.started",
            risk_tier="low",
            outcome="allowed",
            details={"version": __version__},
        )
        svc.ready = True
        cleaner = asyncio.create_task(retention(svc)) if start_background else None
        try:
            yield
        finally:
            svc.ready = False
            if cleaner:
                cleaner.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await cleaner
            await svc.voice.close()
            await svc.workflows.stop()
            await svc.estop.cancel_inflight()
            await svc.monitor.stop()
            await svc.productivity.stop()
            await svc.mcp.shutdown()
            await svc.plugins.shutdown()
            if isinstance(svc.provider, OllamaProvider):
                await svc.provider.aclose()
            svc.db.close()

    app = FastAPI(
        title="JARVIS AI Local API",
        version=__version__,
        lifespan=lifespan,
        docs_url="/api/docs" if settings.dev_mode else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if settings.dev_mode else None,
    )
    app.state.svc = svc
    app.state.token = token

    @app.exception_handler(JarvisError)
    async def _jarvis_error(request: Request, exc: JarvisError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status,
            content={
                "code": exc.code,
                "message": exc.message,
                "correlation_id": new_id(),
                "recoverable": exc.recoverable,
                "details": exc.details,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [{k: err[k] for k in ("loc", "type") if k in err} for err in exc.errors()]
        return JSONResponse(
            status_code=422,
            content={
                "code": "ERR_VAL_INVALID_INPUT",
                "message": "Request failed validation.",
                "correlation_id": new_id(),
                "recoverable": True,
                "details": {"errors": errors},
            },
        )

    from jarvis.api.routes import (
        ai,
        automation,
        chat,
        desktop,
        developer,
        intel,
        memory,
        productivity,
        security,
        system,
        tools,
        vision,
        voice,
        ws,
    )

    for module in (
        voice,
        vision,
        system,
        chat,
        ai,
        desktop,
        security,
        tools,
        memory,
        productivity,
        intel,
        developer,
        automation,
    ):
        app.include_router(module.router, prefix="/api/v1")
    app.include_router(ws.router)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["authorization", "content-type"],
    )
    app.add_middleware(
        SecurityMiddleware,
        token=token,
        allowed_origins=settings.allowed_origins,
        max_body=settings.max_body_bytes,
        rate_per_min=settings.mutating_rate_per_min,
    )
    return app


def svc_of(request: Any) -> Services:
    return request.app.state.svc  # type: ignore[no-any-return]
