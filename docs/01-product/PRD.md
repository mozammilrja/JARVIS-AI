# Product Requirements Document (PRD) — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)  
**Target Platform:** Ubuntu 24.04 LTS (GNOME, Wayland/X11) | **Future Platforms:** Windows, macOS, Other Linux  

---

## 1. Objective & Executive Summary

**JARVIS AI** is a local-first, privacy-centric personal AI desktop assistant engineered for Ubuntu 24.04 LTS. Unlike cloud-hosted SaaS chatbots, JARVIS AI runs as a lightweight native desktop application (`Tauri 2 + React/TypeScript` shell paired with a local `Python/FastAPI` modular monolith and `SQLite WAL + sqlite-vec` storage) on the user's personal workstation.

It unifies:
1. **Hybrid AI Conversation Engine** (`AI-001`–`AI-016`) with local Ollama inference and consent-gated cloud providers.
2. **Offline-First Voice Intelligence** (`VOICE-001`–`VOICE-015`) supporting English, Hindi, and Hinglish.
3. **Permission-Gated Desktop & Vision Control** (`DESKTOP-001`–`DESKTOP-014`, `VISION-001`–`VISION-011`) compliant with Wayland XDG Desktop Portals and X11.
4. **4-Tier Personal Memory & RAG** (`MEMORY-001`–`MEMORY-013`).
5. **Developer Intelligence & Tool Adapters** (`DEV-001`–`DEV-014`) for Git, Docker, VS Code, Cursor, Claude Code, Codex CLI, Antigravity, Postman, and Terminal.
6. **System Monitoring & Technology Intelligence** (`SYSTEM-001`–`SYSTEM-008`, `NEWS-001`–`NEWS-010`).
7. **Personal Productivity, Automation Workflows & Extensibility** (`PROD-001`–`PROD-007`, `AUTO-001`–`AUTO-011`, `PLUG-001`–`PLUG-006`).
8. **Zero-Trust Local Security & Emergency Stop** (`SEC-001`–`SEC-015`).

## 2. Scope

### In Scope (v1.0 Target)
- Single-user Ubuntu 24.04 LTS desktop (GNOME on Wayland and X11).
- Offline-first operation for chat (Ollama), voice (openWakeWord + Silero VAD + Faster Whisper + Piper/Kokoro), memory (`sqlite-vec`), system metrics (`psutil`), and local workflows (`APScheduler`).
- Optional internet features (cloud LLMs, RSS/API Tech Intelligence, optional calendar/email adapters) strictly gated by configuration and approval policies.

### Out of Scope (v1.0)
- Multi-tenant SaaS hosting, cloud sync servers, or remote team collaboration.
- Unattended root-level system administration or bypassing OS Wayland/Polkit security prompts.
- Stealth/background audio or screen recording without explicit user opt-in and visible indicators.

## 3. System Context & Architecture Overview

```mermaid
flowchart LR
    User(["Single Desktop User"]) -->|Voice / Text / Hotkey| Tauri["Tauri 2 Shell + React UI"]
    Tauri -->|Authenticated Local HTTP/WS| API["FastAPI Modular Monolith (127.0.0.1)"]
    Tauri -->|Native IPC| OS["Ubuntu 24.04 GNOME (Wayland Portal / D-Bus / Keyring)"]
    API --> Agents["Shared LangGraph/State Orchestrator (17 Agent Roles)"]
    Agents --> Tools["Typed Tool Registry + Approval Engine"]
    Agents --> LocalAI["Ollama + Faster Whisper + Piper/Kokoro"]
    Agents -->|Consent-Gated Optional| CloudAI["OpenAI / Anthropic / Gemini"]
    API --> DB[("SQLite WAL + sqlite-vec")]
    Tools --> OS
```

## 4. Dependencies

- **OS & Runtime:** Ubuntu 24.04 LTS, PipeWire, XDG Desktop Portal (`xdg-desktop-portal-gnome`), D-Bus, `libsecret` keyring, Python 3.12+, Rust toolchain, Node.js 20+ / npm workspaces.
- **Local AI Runtimes:** Ollama daemon (`127.0.0.1:11434`), FFmpeg, CPU/GPU inference libraries (`ONNX Runtime`, `CTranslate2`).
- **Internal Documents:** [PRODUCT-VISION.md](PRODUCT-VISION.md), [PRODUCT-SCOPE.md](PRODUCT-SCOPE.md), [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md), [NON-FUNCTIONAL-REQUIREMENTS.md](NON-FUNCTIONAL-REQUIREMENTS.md), [SYSTEM-ARCHITECTURE.md](../02-architecture/SYSTEM-ARCHITECTURE.md), [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md).

## 5. Functional & Non-Functional Requirements Summary

