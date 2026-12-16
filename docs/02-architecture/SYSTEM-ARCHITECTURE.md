# System Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the end-to-end system architecture of JARVIS AI as a local-first personal desktop assistant running on Ubuntu 24.04 LTS (GNOME, Wayland/X11), integrating a Tauri 2 + React desktop shell, a Python FastAPI modular monolith, local/hybrid AI runtimes, and SQLite WAL + `sqlite-vec` persistence.

## 2. Scope & Dependencies

- **Scope:** Process topology, trust boundaries, inter-process communication, subsystem composition, and deployment footprint.
- **Dependencies:** [PRD.md](../01-product/PRD.md), [ADR-001](../15-decisions/ADR-001-LOCAL-FIRST.md)–[ADR-007](../15-decisions/ADR-007-CROSS-PLATFORM.md), [SECURITY-ARCHITECTURE.md](../09-security/SECURITY-ARCHITECTURE.md).

## 3. System Context & Container Diagrams

```mermaid
flowchart TB
    subgraph Workstation["Ubuntu 24.04 LTS Workstation (Unprivileged User Session)"]
        User(["User (Voice / Keyboard / Mouse)"])
        Tauri["Tauri 2 Desktop App\n(Rust Shell + React/TS UI)\nMain Window + Floating Orb + Tray"]
        Backend["FastAPI Modular Monolith\n(127.0.0.1:ephemeral)\nOrchestrator, Voice, Memory, Automation, Tools"]
        Ollama["Ollama Daemon\n(127.0.0.1:11434)\nQwen / Llama / Embed / Vision"]
        DB[("SQLite WAL + FTS5 + sqlite-vec\n~/.local/share/jarvis-ai/jarvis.db")]
        Keyring["OS Keyring (libsecret / GNOME Keyring)"]
        OS["Linux Desktop Layer\nPipeWire | XDG Portal | D-Bus | AT-SPI | Docker"]
    end

    Cloud["Optional Cloud AI & Feeds\n(OpenAI / Anthropic / Gemini / RSS / GitHub)"]

    User --> Tauri
    Tauri <-->|"Authenticated HTTP/WS + Tauri IPC"| Backend
    Tauri <-->|"Native Keyring / Tray / Hotkeys"| OS
    Backend <-->|"Async SQL + vec0"| DB
    Backend <-->|"Local HTTP Inference"| Ollama
    Backend <-->|"Portal / D-Bus / Subprocess (Typed Tools)"| OS
    Backend -.->|"Consent-Gated Optional Outbound"| Cloud
    Backend <-->|"Read Secrets via Bridge"| Keyring
```

## 4. Architectural Principles & Decisions

| Principle | Implementation Mechanism | Reference |
| :--- | :--- | :--- |
| **Local-First Sovereignty** | Core chat, voice, memory, monitoring, and scheduling run with zero internet | `ADR-001` |
| **Low Footprint Modular Monolith** | Single Python core + single Tauri shell; models loaded on demand and unloaded when idle | `ADR-002`, `ADR-005` |
| **Single-File ACID + Vector Storage** | SQLite WAL + `sqlite-vec` keeps relational records & embeddings transactionally aligned | `ADR-003` |
| **Zero-Trust Tool Execution** | Typed `ToolRegistry`, Pydantic validation, risk tiers, `ApprovalEngine`, no raw shell | `ADR-006` |
| **OS-Respectful Desktop Control** | Capability-driven `PlatformDesktopAdapter` honoring Wayland Portals and X11 | `ADR-007` |

## 5. Component Responsibilities

1. **Tauri 2 Shell (`apps/desktop/src-tauri`):** Spawns and supervises the FastAPI backend sidecar, generates per-boot 256-bit session token, manages system tray (`SCR-089`), floating Voice Orb window (`SCR-087`), global hotkeys, and OS keyring bridge.
2. **React Frontend (`apps/desktop/src`):** Renders 90 screens (`SCR-001`–`SCR-090`) using Tailwind CSS, shadcn/ui, ReUI, Zustand, and TanStack Query; streams live events over `/ws/v1/events`.
3. **FastAPI Core (`apps/backend`):** Houses modular domains (`ai`, `voice`, `vision`, `desktop`, `memory`, `developer`, `system`, `automation`, `intelligence`, `productivity`, `plugins`, `security`) wired through an internal `EventBus` and `ServiceContainer`.
4. **Local AI & Audio Runtimes:** Ollama manages LLM/VLM/embedding weights; in-process/bounded-pool Python runtimes host `openWakeWord`, `Silero VAD`, `Faster Whisper`, `Piper`, and `Kokoro`.

## 6. Data Flow, Error Handling & Security

- **Lifecycle Boot Sequence:** Tauri starts -> acquires/verifies OS keyring secrets -> launches Python FastAPI with random free localhost port + ephemeral session secret -> waits for `/api/v1/ready` (`< 3s` target, `PERF-001`) -> mounts UI.
- **Error Handling:** All subsystem failures convert into typed errors (`ERR_*`) in [API-ERROR-CATALOG.md](../07-api/API-ERROR-CATALOG.md) and degrade gracefully (e.g., Ollama down -> UI prompts local model start or consent-gated cloud fallback).
- **Security:** `127.0.0.1`-only binding, bearer auth on every REST/WS call, non-root check on startup (`SEC-001`), and Emergency Stop preemption (`SEC-011`).

## 7. Performance, Edge Cases & Acceptance Criteria

- **Performance:** Idle RAM target `< 300 MB` (excl. AI models), idle CPU `< 2%` (`PERF-002`, `PERF-003`).
- **Edge Cases:** Orphaned backend prevention via parent-PID heartbeat; corrupt WAL recovery check on startup; headless/X11/Wayland auto-detection.
- **Acceptance & Testing:** Verified via Phase 0 POC gates, `INTEGRATION-TEST-PLAN.md`, and `PERFORMANCE-TEST-PLAN.md`.

## 8. Related Documents

- [HIGH-LEVEL-DESIGN.md](HIGH-LEVEL-DESIGN.md) | [LOW-LEVEL-DESIGN.md](LOW-LEVEL-DESIGN.md) | [BACKEND-ARCHITECTURE.md](BACKEND-ARCHITECTURE.md) | [FRONTEND-ARCHITECTURE.md](FRONTEND-ARCHITECTURE.md)
