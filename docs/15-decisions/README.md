# Architecture Decision Records (ADRs) — Index

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Document all foundational architecture evaluations, selected trade-offs, risks, and future migration paths for JARVIS AI.

## 2. ADR Registry

| ADR ID | Decision Title | Status | Covered Evaluations (Section 12) | Document |
| :--- | :--- | :---: | :--- | :--- |
| `ADR-001` | Local-First Architecture & IPC/Transport | Accepted | Local-first vs SaaS; REST vs native IPC; WebSocket vs SSE | [ADR-001-LOCAL-FIRST.md](ADR-001-LOCAL-FIRST.md) |
| `ADR-002` | Tauri 2 Desktop Shell vs Electron | Accepted | Tauri vs Electron | [ADR-002-TAURI.md](ADR-002-TAURI.md) |
| `ADR-003` | SQLite WAL + sqlite-vec vs External DBs | Accepted | SQLite vs PostgreSQL vs MongoDB; Local vector vs external vector DB | [ADR-003-SQLITE.md](ADR-003-SQLITE.md) |
| `ADR-004` | Hybrid Local-First AI with Consent-Gated Cloud | Accepted | Local AI vs Cloud AI | [ADR-004-HYBRID-AI.md](ADR-004-HYBRID-AI.md) |
| `ADR-005` | Python Modular Monolith & Shared Agent Engine | Accepted | Modular monolith vs microservices; Python vs Node.js vs Go; LangGraph vs custom lightweight; Separate workers vs shared process | [ADR-005-MODULAR-MONOLITH.md](ADR-005-MODULAR-MONOLITH.md) |
| `ADR-006` | Typed Tool Registry & Risk-Tiered Approval Engine | Accepted | Tool sandboxing, risk tiers, zero raw shell | [ADR-006-TOOL-PERMISSIONS.md](ADR-006-TOOL-PERMISSIONS.md) |
| `ADR-007` | Cross-Platform Adapter Layer & Wayland/X11 Strategy | Accepted | Cross-platform expansion; Wayland vs X11 capabilities | [ADR-007-CROSS-PLATFORM.md](ADR-007-CROSS-PLATFORM.md) |

## 3. Complete 11-Topic Decision Summary Matrix

| Evaluation Topic | Alternatives Considered | Selected Approach | Primary Rationale |
| :--- | :--- | :--- | :--- |
| **Desktop Shell** | Tauri 2 vs Electron | **Tauri 2 (Rust + WebKitGTK)** | Lower idle memory (`<300 MB` target), native Rust tray/keyring/D-Bus access, smaller binaries |
| **Primary Database** | SQLite vs PostgreSQL vs MongoDB | **SQLite (WAL mode)** | Zero-daemon single-file persistence, ACID transactions, FTS5, effortless local backup |
| **Vector Search** | `sqlite-vec` vs Qdrant/Chroma/Milvus | **`sqlite-vec` (in-process)** | Transactional consistency with relational rows; zero extra background daemon RAM |
| **AI Orchestration Language** | Python vs Node.js vs Go | **Python 3.12+ (FastAPI)** | Native ecosystem for Faster Whisper, openWakeWord, Silero VAD, Piper/Kokoro, LangGraph, Pydantic |
| **AI Execution Topology** | Local AI vs Cloud AI | **Hybrid (Local-first Ollama + consent-gated cloud)** | Offline sovereignty, zero mandatory cost, optional frontier reasoning with privacy gate |
| **Backend Topology** | Modular Monolith vs Microservices | **Modular Monolith** | Meets `<300 MB` RAM & `<3s` boot targets; avoids IPC/container overhead on a single laptop |
| **Orchestrator Framework** | LangGraph vs Custom Lightweight State Graph | **Lightweight State-Graph Engine (LangGraph-compatible)** | Deterministic checkpointing & cancellation without heavy framework lock-in |
| **Control Plane Transport** | REST vs Tauri Native IPC | **Authenticated Local REST + Tauri IPC for OS native** | OpenAPI contract + generated TS types for business logic; Tauri IPC for tray/keyring/windows |
| **Streaming Protocol** | WebSocket vs SSE | **WebSocket (`/ws/v1/events`)** | Bidirectional duplex needed for audio frames, barge-in cancel, approvals, and token streaming |
| **Linux Display Automation** | Wayland Portals vs X11 Native | **Dual Adapter (Wayland XDG Portals primary, X11 fallback)** | Respects Ubuntu 24.04 default Wayland security without disabling X11 setups |
| **AI Worker Concurrency** | Separate AI Worker Processes vs Shared Process | **Shared AsyncIO Process + Bounded Thread/Process Pool + Ollama Daemon** | Avoids multi-interpreter RAM bloat while isolating CPU-bound STT/OCR from the event loop |

## 4. Related Documents

- [SYSTEM-ARCHITECTURE.md](../02-architecture/SYSTEM-ARCHITECTURE.md) | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) | [ARCHITECTURE-REVIEW.md](../16-validation/ARCHITECTURE-REVIEW.md)
