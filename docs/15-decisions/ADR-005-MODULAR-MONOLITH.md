# ADR-005: Python Modular Monolith, Orchestration & Worker Model

**Version:** 1.0.0 | **Status:** Accepted | **Date:** 2026-12-16

---

## 1. Context

We must select the backend language, service topology, AI orchestration framework, and AI worker process model for JARVIS AI while meeting `< 300 MB` idle core RAM (`PERF-002`), `< 3s` startup (`PERF-001`), and clean modularity across 17 specialized agent roles.

## 2. Alternatives Considered

### Backend Language: Python vs Node.js vs Go
- **Go:** Fast startup and low RAM, but lacks native Python bindings for `openWakeWord`, `Silero VAD`, `Faster Whisper` (`ctranslate2`), `Piper`/`Kokoro`, and `sqlite-vec` ML workflows—forcing fragile CGo or sidecar sprawl.
- **Node.js / TypeScript:** Shares language with frontend, but ML/audio/OCR/AT-SPI ecosystem lags Python significantly.
- **Python 3.12+ (FastAPI + AsyncIO + Pydantic v2):** First-class support for local AI, audio ML, `psutil`, D-Bus (`dbus-next`), Playwright, and `APScheduler`.

### Service Topology: Modular Monolith vs Microservices
- **Microservices (separate FastAPI/gRPC services per domain):** Excess RAM (50–100 MB per Python interpreter), complex startup ordering, IPC serialization overhead.
- **Modular Monolith:** Single Python FastAPI process organized into strictly bounded domain packages communicating via internal Event Bus (`EVENT-DRIVEN-ARCHITECTURE.md`) and typed Python interfaces.

### Agent Orchestration: LangGraph vs Custom Lightweight State Graph
- **Heavy Multi-Agent Framework (CrewAI/AutoGen spawning loops):** High prompt overhead, opaque control flow, harder deterministic cancellation.
- **Lightweight State-Graph Orchestrator (LangGraph or minimalist compatible state machine):** Explicit typed state transitions, step checkpointing, conditional routing, and clean `asyncio.CancelledError` propagation.

### AI Workers: Separate Worker Processes vs Shared Process
- **Separate Dedicated Worker Processes per Agent:** Unacceptable RAM overhead (`17 x Python interpreters`).
- **Shared Process + Bounded Executors + External Ollama Daemon:** LLM weights live in `ollama` (loaded/unloaded on demand); CPU-heavy Faster Whisper / OCR / embedding batches run in bounded `ThreadPoolExecutor` / on-demand `ProcessPoolExecutor` (1–2 workers max) with idle unloading (`PERF-008`).

## 3. Selected Approach

Build a **Python 3.12+ FastAPI Modular Monolith** implementing a **shared single-process state-graph orchestrator** across all 17 agent roles, delegating heavy inference to Ollama and bounded on-demand worker pools.

## 4. Rationale

- Minimizes idle memory footprint and startup latency while preserving strict module boundaries.
- Keeps the 17 agent roles (`AGENT-REGISTRY.md`) as lightweight routing profiles + scoped tool groups rather than 17 independent LLM loops.

## 5. Trade-offs & Risks

- **Risk:** A synchronous blocking call (e.g., `faster-whisper` or `pypdf` parsing) inside an `async def` handler can freeze WebSocket heartbeats and UI responsiveness.
- **Mitigation:** Enforce AsyncIO discipline (`CONCURRENCY-MODEL.md`): all CPU/blocking I/O must run via `asyncio.to_thread` or bounded worker queues with strict timeouts (`SEC-009`).

## 6. Future Migration Strategy

Because modules communicate only through internal service interfaces and the `EventBus`, any high-load subsystem (e.g., dedicated voice daemon or heavy indexer) can be extracted into an out-of-process worker later without altering API or UI contracts.

## 7. Related Documents

- [BACKEND-ARCHITECTURE.md](../02-architecture/BACKEND-ARCHITECTURE.md) | [AGENT-ARCHITECTURE.md](../03-ai/AGENT-ARCHITECTURE.md) | [CONCURRENCY-MODEL.md](../02-architecture/CONCURRENCY-MODEL.md)
