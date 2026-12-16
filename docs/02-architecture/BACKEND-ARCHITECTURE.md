# Backend Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the internal architecture of the Python 3.12+ FastAPI modular monolith (`apps/backend`) serving local REST APIs, bidirectional WebSockets, AI agent orchestration, voice processing, desktop integration, and background scheduling.

## 2. Modular Monolith Layers

```mermaid
flowchart TB
    API["Transport Layer: FastAPI REST (/api/v1) + WebSocket (/ws/v1/events)"]
    Auth["Auth & Rate-Limit Middleware (127.0.0.1 + Bearer Token)"]
    AppServices["Domain Services: Chat, Voice, Vision, Memory, Dev, System, Auto, Intel, Prod, Plugins"]
    Orch["Shared Orchestrator + ToolRegistry + Policy/Approval Engine"]
    Adapters["Adapters: LLM Providers | Platform Desktop | DevTools | MCP"]
    Data["SQLite WAL + FTS5 + sqlite-vec + Local Filesystem"]

    API --> Auth --> AppServices
    AppServices --> Orch
    Orch --> Adapters
    AppServices --> Data
    Adapters --> Data
```

## 3. Core Architectural Rules

1. **Non-Root Startup Guard (`SEC-001`):** `main.py` checks `os.geteuid() == 0` at boot and aborts immediately with exit code `1` if executed as `root`.
2. **Lifespan Management:** FastAPI `lifespan` initializes SQLite WAL pragmas, runs pending migrations, starts the `EventBus`, mounts `APScheduler`, starts `SystemMonitor` collector, and registers graceful SIGTERM/SIGINT shutdown (unloading models & flushing audit logs).
3. **Domain Encapsulation:** Domain modules never query another module's internal SQLite tables directly; cross-domain coordination occurs via typed service methods or `EventBus` domain events.
4. **On-Demand Heavy Resource Loading (`PERF-008`):** `Faster Whisper`, `Piper`/`Kokoro`, `OCR`, and local embedding models load lazily on first request and release memory after configurable idle TTL (`ModelLifecycleManager`).

## 4. Parent-Child Watchdog & Sidecar Lifecycle

- Tauri spawns `uvicorn` / packaged Python core passing `--port 0` (or pre-bound port) and writes the ephemeral session token over `stdin`/secure pipe (never CLI args visible in `ps aux`).
- Backend monitors parent PID liveness (`os.getppid()`) every 2 seconds and initiates clean shutdown if Tauri exits unexpectedly.

## 5. Error Handling, Security & Testing

- Global FastAPI exception handler maps `JarvisError` subclasses and Pydantic `ValidationError` into canonical [API-ERROR-CATALOG.md](../07-api/API-ERROR-CATALOG.md) JSON payloads.
- Tested standalone using `pytest` + `httpx.AsyncClient` against temporary SQLite databases without requiring Tauri (`TEST-002`).

## 6. Related Documents

- [LOW-LEVEL-DESIGN.md](LOW-LEVEL-DESIGN.md) | [CONCURRENCY-MODEL.md](CONCURRENCY-MODEL.md) | [API-ARCHITECTURE.md](../07-api/API-ARCHITECTURE.md) | [ADR-005-MODULAR-MONOLITH.md](../15-decisions/ADR-005-MODULAR-MONOLITH.md)
