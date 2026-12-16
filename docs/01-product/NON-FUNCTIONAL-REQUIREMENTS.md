# Non-Functional Requirements — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define all **53 Non-Functional Requirements** spanning Security (`SEC`), API (`API`), UI/UX (`UI`), Performance (`PERF`), and Testing (`TEST`).

## 2. Security & Privacy Requirements (`SEC-001` – `SEC-015`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `SEC-001` | Never execute the Tauri desktop app or FastAPI core service as `root`. | P0 | Phase 1 | — |
| `SEC-002` | Route every agent/desktop action through a typed `ToolRegistry` validating inputs against strict Pydantic/JSON schemas. | P0 | Phase 1 | `SEC-001` |
| `SEC-003` | Enforce allowlisted executable/application registries and parameterized subprocess invocations (`shell=False`) to block command injection. | P0 | Phase 1 | `SEC-002` |
| `SEC-004` | Enforce approved filesystem root boundaries with canonical path resolution (`realpath`) and symlink escape rejection. | P0 | Phase 1 | `SEC-002` |
| `SEC-005` | Require explicit user approval via `ApprovalEngine` for destructive ops, privileged ops, external communications, and sending sensitive local data to cloud AI. | P0 | Phase 1 | `SEC-002` |
| `SEC-006` | Store all API keys, OAuth tokens, and session secrets in the OS keyring (`libsecret`/`SecretStorage`) and redact secrets from all logs. | P0 | Phase 1 | — |
| `SEC-007` | Isolate untrusted external content (web pages, RSS, PDFs, emails, MCP outputs) from system prompts so prompt injection cannot escalate permissions. | P0 | Phase 2 | `SEC-002`, `SEC-005` |
| `SEC-008` | Bind local backend HTTP/WS services exclusively to `127.0.0.1` and require per-boot cryptographic session authentication tokens. | P0 | Phase 1 | `SEC-006` |
| `SEC-009` | Enforce per-tool and per-workflow execution timeouts, memory/CPU guardrails, and output size bounds. | P0 | Phase 1 | `SEC-002` |
| `SEC-010` | Support immediate cancellation of active streaming LLM generations, tool executions, and workflow runs. | P0 | Phase 2 | `SEC-009` |
| `SEC-011` | Provide a globally accessible Emergency Stop (`Ctrl+Shift+Escape` + persistent UI button) that halts all active agents, workflows, audio capture, and queued tools. | P0 | Phase 1 | `SEC-010` |
| `SEC-012` | Record tamper-evident structured audit logs for all tool invocations, approval decisions, auth failures, and config changes. | P0 | Phase 1 | `SEC-006` |
| `SEC-013` | Strictly respect Wayland XDG Desktop Portal, X11, and PipeWire consent models; forbid hidden mic or screen recording. | P0 | Phase 3 | `VOICE-015`, `VISION-010` |
| `SEC-014` | Provide explicit privacy controls (sensitive app exclusions, offline-only lock, instant memory/history purge, PII scrubbing). | P0 | Phase 5 | `MEMORY-012` |
| `SEC-015` | Classify all tools into `Low`, `Medium`, `High`, or `Critical` risk tiers with default policies (`Allow`, `Allow within approved scope`, `Require approval`, `Deny`). | P0 | Phase 1 | `SEC-002`, `SEC-005` |

## 3. API & Event Contract Requirements (`API-001` – `API-008`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `API-001` | Expose a versioned REST API (`/api/v1/*`) documented as an authoritative OpenAPI 3.1 specification. | P0 | Phase 1 | `SEC-008` |
| `API-002` | Validate all REST/WS payloads using Pydantic v2 schemas and generate aligned TypeScript types. | P0 | Phase 1 | `API-001` |
| `API-003` | Provide authenticated WebSocket channels (`/ws/v1/events`) for chat tokens, voice states, telemetry, workflow updates, and approval prompts. | P0 | Phase 1 | `SEC-008` |
| `API-004` | Return standardized structured error envelopes (`code`, `message`, `details`, `correlation_id`, `recoverable`) per Error Catalog. | P0 | Phase 1 | `API-001` |
| `API-005` | Enforce local API rate limits and bounded WebSocket backpressure queues to protect UI responsiveness. | P1 | Phase 1 | `API-003` |
| `API-006` | Provide `/api/v1/health` and `/api/v1/ready` endpoints reporting subsystem statuses (DB, Ollama, voice, portals). | P0 | Phase 1 | `API-001` |
| `API-007` | Support idempotency keys on mutating workflow and approval endpoints to avoid duplicate actions on retry. | P1 | Phase 8 | `API-001`, `AUTO-010` |
| `API-008` | Enforce strict local CORS policy allowing only the Tauri desktop origin (`tauri://localhost` / `http://localhost:*` in dev). | P0 | Phase 1 | `SEC-008` |

