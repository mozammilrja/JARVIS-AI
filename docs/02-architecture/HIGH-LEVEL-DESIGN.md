# High-Level Design (HLD) — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define logical subsystem boundaries, inter-module communication paths, trust zones, and primary runtime pipelines across JARVIS AI.

## 2. Subsystem Decomposition

```mermaid
flowchart LR
    subgraph Presentation["Presentation Layer (Tauri + React)"]
        UI["Main Workspace (SCR-001..086)"]
        Orb["Floating Voice Orb (SCR-087)"]
        Tray["System Tray & Palette (SCR-088..090)"]
    end

    subgraph ControlPlane["FastAPI Control & Event Plane"]
        REST["REST Router (/api/v1/*)"]
        WS["WebSocket Hub (/ws/v1/events)"]
        Bus["Internal Async EventBus"]
    end

    subgraph CoreDomains["Domain Modules (Modular Monolith)"]
        Orch["Agent Orchestrator (17 Roles)"]
        Voice["Voice Pipeline (Wake/VAD/STT/TTS)"]
        Vision["Vision & OCR Engine"]
        Mem["Memory & RAG Service"]
        Dev["Developer & DevTool Adapters"]
        Auto["Workflow DAG & APScheduler"]
        Intel["Tech Intel & Productivity"]
        Desk["Desktop & System Telemetry"]
    end

    subgraph SecurityPlane["Cross-Cutting Security Plane"]
        Policy["PolicyEngine & ToolRegistry"]
        Approval["ApprovalEngine"]
        Audit["AuditLogger & E-Stop"]
    end

    Presentation <--> ControlPlane
    ControlPlane <--> CoreDomains
    CoreDomains --> Policy
    Policy --> Approval
    Policy --> Audit
```

## 3. Core Runtime Flows

### 3.1 Request & Agent Execution Flow
1. User sends text or voice transcript -> `SupervisorAgent` classifies intent and builds execution context (working memory + RAG recall from `MemoryService`).
2. `PlannerAgent` (for multi-step requests) or direct domain routing activates scoped agent role (`DeveloperAgent`, `DesktopAgent`, etc.).
3. Proposed tool calls go through `ToolRegistry.validate()` -> `PolicyEngine.evaluate(risk_tier, scope)`:
   - `Allow` / `Allow within approved scope` -> executes immediately.
   - `Require approval` -> suspends execution, emits `approval.requested` over WS, awaits user decision in `SCR-090` / `SCR-078`.
   - `Deny` -> returns security denial error to orchestrator.
4. `VerificationAgent` validates critical outputs before streaming final response and updating episodic/working memory.

### 3.2 Real-Time Voice Pipeline Flow
Audio Input (PipeWire) -> `openWakeWord` (ring buffer) / Push-to-Talk -> `Silero VAD` endpointing -> `Faster Whisper` STT -> `SupervisorAgent` -> Token Stream -> Sentence Chunker -> `Piper` / `Kokoro` TTS -> PipeWire Output (interruptible on `VOICE-008` barge-in).

## 4. Trust Boundaries

- **Zone A (Trusted UI/Shell):** User-controlled Tauri desktop process.
- **Zone B (Trusted Local Core):** FastAPI backend running under same non-root UID, authenticated via per-boot token.
- **Zone C (Policy-Gated OS Surface):** Filesystem roots, approved apps, Git/Docker, XDG Desktop Portals.
- **Zone D (Untrusted External Inputs):** Web pages, RSS/GitHub feeds, PDFs, emails, MCP server outputs (`SEC-007`).

## 5. Error Handling, Performance & Related Docs

- **Error Handling:** Circuit breakers on cloud LLMs & RSS sources; bounded retries with exponential backoff; immediate `EmergencyStop` cancellation signal across all active tasks.
- **Performance:** Zero-copy audio ring buffers, streaming sentence-level TTS synthesis to overlap LLM generation with speech playback.
- **Related Documents:** [SYSTEM-ARCHITECTURE.md](SYSTEM-ARCHITECTURE.md) | [LOW-LEVEL-DESIGN.md](LOW-LEVEL-DESIGN.md) | [EVENT-DRIVEN-ARCHITECTURE.md](EVENT-DRIVEN-ARCHITECTURE.md) | [AGENT-ARCHITECTURE.md](../03-ai/AGENT-ARCHITECTURE.md)