| Domain | Prefix | Count | Key Focus | Reference |
| :--- | :--- | :---: | :--- | :--- |
| AI Conversation Engine | `AI` | 16 | Streaming, multi-provider, fallback, structured tools | [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) |
| Voice Intelligence | `VOICE` | 15 | Wake word, VAD, STT/TTS, barge-in, EN/HI/Hinglish | [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) |
| Desktop & Computer Control | `DESKTOP` | 14 | Apps, windows, media, files, tray, Wayland/X11 | [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) |
| Vision Intelligence | `VISION` | 11 | OCR, screen QA, visual debugging, portal privacy | [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) |
| Personal Memory & RAG | `MEMORY` | 13 | 4 memory tiers, semantic search, retention, backup | [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) |
| Developer Intelligence | `DEV` | 14 | Git, Docker, tests, builds, 10 dev tool adapters | [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) |
| System Monitoring | `SYSTEM` | 8 | Telemetry, thermals, processes, AI diagnostics | [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) |
| Automation Engine | `AUTO` | 11 | NL + visual DAG builder, triggers, retries, recovery | [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) |
| Technology Intelligence | `NEWS` | 10 | RSS/API feeds, CVEs, GitHub Trending, briefings | [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) |
| Personal Productivity | `PROD` | 7 | Calendar, tasks, notes, PDFs, email triage, focus | [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) |
| Plugins & MCP | `PLUG` | 6 | Manifests, isolation, MCP client/server, SDK | [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) |
| Security & Privacy | `SEC` | 15 | Non-root, typed tools, approvals, keyring, E-stop | [NON-FUNCTIONAL-REQUIREMENTS.md](NON-FUNCTIONAL-REQUIREMENTS.md) |
| API & Event Contracts | `API` | 8 | OpenAPI 3.1, WS streaming, error catalog, auth | [NON-FUNCTIONAL-REQUIREMENTS.md](NON-FUNCTIONAL-REQUIREMENTS.md) |
| UI/UX & Accessibility | `UI` | 12 | Dark-first cyan/blue, 90 screens, orb, WCAG AA | [NON-FUNCTIONAL-REQUIREMENTS.md](NON-FUNCTIONAL-REQUIREMENTS.md) |
| Performance Targets | `PERF` | 10 | <3s boot, <300MB idle RAM, <2% CPU, model unload | [NON-FUNCTIONAL-REQUIREMENTS.md](NON-FUNCTIONAL-REQUIREMENTS.md) |
| Testing & Evaluation | `TEST` | 8 | Unit, integration, E2E, security, AI/voice evals | [NON-FUNCTIONAL-REQUIREMENTS.md](NON-FUNCTIONAL-REQUIREMENTS.md) |

## 6. Component Responsibilities & Data Flow

1. **Tauri 2 Desktop Shell:** Renders React UI, manages floating Voice Orb window (`SCR-087`), global hotkey (`Ctrl+Space`, `Ctrl+Shift+Escape`), system tray (`SCR-089`), and OS keyring bridge.
2. **FastAPI Core Service:** Hosts REST/WS endpoints bound to `127.0.0.1`, manages the single-process shared `AgentOrchestrator`, `ToolRegistry`, `ApprovalEngine`, `MemoryService`, `VoicePipeline`, and `APScheduler`.
3. **Persistence Layer:** Stores relational state, audit logs, workflow runs, and vector embeddings in local SQLite (`WAL` + `sqlite-vec`).

## 7. Error Handling, Security, Performance & Edge Cases

- **Error Handling:** Typed domain errors (`ERR_*`) propagate via [API-ERROR-CATALOG.md](../07-api/API-ERROR-CATALOG.md) with deterministic retry or user-facing remediation steps.
- **Security:** Every tool call passes Pydantic schema validation, path canonicalization, risk classification (`Low`/`Medium`/`High`/`Critical`), and `ApprovalEngine` gates (`ADR-006`).
- **Performance:** Lazy-loaded frontend routes, on-demand AI model loading with idle eviction, bounded AsyncIO queues, and SQLite WAL concurrency (`PERF-001`–`PERF-010`).
- **Edge Cases:** Offline startup without Ollama running (degraded mode banner + setup wizard), Wayland portal denial (graceful fallback message), microphone disconnect mid-utterance, and cloud API rate limits (fallback to local Ollama if permitted).

## 8. Acceptance Criteria & Testing Requirements

- All 178 requirements map to explicit acceptance criteria in [ACCEPTANCE-CRITERIA.md](ACCEPTANCE-CRITERIA.md) and test cases in [12-testing/TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md).
- Release readiness is gated by Phase 0–10 exit criteria ([IMPLEMENTATION-ROADMAP.md](../14-roadmap/IMPLEMENTATION-ROADMAP.md)).

## 9. Related Documents

- [PRODUCT-VISION.md](PRODUCT-VISION.md) | [PRODUCT-SCOPE.md](PRODUCT-SCOPE.md) | [USER-PERSONAS.md](USER-PERSONAS.md) | [SYSTEM-ARCHITECTURE.md](../02-architecture/SYSTEM-ARCHITECTURE.md) | [SECURITY-ARCHITECTURE.md](../09-security/SECURITY-ARCHITECTURE.md)