## 4. UI/UX & Accessibility Requirements (`UI-001` – `UI-012`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `UI-001` | Implement a dark-first futuristic design system with cyan/blue accents, optional light theme, Tailwind CSS, shadcn/ui, and ReUI. | P0 | Phase 1 | — |
| `UI-002` | Render an always-available floating JARVIS Voice Orb overlay (`SCR-087`) with real-time audio waveform and state ring. | P0 | Phase 3 | `VOICE-015` |
| `UI-003` | Integrate a native system tray menu (`SCR-089`) with quick status, window toggle, mic mute, and Emergency Stop. | P0 | Phase 4 | `DESKTOP-014` |
| `UI-004` | Provide a global keyboard-first Command Palette (`Ctrl+K` / `Ctrl+Space`) for navigation, commands, and quick queries (`SCR-088`). | P0 | Phase 1 | `DESKTOP-013` |
| `UI-005` | Support keyboard-first navigation across all primary screens with visible focus rings and documented shortcuts. | P0 | Phase 1 | `UI-001` |
| `UI-006` | Use resizable split panels and responsive desktop layouts (`1024x700` minimum up to 4K multi-monitor). | P1 | Phase 1 | `UI-001` |
| `UI-007` | Guide first-time users through an Onboarding Wizard (`SCR-001`–`SCR-006`) verifying hardware, portals, AI models, and mic setup. | P0 | Phase 1 | `UI-001` |
| `UI-008` | Implement explicit Loading, Empty, Error, and Permission-Denied UI states on every screen in the 90-screen inventory. | P0 | Phase 1 | `UI-001` |
| `UI-009` | Meet WCAG 2.1 Level AA contrast (`>= 4.5:1` body text), ARIA labeling, and `prefers-reduced-motion` support. | P0 | Phase 1 | `UI-001` |
| `UI-010` | Support instant switching between Dark and Light themes without flicker and persist preference locally. | P1 | Phase 1 | `UI-001` |
| `UI-011` | Display a non-dismissible Emergency Stop HUD control and pending-approval badge across all primary views. | P0 | Phase 1 | `SEC-011` |
| `UI-012` | Keep animation budget lightweight using `Motion` with GPU-composited transforms and no heavy CSS blur/particle overhead. | P1 | Phase 1 | `UI-001`, `PERF-003` |

## 5. Performance Requirements (`PERF-001` – `PERF-010`)

*Note: Metrics below are engineering design targets requiring hardware-dependent benchmark validation in Phases 0 and 10 ([PERFORMANCE-TEST-PLAN.md](../12-testing/PERFORMANCE-TEST-PLAN.md)).*

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `PERF-001` | Target desktop cold startup time under `3.0 seconds` to interactive Command Center UI. | P0 | Phase 10 | `PERF-007` |
| `PERF-002` | Target idle memory footprint under `300 MB` RSS across Tauri + FastAPI core (excluding loaded AI models). | P0 | Phase 10 | `PERF-008` |
| `PERF-003` | Target idle CPU utilization under `2%` on baseline 4-core/8-thread Ubuntu 24.04 laptop. | P0 | Phase 10 | `PERF-009` |
| `PERF-004` | Target UI interaction latency under `100 ms` (input feedback, route switches, palette filtering). | P0 | Phase 1 | `UI-006` |
| `PERF-005` | Target simple local REST API round-trip latency under `100 ms` (p95, excluding LLM inference). | P0 | Phase 1 | `API-001` |
| `PERF-006` | Target local wake-word detection latency under `500 ms` from end of trigger phrase to capture trigger. | P0 | Phase 3 | `VOICE-001` |
| `PERF-007` | Lazy-load non-active frontend routes/modules and stream AI responses for immediate first-token feedback. | P0 | Phase 2 | `AI-002` |
| `PERF-008` | Load LLM, vision, STT, and TTS models on demand and automatically unload them after configurable idle TTL. | P0 | Phase 2 | `PERF-002` |
| `PERF-009` | Bound all AsyncIO worker queues, background thread pools, and concurrent workflow/indexing limits. | P0 | Phase 1 | `PERF-003` |
| `PERF-010` | Configure SQLite WAL mode, targeted B-tree/FTS5/vec0 indexes, and incremental file-hash document indexing. | P0 | Phase 5 | `MEMORY-008` |

## 6. Testing & Quality Requirements (`TEST-001` – `TEST-008`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `TEST-001` | Maintain automated unit test suites (`Pytest`, `Vitest`, `Cargo test`) covering core services, tools, and UI logic (`>= 80%` core coverage target). | P0 | Phase 1 | — |
| `TEST-002` | Maintain integration tests (`HTTPX`, temporary SQLite DBs) verifying REST, WebSocket, migrations, and provider adapters. | P0 | Phase 1 | `API-001` |
| `TEST-003` | Maintain E2E desktop tests (`Playwright`) covering onboarding, chat, approvals, workflows, and accessibility checks. | P1 | Phase 10 | `UI-001` |
| `TEST-004` | Maintain adversarial security tests covering command injection, path traversal, symlink escape, prompt injection, and approval bypass. | P0 | Phase 1 | `SEC-003`, `SEC-004`, `SEC-007` |
| `TEST-005` | Maintain deterministic AI evaluation harnesses for tool-calling accuracy, structured output validity, and RAG recall/faithfulness. | P1 | Phase 5 | `AI-012`, `MEMORY-009` |
| `TEST-006` | Maintain voice pipeline benchmarks measuring wake-word FAR/FRR, Silero VAD segmentation, and Faster Whisper WER on EN/HI/Hinglish fixtures. | P1 | Phase 3 | `VOICE-001`, `VOICE-014` |
| `TEST-007` | Maintain reproducible performance benchmark scripts tracking startup, idle RAM/CPU, API p95, and model load/unload times. | P1 | Phase 10 | `PERF-001`–`PERF-008` |
| `TEST-008` | Enforce lint (`Ruff`, `ESLint`), format (`Prettier`), strict `tsc`, `validate-docs.py`, and test suites in GitHub Actions CI. | P0 | Phase 1 | `TEST-001` |

## 7. Related Documents

- [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) | [SECURITY-ARCHITECTURE.md](../09-security/SECURITY-ARCHITECTURE.md) | [TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
