# Task Backlog — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Single consolidated list of every implementation task defined in the phase plans (`PHASE-00`–`PHASE-10`), with requirement traceability, priority and effort estimate. The phase documents are authoritative for task scope; this backlog is authoritative for ordering and aggregation. Live status is tracked only in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md).

## 2. Conventions

| Field | Convention |
| :--- | :--- |
| **Task ID** | `PNN-TNNN` — `NN` = phase number, `TNNN` = sequence within phase (never reused or renumbered; retired tasks are marked, not deleted) |
| **Priority** | Highest priority (`P0` > `P1` > `P2`) among linked requirements; enabling tasks without requirements carry an explicit priority |
| **Estimate** | Ideal engineer-days (`d`), excluding review/waiting time; re-estimate after `GATE-P00` |
| **Requirement IDs** | IDs from [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) / [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md); `— (enabling)` = infrastructure/release task |
| **Module** | Backend domain or workspace area (`ai`, `voice`, `desktop`, `security`, `frontend`, `tauri`, `infra`, …) |

## 3. Backlog Summary

| Phase | Tasks | P0 | P1 | P2 | Effort |
| :--- | :---: | :---: | :---: | :---: | :---: |
| [Phase 0 — Technical Proof of Concept (POC)](PHASE-00-POC.md) | 12 | 11 | 1 | 0 | 21 d |
| [Phase 1 — Foundation, Security Core & Desktop Shell](PHASE-01-FOUNDATION.md) | 22 | 22 | 0 | 0 | 53 d |
| [Phase 2 — AI Conversation Engine](PHASE-02-AI-CORE.md) | 15 | 13 | 2 | 0 | 38 d |
| [Phase 3 — Voice Intelligence](PHASE-03-VOICE.md) | 13 | 10 | 3 | 0 | 30 d |
| [Phase 4 — Desktop Control & System Monitoring](PHASE-04-DESKTOP-SYSTEM.md) | 19 | 12 | 6 | 1 | 43 d |
| [Phase 5 — Personal Memory & RAG](PHASE-05-MEMORY-RAG.md) | 15 | 11 | 3 | 1 | 34.5 d |
| [Phase 6 — Vision Intelligence](PHASE-06-VISION.md) | 11 | 5 | 5 | 1 | 25.5 d |
| [Phase 7 — Developer Intelligence & MCP Client](PHASE-07-DEVELOPER-MCP.md) | 17 | 11 | 5 | 1 | 40 d |
| [Phase 8 — Automation Engine & Plugin Platform](PHASE-08-AUTOMATION-PLUGINS.md) | 15 | 9 | 6 | 0 | 36 d |
| [Phase 9 — Technology Intelligence & Personal Productivity](PHASE-09-INTELLIGENCE-PRODUCTIVITY.md) | 16 | 8 | 6 | 2 | 36 d |
| [Phase 10 — Hardening, Performance & v1.0 Release](PHASE-10-HARDENING-RELEASE.md) | 12 | 8 | 3 | 1 | 31 d |
| **Total** | **167** | **120** | **40** | **7** | **388 d** |

## 4. Full Task List

### 4.1 Phase 0 — Technical Proof of Concept (POC) ([PHASE-00-POC.md](PHASE-00-POC.md))

| Task ID | Phase | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: |
| `P00-T001` | 0 | Provision reference hardware matrix (Tier 1 CPU-only, Tier 2 GPU) with GNOME 46 Wayland + X11 sessions; record CPU/RAM/GPU/driver/portal versions | `poc` | — (enabling) | P0 | 1 d |
| `P00-T002` | 0 | `POC-01a` Tauri 2 transparent, frameless, always-on-top orb window on Wayland & X11; test NVIDIA `WEBKIT_DISABLE_DMABUF_RENDERER=1` fallback | `poc` | `UI-002` | P0 | 2 d |
| `P00-T003` | 0 | `POC-01b` Tauri spawns a minimal FastAPI sidecar on a random `127.0.0.1` port with per-boot token and `/api/v1/ready` handshake; measure cold start and idle RSS | `poc` | `SEC-008`, `PERF-001`, `PERF-002` | P0 | 2 d |
| `P00-T004` | 0 | `POC-02` Load `sqlite-vec` in system and `uv` Python 3.12; run WAL + FTS5 + `vec0` hybrid query on 10k/100k vectors; benchmark NumPy cosine fallback | `poc` | `MEMORY-009`, `PERF-010` | P0 | 1.5 d |
| `P00-T005` | 0 | `POC-03a` Probe `xdg-desktop-portal-gnome`: `Screenshot`, `ScreenCast` + `RestoreToken`, `RemoteDesktop`, `GlobalShortcuts`; compare X11 equivalents | `poc` | `DESKTOP-006`, `DESKTOP-013`, `VISION-009` | P0 | 3 d |
| `P00-T006` | 0 | `POC-03b` Assess active-window metadata and AT-SPI2 tree access on Wayland vs X11 (feeds `AppExclusionGuard` fail-safe design) | `poc` | `VISION-004`, `VISION-010` | P0 | 1.5 d |
| `P00-T007` | 0 | `POC-04a` `openWakeWord` + `Silero VAD` on PipeWire capture; measure wake latency, idle CPU, false accepts over a 1-hour ambient sample | `poc` | `VOICE-001`, `VOICE-009`, `PERF-006` | P0 | 2 d |
| `P00-T008` | 0 | `POC-04b` `Faster Whisper` (`tiny`/`base`/`small`, `int8`) latency + EN/HI/Hinglish sample WER; `Piper` (`en_US`, `hi_IN`) and `Kokoro` synthesis latency; barge-in stop time | `poc` | `VOICE-005`, `VOICE-006`, `VOICE-008`, `VOICE-014` | P0 | 3 d |
| `P00-T009` | 0 | `POC-05` Ollama `qwen2.5:3b`/`7b`, `llama3.1:8b`: time-to-first-token, tokens/s, tool-call JSON validity rate, model load/unload (`keep_alive=0`) timings | `poc` | `AI-006`, `AI-011`, `AI-015`, `PERF-008` | P0 | 2 d |
| `P00-T010` | 0 | `POC-06` `libsecret` keyring read/write from Rust (Tauri command) and Python (`SecretStorage`); locked/absent keyring behaviour | `poc` | `SEC-006` | P0 | 1 d |
| `P00-T011` | 0 | `POC-07` Snapshot developer CLI capability probes (`claude`, `codex`, `agy`/`antigravity`, `cursor`, `code` `--help`/`--version`) | `poc` | `DEV-012`, `DEV-013` | P1 | 1 d |
| `P00-T012` | 0 | Compile POC findings: per-gate Go / Go-with-fallback / No-Go, measured values, chosen fallbacks; raise risk updates for [RISK-REGISTER.md](../16-validation/RISK-REGISTER.md) | `poc` | — (enabling) | P0 | 1 d |

### 4.2 Phase 1 — Foundation, Security Core & Desktop Shell ([PHASE-01-FOUNDATION.md](PHASE-01-FOUNDATION.md))

| Task ID | Phase | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: |
| `P01-T001` | 1 | Scaffold Turborepo + npm workspaces (`apps/desktop`, `apps/backend`, `packages/shared-types`, `packages/ui`, `packages/config`) with strict `tsconfig.base.json` | `infra` | `TEST-008` | P0 | 2 d |
| `P01-T002` | 1 | Backend skeleton: FastAPI app factory, `ServiceContainer`, internal `EventBus`, structured JSON logging with secret redaction, Ruff/Pytest config | `backend-core` | `SEC-006`, `TEST-001` | P0 | 2 d |
| `P01-T003` | 1 | Startup security guard: refuse `root`, bind `127.0.0.1` only, per-boot 256-bit session token, bearer auth on REST/WS, strict CORS | `security` | `SEC-001`, `SEC-008`, `API-008` | P0 | 2 d |
| `P01-T004` | 1 | SQLite WAL bootstrap, migration runner with pre-migration snapshot, core settings/security tables | `database` | `TEST-002` | P0 | 2 d |
| `P01-T005` | 1 | REST `/api/v1/*` skeleton from `OPENAPI.yaml` with Pydantic v2 models and standard error envelope; `/health` and `/ready` subsystem probes | `api` | `API-001`, `API-002`, `API-004`, `API-006` | P0 | 3 d |
| `P01-T006` | 1 | Authenticated WebSocket `/ws/v1/events` with bounded backpressure queues and local rate limiting | `api` | `API-003`, `API-005`, `PERF-009` | P0 | 2 d |
| `P01-T007` | 1 | Codegen pipeline: OpenAPI + WS schemas → `packages/shared-types` (Turborepo `codegen` task) | `api` | `API-002` | P0 | 1 d |
| `P01-T008` | 1 | `ToolRegistry` with JSON-schema/Pydantic validation, `Low`/`Medium`/`High`/`Critical` risk tiers and default policies | `security` | `SEC-002`, `SEC-015` | P0 | 3 d |
| `P01-T009` | 1 | `SafeExecutor` (`shell=False`, executable allowlist) and `PathGuard` (`realpath`, traversal and symlink-escape rejection), per-tool timeouts/output bounds | `security` | `SEC-003`, `SEC-004`, `SEC-009` | P0 | 3 d |
| `P01-T010` | 1 | `ApprovalEngine`: request lifecycle, WS approval prompts, timeout/deny defaults, decision persistence | `security` | `SEC-005` | P0 | 3 d |
| `P01-T011` | 1 | Tamper-evident (hash-chained) audit log for tool calls, approvals, auth failures, config changes | `security` | `SEC-012` | P0 | 2 d |
| `P01-T012` | 1 | Keyring bridge: Tauri `#[tauri::command]` + backend access path; no secrets in SQLite/logs | `tauri` | `SEC-006` | P0 | 2 d |
| `P01-T013` | 1 | Emergency Stop core: cancellation-token registry, `/api/v1/emergency-stop`, in-app `Ctrl+Shift+Escape`, Lockdown screen `SCR-081` | `security` | `SEC-011`, `UI-011` | P0 | 3 d |
| `P01-T014` | 1 | Tauri shell: sidecar spawn/supervision, parent-PID heartbeat, `/ready` wait, main window, typed Rust error enums | `tauri` | `SEC-008` | P0 | 3 d |
| `P01-T015` | 1 | Design system: Tailwind + shadcn/ui + ReUI tokens (verify Tailwind version), dark-first with light theme switch, Motion animation budget | `frontend` | `UI-001`, `UI-010`, `UI-012` | P0 | 3 d |
| `P01-T016` | 1 | App shell: lazy routes, resizable split panels, keyboard-first navigation, in-app Command Palette `SCR-088` | `frontend` | `UI-004`, `UI-005`, `UI-006`, `PERF-004` | P0 | 3 d |
| `P01-T017` | 1 | Shared Loading/Empty/Error/Permission-Denied state components and WCAG 2.1 AA baseline (axe checks) | `frontend` | `UI-008`, `UI-009` | P0 | 2 d |
| `P01-T018` | 1 | Onboarding Wizard `SCR-001`–`SCR-006` (hardware, portal, model, mic, workspace-root steps with probes stubbed for later phases) | `frontend` | `UI-007` | P0 | 3 d |
| `P01-T019` | 1 | Security UI: Pending Approvals `SCR-078`, Approval Overlay `SCR-090`, Audit Log `SCR-079`, E-Stop HUD + approval badge on all primary views | `frontend` | `UI-011`, `SEC-005`, `SEC-012` | P0 | 3 d |
| `P01-T020` | 1 | GitHub Actions (`ubuntu-24.04`): ESLint, Prettier, `tsc --noEmit`, Ruff, Clippy, Pytest, Vitest, `cargo test`; create `scripts/validate-docs.py` | `infra` | `TEST-008` | P0 | 2 d |
| `P01-T021` | 1 | Adversarial security suite baseline: command injection, path traversal, symlink escape, approval bypass, root refusal, unauthenticated `401` | `testing` | `TEST-004` | P0 | 2 d |
| `P01-T022` | 1 | Unit/integration harness with temp SQLite + HTTPX, `>= 80%` core coverage gate, API p95 latency micro-benchmark | `testing` | `TEST-001`, `TEST-002`, `PERF-005` | P0 | 2 d |

### 4.3 Phase 2 — AI Conversation Engine ([PHASE-02-AI-CORE.md](PHASE-02-AI-CORE.md))

| Task ID | Phase | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: |
| `P02-T001` | 2 | `LLMProvider` adapter interface + Ollama adapter (chat, stream, embeddings, health) | `ai` | `AI-006`, `AI-015` | P0 | 3 d |
| `P02-T002` | 2 | Cloud adapters (OpenAI, Anthropic, Gemini) with keyring-held keys and `POL-11` redacted-payload approval | `ai` | `AI-006`, `SEC-005`, `SEC-006` | P0 | 3 d |
| `P02-T003` | 2 | Model Registry, per-conversation/per-agent selection and configurable fallback chains | `ai` | `AI-007`, `AI-008` | P0 | 2 d |
| `P02-T004` | 2 | `AgentOrchestrator` multi-turn conversation loop (state graph, checkpointing hooks) | `ai` | `AI-001` | P0 | 3 d |
| `P02-T005` | 2 | Token streaming over WS with user/E-Stop cancellation propagated to provider requests | `ai` | `AI-002`, `SEC-010`, `PERF-007` | P0 | 2 d |
| `P02-T006` | 2 | Conversation persistence and CRUD (create, rename, archive, switch) in SQLite | `ai` | `AI-003`, `AI-004` | P0 | 2 d |
| `P02-T007` | 2 | Context manager: rolling window, summary compaction, pinned system context, per-model token budgets/warnings | `ai` | `AI-009`, `AI-010` | P0 | 3 d |
| `P02-T008` | 2 | Structured response validation against JSON Schema with repair/retry policy | `ai` | `AI-011` | P0 | 2 d |
| `P02-T009` | 2 | Tool-calling loop strictly via `ToolRegistry` + `ApprovalEngine` (malformed calls → recoverable error) | `ai` | `AI-012` | P0 | 3 d |
| `P02-T010` | 2 | Prompt-injection defense: untrusted-content envelopes, tool-output quarantine, privilege non-escalation tests | `security` | `SEC-007` | P0 | 3 d |
| `P02-T011` | 2 | Prompt management, multilingual (EN/HI/Hinglish) system prompts and personality presets | `ai` | `AI-013`, `AI-014` | P1 | 2 d |
| `P02-T012` | 2 | Usage accounting (`ai_usage_logs`): tokens, latency, local/cloud split, cloud spend estimate | `ai` | `AI-016` | P1 | 2 d |
| `P02-T013` | 2 | `ModelLifecycleManager`: on-demand load, idle TTL unload (`keep_alive`), memory safety floor | `ai` | `PERF-008` | P0 | 2 d |
| `P02-T014` | 2 | Chat UI `SCR-011`–`SCR-018` (workspace, model drawer, personality studio, tool inspector, structured viewer, usage, offline view) | `frontend` | `AI-001`, `AI-004`, `AI-007`, `AI-014`, `AI-016` | P0 | 4 d |
| `P02-T015` | 2 | Deterministic LLM replay fixtures for tool-call accuracy and structured-output validity in CI | `testing` | `AI-011`, `AI-012` | P0 | 2 d |

### 4.4 Phase 3 — Voice Intelligence ([PHASE-03-VOICE.md](PHASE-03-VOICE.md))

| Task ID | Phase | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: |
| `P03-T001` | 3 | PipeWire audio I/O service: device enumeration, selection, hot-switch, disconnect handling | `voice` | `VOICE-011` | P0 | 2 d |
| `P03-T002` | 3 | FFmpeg resampling/normalisation and PipeWire-compatible noise suppression stage | `voice` | `VOICE-010` | P1 | 2 d |
| `P03-T003` | 3 | Wake word: default `"Hey JARVIS"` `openWakeWord` model, custom models, sensitivity thresholds | `voice` | `VOICE-001`, `VOICE-002`, `PERF-006` | P0 | 3 d |
| `P03-T004` | 3 | Continuous-listening opt-in toggle and persistent mic-state indicators (orb, tray, window) | `voice` | `VOICE-003`, `VOICE-015`, `SEC-013` | P0 | 2 d |
| `P03-T005` | 3 | Push-to-Talk activation (UI button + in-app shortcut; system-wide binding hook for Phase 4) | `voice` | `VOICE-004` | P0 | 1 d |
| `P03-T006` | 3 | `Silero VAD` speech-boundary segmentation | `voice` | `VOICE-009` | P0 | 2 d |
| `P03-T007` | 3 | `Faster Whisper` chunked/streaming transcription with partial transcripts over WS | `voice` | `VOICE-005` | P0 | 3 d |
| `P03-T008` | 3 | TTS engine: `Piper`/`Kokoro` synthesis, voice profiles, `0.75x`–`2.0x` speed without pitch shift | `voice` | `VOICE-006`, `VOICE-012`, `VOICE-013` | P0 | 3 d |
| `P03-T009` | 3 | Barge-in: VAD-triggered TTS halt and LLM stream cancellation | `voice` | `VOICE-008` | P0 | 2 d |
| `P03-T010` | 3 | Hands-free follow-up window after response completion | `voice` | `VOICE-007` | P1 | 1 d |
| `P03-T011` | 3 | Language detection and EN/HI/Hinglish STT/TTS routing | `voice` | `VOICE-014` | P0 | 2 d |
| `P03-T012` | 3 | Voice Orb `SCR-087` (waveform, state ring) and voice screens `SCR-019`–`SCR-024` | `frontend` | `UI-002` | P0 | 4 d |
| `P03-T013` | 3 | Voice test suite: WAV fixtures, wake-word FAR/FRR, VAD segmentation, WER on EN/HI/Hinglish | `testing` | `TEST-006` | P1 | 3 d |

### 4.5 Phase 4 — Desktop Control & System Monitoring ([PHASE-04-DESKTOP-SYSTEM.md](PHASE-04-DESKTOP-SYSTEM.md))

| Task ID | Phase | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: |
| `P04-T001` | 4 | `DisplayServerDetector` + `PlatformDesktopAdapter` capability matrix (Wayland portal / X11) | `desktop` | `DESKTOP-002`, `DESKTOP-012` | P1 | 3 d |
| `P04-T002` | 4 | `.desktop` discovery, approved-application registry sync, launch/close via allowlist (`POL-05`) | `desktop` | `DESKTOP-009`, `DESKTOP-001` | P0 | 3 d |
| `P04-T003` | 4 | Window/workspace management and multi-monitor/DPI geometry within compositor limits | `desktop` | `DESKTOP-002`, `DESKTOP-012` | P1 | 3 d |
| `P04-T004` | 4 | Volume/mute (PipeWire) and brightness (sysfs/D-Bus) tools | `desktop` | `DESKTOP-004` | P0 | 2 d |
| `P04-T005` | 4 | Clipboard read/write with sensitive-content redaction and visibility | `desktop` | `DESKTOP-005` | P1 | 1.5 d |
| `P04-T006` | 4 | Screenshot capture via `org.freedesktop.portal.Screenshot` / X11 adapter with denial handling | `desktop` | `DESKTOP-006` | P0 | 2 d |
| `P04-T007` | 4 | D-Bus `org.freedesktop.Notifications` notifications | `desktop` | `DESKTOP-007` | P0 | 1 d |
| `P04-T008` | 4 | File search/organise (move, rename, tag, archive) inside approved roots; deletes via `POL-07` | `desktop` | `DESKTOP-008` | P0 | 3 d |
| `P04-T009` | 4 | Safe GNOME settings (theme, Do Not Disturb, Wi-Fi status read) | `desktop` | `DESKTOP-010` | P2 | 1.5 d |
| `P04-T010` | 4 | Lock/suspend/reboot/shutdown behind `Critical` approval (`POL-08`) | `desktop` | `DESKTOP-011` | P0 | 1 d |
| `P04-T011` | 4 | System-wide shortcuts (Push-to-Talk, Command Palette, Emergency Stop) via `GlobalShortcuts` portal / X11 grabs with fallbacks | `tauri` | `DESKTOP-013`, `UI-004`, `SEC-011` | P0 | 2 d |
| `P04-T012` | 4 | System tray `SCR-089`: status, window toggle, mic mute, Emergency Stop | `tauri` | `DESKTOP-014`, `UI-003` | P0 | 2 d |
| `P04-T013` | 4 | Telemetry collectors: CPU/RAM/swap/disk/net (`psutil`), GPU/VRAM/thermals, battery/uptime | `system` | `SYSTEM-001`, `SYSTEM-002`, `SYSTEM-003` | P0 | 3 d |
| `P04-T014` | 4 | Top processes, systemd service states, Docker container metrics | `system` | `SYSTEM-004` | P0 | 2 d |
| `P04-T015` | 4 | Downsampled metric history with retention + threshold alerts via EventBus/notifications | `system` | `SYSTEM-005`, `SYSTEM-006` | P1 | 2 d |
| `P04-T016` | 4 | AI diagnostic recommendations and approval-gated remediation actions | `system` | `SYSTEM-007`, `SYSTEM-008` | P1 | 2 d |
| `P04-T017` | 4 | Open URLs in default browser and permissioned Playwright navigation/automation (isolated profile, untrusted page content) | `desktop` | `DESKTOP-003` | P1 | 3 d |
| `P04-T018` | 4 | System UI `SCR-053`–`SCR-058`, sandbox/allowlist `SCR-080`, dashboard `SCR-007`, `SCR-009`, `SCR-010` | `frontend` | `SYSTEM-001`, `DESKTOP-009` | P0 | 4 d |
| `P04-T019` | 4 | Wayland + X11 manual verification checklist and adapter integration tests (mocked portals in CI) | `testing` | `TEST-002` | P0 | 2 d |

### 4.6 Phase 5 — Personal Memory & RAG ([PHASE-05-MEMORY-RAG.md](PHASE-05-MEMORY-RAG.md))

| Task ID | Phase | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: |
| `P05-T001` | 5 | Memory/document schema migrations: memory tables, `memory_embeddings` `vec0`, FTS5 virtual tables, indexes | `database` | `PERF-010` | P0 | 2 d |
| `P05-T002` | 5 | Working memory (session task state, scratch variables, recent tool outputs) | `memory` | `MEMORY-001` | P0 | 1.5 d |
| `P05-T003` | 5 | Episodic memory summaries with timestamps and outcomes | `memory` | `MEMORY-002` | P1 | 2 d |
| `P05-T004` | 5 | Semantic memory facts + structured preferences (style, format, units, locale) | `memory` | `MEMORY-003`, `MEMORY-006` | P0 | 2 d |
| `P05-T005` | 5 | Procedural memory (patterns, tool chains, recipes) | `memory` | `MEMORY-004` | P2 | 2 d |
| `P05-T006` | 5 | Incremental document indexer (Markdown, code, PDF, TXT) with file-hash change detection and bounded workers | `memory` | `MEMORY-008`, `PERF-010` | P0 | 3 d |
| `P05-T007` | 5 | Hybrid retrieval (`sqlite-vec` + FTS5) with re-ranking and source citations | `memory` | `MEMORY-009` | P0 | 3 d |
| `P05-T008` | 5 | Cross-session conversation index and full-text + semantic conversation search | `memory` | `MEMORY-005`, `AI-005` | P0 | 2 d |
| `P05-T009` | 5 | Project-scoped knowledge profiles linked to workspaces | `memory` | `MEMORY-007` | P0 | 2 d |
| `P05-T010` | 5 | Post-turn memory extraction proposals with confidence and user visibility | `memory` | `MEMORY-010` | P1 | 2 d |
| `P05-T011` | 5 | Inspect/edit/pin/delete with atomic row + vector removal | `memory` | `MEMORY-011` | P0 | 2 d |
| `P05-T012` | 5 | Retention TTLs, sensitive-pattern exclusions, offline-only lock, instant purge, PII scrubbing | `security` | `MEMORY-012`, `SEC-014` | P0 | 3 d |
| `P05-T013` | 5 | JSON/Markdown export and checksummed/encrypted backup + restore | `memory` | `MEMORY-013` | P0 | 2 d |
| `P05-T014` | 5 | Memory UI `SCR-059`–`SCR-064` and conversation search `SCR-012` | `frontend` | `MEMORY-011`, `AI-005` | P0 | 3 d |
| `P05-T015` | 5 | AI/RAG evaluation harness: recall@k, faithfulness, citation accuracy, tool-call accuracy (deterministic replay) | `testing` | `TEST-005` | P1 | 3 d |

### 4.7 Phase 6 — Vision Intelligence ([PHASE-06-VISION.md](PHASE-06-VISION.md))

| Task ID | Phase | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: |
| `P06-T001` | 6 | Vision engine: Ollama VLM adapter, optional cloud vision with `POL-11` approval, on-demand load | `vision` | `VISION-001` | P0 | 2 d |
| `P06-T002` | 6 | Local OCR (`RapidOCR` primary, `Tesseract` fallback) with line/layout preservation | `vision` | `VISION-002` | P0 | 2 d |
| `P06-T003` | 6 | Active application metadata via D-Bus/AT-SPI/X11 where permitted | `vision` | `VISION-004` | P1 | 2 d |
| `P06-T004` | 6 | `AppExclusionGuard`: sensitive app/domain exclusion list, fail-safe on unknown window identity | `security` | `VISION-010` | P0 | 2 d |
| `P06-T005` | 6 | Screen summary and workflow-context inference on request | `vision` | `VISION-003` | P1 | 1.5 d |
| `P06-T006` | 6 | AT-SPI accessibility tree + bounding-box UI element identification | `vision` | `VISION-005` | P1 | 3 d |
| `P06-T007` | 6 | Error dialog/terminal recognition and structured handoff to `DeveloperAgent` | `vision` | `VISION-006` | P0 | 2 d |
| `P06-T008` | 6 | Design comparison split view, non-destructive annotations and local image analysis | `vision` | `VISION-007`, `VISION-008` | P2 | 3 d |
| `P06-T009` | 6 | GUI automation via RemoteDesktop portal / X11 with per-step approval (`POL-10`) and E-Stop | `vision` | `VISION-009` | P1 | 3 d |
| `P06-T010` | 6 | Opt-in capture history with auto-purge, thumbnails, instant wipe | `vision` | `VISION-011` | P1 | 2 d |
| `P06-T011` | 6 | Vision UI `SCR-025`–`SCR-030` | `frontend` | `VISION-001`, `VISION-010` | P0 | 3 d |

### 4.8 Phase 7 — Developer Intelligence & MCP Client ([PHASE-07-DEVELOPER-MCP.md](PHASE-07-DEVELOPER-MCP.md))

| Task ID | Phase | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: |
| `P07-T001` | 7 | `DevToolAdapter` interface + `detect_capabilities()` (uses an internal adapter manifest until `PLUG-001` lands in Phase 8) | `developer` | `DEV-012` | P0 | 2 d |
| `P07-T002` | 7 | Repository indexer: tree, language breakdown, dependency graph, symbol map | `developer` | `DEV-001` | P0 | 3 d |
| `P07-T003` | 7 | Git integration: status/diff/log, branch create/switch, commit drafting with approval | `developer` | `DEV-004` | P0 | 2 d |
| `P07-T004` | 7 | Code generation/explanation/review with mandatory diff preview before writes (`POL-06`) | `developer` | `DEV-002` | P0 | 3 d |
| `P07-T005` | 7 | Root-cause debugging assistant correlating traces, logs, commits, sources | `developer` | `DEV-003` | P0 | 2 d |
| `P07-T006` | 7 | Test generation and approved test-runner execution (`pytest`, `vitest`, `cargo test`) with parsed results | `developer` | `DEV-005` | P0 | 2 d |
| `P07-T007` | 7 | Build pipeline execution with streamed output and error extraction | `developer` | `DEV-006` | P1 | 2 d |
| `P07-T008` | 7 | Manifest inspection for outdated/vulnerable dependencies | `developer` | `DEV-007` | P1 | 1.5 d |
| `P07-T009` | 7 | Local HTTP API tester and read-only SQLite schema explorer | `developer` | `DEV-008` | P1 | 2 d |
| `P07-T010` | 7 | Docker containers/images/logs/Compose with risk-tiered approvals | `developer` | `DEV-009` | P0 | 2 d |
| `P07-T011` | 7 | Static security/quality analysis (secret scan, Ruff/ESLint) and hotspot guidance | `developer` | `DEV-010` | P1 | 2 d |
| `P07-T012` | 7 | Architecture summary and documentation generation | `developer` | `DEV-011` | P2 | 1.5 d |
| `P07-T013` | 7 | External AI tool adapters: Claude Code, Cursor, Codex CLI, Antigravity, VS Code (CLI/MCP/fallback modes) | `developer` | `DEV-013` | P1 | 3 d |
| `P07-T014` | 7 | Safe adapters: Git, GitHub (`gh`/API), Docker, Postman/`newman`, Terminal sessions | `developer` | `DEV-014` | P0 | 3 d |
| `P07-T015` | 7 | MCP client: `stdio` and local SSE/Streamable HTTP transports, lifecycle, timeouts | `plugins` | `PLUG-004` | P0 | 3 d |
| `P07-T016` | 7 | MCP tool discovery, schema validation, namespace prefixing, risk classification, untrusted-output handling | `plugins` | `PLUG-005` | P0 | 2 d |
| `P07-T017` | 7 | Developer UI `SCR-044`–`SCR-052` and MCP settings in `SCR-084` | `frontend` | `DEV-001`, `DEV-013`, `PLUG-004` | P0 | 4 d |

### 4.9 Phase 8 — Automation Engine & Plugin Platform ([PHASE-08-AUTOMATION-PLUGINS.md](PHASE-08-AUTOMATION-PLUGINS.md))

| Task ID | Phase | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: |
| `P08-T001` | 8 | Workflow definition storage with immutable versions and run-history tables | `automation` | `AUTO-009`, `AUTO-011` | P0 | 2 d |
| `P08-T002` | 8 | DAG executor: sequential, conditional branches, bounded parallel fan-out | `automation` | `AUTO-005` | P0 | 3 d |
| `P08-T003` | 8 | `APScheduler` persistent job store for cron/interval triggers | `automation` | `AUTO-003` | P0 | 2 d |
| `P08-T004` | 8 | Event triggers subscribed to EventBus topics (system alerts, file changes, intel events) | `automation` | `AUTO-004` | P1 | 2 d |
| `P08-T005` | 8 | `ApprovalStep` pause/resume/reject/timeout semantics | `automation` | `AUTO-006` | P0 | 2 d |
| `P08-T006` | 8 | Per-step retry policies (exponential backoff) and timeouts | `automation` | `AUTO-007` | P0 | 1.5 d |
| `P08-T007` | 8 | Cancellation, checkpoint resume, failure recovery, Emergency Stop preemption | `automation` | `AUTO-008` | P0 | 3 d |
| `P08-T008` | 8 | Run history persistence: step inputs/outputs, durations, error traces | `automation` | `AUTO-009` | P0 | 1.5 d |
| `P08-T009` | 8 | Global/per-workflow concurrency limits and idempotency keys on mutating endpoints | `automation` | `AUTO-010`, `API-007` | P0 | 2 d |
| `P08-T010` | 8 | Workflow templates, version diff and rollback | `automation` | `AUTO-011` | P1 | 2 d |
| `P08-T011` | 8 | `WorkflowAgent` natural-language → validated workflow definition | `automation` | `AUTO-001` | P1 | 3 d |
| `P08-T012` | 8 | Automation UI `SCR-037`–`SCR-043` incl. visual DAG builder | `frontend` | `AUTO-002` | P1 | 5 d |
| `P08-T013` | 8 | Plugin registry parsing signed/verified `jarvis-plugin.json` manifests; migrate dev-tool adapter manifest | `plugins` | `PLUG-001` | P1 | 2 d |
| `P08-T014` | 8 | Plugin lifecycle: discover, approved install (`POL-13`), enable/disable, update, uninstall | `plugins` | `PLUG-002` | P1 | 2 d |
| `P08-T015` | 8 | Plugin permission scopes and process/sandbox isolation | `plugins` | `PLUG-003` | P0 | 3 d |

### 4.10 Phase 9 — Technology Intelligence & Personal Productivity ([PHASE-09-INTELLIGENCE-PRODUCTIVITY.md](PHASE-09-INTELLIGENCE-PRODUCTIVITY.md))

| Task ID | Phase | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: |
| `P09-T001` | 9 | Source registry and feed fetcher (RSS/Atom/official APIs) with ETag/Last-Modified, `429`/`Retry-After` compliance | `intelligence` | `NEWS-001`, `NEWS-002` | P0 | 3 d |
| `P09-T002` | 9 | Canonical-URL + similarity-hash deduplication | `intelligence` | `NEWS-003` | P1 | 2 d |
| `P09-T003` | 9 | AI summaries/takeaways/tags with mandatory source attribution and untrusted-content isolation | `intelligence` | `NEWS-004`, `NEWS-010` | P0 | 2 d |
| `P09-T004` | 9 | GitHub trending discovery via official APIs/RSS with filters | `intelligence` | `NEWS-006` | P1 | 1.5 d |
| `P09-T005` | 9 | Stack-aware ranking and recommendations | `intelligence` | `NEWS-005` | P2 | 2 d |
| `P09-T006` | 9 | Daily Technology Briefing compilation and critical CVE/release notifications | `intelligence` | `NEWS-007`, `NEWS-008` | P1 | 2 d |
| `P09-T007` | 9 | Bookmarks, full-text search, filters, save-to-memory | `intelligence` | `NEWS-009` | P0 | 1.5 d |
| `P09-T008` | 9 | Intelligence UI `SCR-065`–`SCR-070` | `frontend` | `NEWS-001`, `NEWS-009` | P0 | 3 d |
| `P09-T009` | 9 | Local calendar with optional ICS/CalDAV sync adapters | `productivity` | `PROD-001` | P1 | 3 d |
| `P09-T010` | 9 | Tasks and desktop reminders | `productivity` | `PROD-003` | P0 | 2 d |
| `P09-T011` | 9 | Markdown notes linked to the knowledge base/RAG | `productivity` | `PROD-004` | P0 | 2 d |
| `P09-T012` | 9 | Document/PDF analysis with page-cited Q&A | `productivity` | `PROD-005` | P0 | 2 d |
| `P09-T013` | 9 | Email triage (optional IMAP/OAuth) with draft-only default and `Critical` send/delete approval | `productivity` | `PROD-002` | P2 | 3 d |
| `P09-T014` | 9 | Personal Daily Briefing `SCR-008` (agenda, tasks, system health, tech news) | `productivity` | `PROD-006` | P1 | 2 d |
| `P09-T015` | 9 | Focus Mode and personal routines (notification muting, layouts, Pomodoro) | `productivity` | `PROD-007` | P1 | 2 d |
| `P09-T016` | 9 | Productivity UI `SCR-071`–`SCR-076` | `frontend` | `PROD-003`, `PROD-004`, `PROD-005` | P0 | 3 d |

### 4.11 Phase 10 — Hardening, Performance & v1.0 Release ([PHASE-10-HARDENING-RELEASE.md](PHASE-10-HARDENING-RELEASE.md))

| Task ID | Phase | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: |
| `P10-T001` | 10 | Reproducible benchmark scripts (startup, idle RAM/CPU, API p95, model load/unload) in `scripts/` | `testing` | `TEST-007` | P1 | 2 d |
| `P10-T002` | 10 | Cold-start optimisation and measurement to interactive Command Center | `performance` | `PERF-001` | P0 | 3 d |
| `P10-T003` | 10 | Idle RAM/CPU optimisation and measurement (Tauri + FastAPI, models unloaded) | `performance` | `PERF-002`, `PERF-003` | P0 | 3 d |
| `P10-T004` | 10 | Complete Playwright E2E + accessibility suite across onboarding, chat, approvals, workflows | `testing` | `TEST-003` | P1 | 4 d |
| `P10-T005` | 10 | Full security test plan run, threat-model review, fix all critical/high findings | `testing` | `TEST-004` | P0 | 3 d |
| `P10-T006` | 10 | Release AI-evaluation and voice benchmark runs on reference hardware | `testing` | `TEST-005`, `TEST-006` | P1 | 2 d |
| `P10-T007` | 10 | Plugin SDK (Python/JSON-schema) and compatibility versioning guide | `plugins` | `PLUG-006` | P2 | 3 d |
| `P10-T008` | 10 | Ubuntu packaging (`.deb`/AppImage) and systemd user service integration | `release` | — (enabling) | P0 | 3 d |
| `P10-T009` | 10 | Update strategy: signed updates, pre-update DB snapshot, rollback | `release` | — (enabling) | P0 | 2 d |
| `P10-T010` | 10 | Release CI/CD pipeline with artifact signing and checksums | `release` | `TEST-008` | P0 | 2 d |
| `P10-T011` | 10 | Clean-machine install verification (Tier 1/2, Wayland/X11) and troubleshooting guide updates | `release` | — (enabling) | P0 | 2 d |
| `P10-T012` | 10 | Final requirements traceability, validation report and release Go/No-Go | `release` | — (enabling) | P0 | 2 d |

## 5. Requirement → Task Index

Every one of the 178 requirements maps to at least one task in its owning phase (validated when this backlog was generated).

| Requirement | Priority | Owning Phase | Tasks |
| :--- | :---: | :---: | :--- |
| `AI-001` | P0 | 2 | `P02-T004`, `P02-T014` |
| `AI-002` | P0 | 2 | `P02-T005` |
| `AI-003` | P0 | 2 | `P02-T006` |
| `AI-004` | P0 | 2 | `P02-T006`, `P02-T014` |
| `AI-005` | P1 | 5 | `P05-T008`, `P05-T014` |
| `AI-006` | P0 | 2 | `P00-T009`, `P02-T001`, `P02-T002` |
| `AI-007` | P0 | 2 | `P02-T003`, `P02-T014` |
| `AI-008` | P0 | 2 | `P02-T003` |
| `AI-009` | P0 | 2 | `P02-T007` |
| `AI-010` | P0 | 2 | `P02-T007` |
| `AI-011` | P0 | 2 | `P00-T009`, `P02-T008`, `P02-T015` |
| `AI-012` | P0 | 2 | `P02-T009`, `P02-T015` |
| `AI-013` | P1 | 2 | `P02-T011` |
| `AI-014` | P1 | 2 | `P02-T011`, `P02-T014` |
| `AI-015` | P0 | 2 | `P00-T009`, `P02-T001` |
| `AI-016` | P1 | 2 | `P02-T012`, `P02-T014` |
| `VOICE-001` | P0 | 3 | `P00-T007`, `P03-T003` |
| `VOICE-002` | P1 | 3 | `P03-T003` |
| `VOICE-003` | P0 | 3 | `P03-T004` |
| `VOICE-004` | P0 | 3 | `P03-T005` |
| `VOICE-005` | P0 | 3 | `P00-T008`, `P03-T007` |
| `VOICE-006` | P0 | 3 | `P00-T008`, `P03-T008` |
| `VOICE-007` | P1 | 3 | `P03-T010` |
| `VOICE-008` | P0 | 3 | `P00-T008`, `P03-T009` |
| `VOICE-009` | P0 | 3 | `P00-T007`, `P03-T006` |
| `VOICE-010` | P1 | 3 | `P03-T002` |
| `VOICE-011` | P0 | 3 | `P03-T001` |
| `VOICE-012` | P1 | 3 | `P03-T008` |
| `VOICE-013` | P1 | 3 | `P03-T008` |
| `VOICE-014` | P0 | 3 | `P00-T008`, `P03-T011` |
| `VOICE-015` | P0 | 3 | `P03-T004` |
| `DESKTOP-001` | P0 | 4 | `P04-T002` |
| `DESKTOP-002` | P1 | 4 | `P04-T001`, `P04-T003` |
| `DESKTOP-003` | P1 | 4 | `P04-T017` |
| `DESKTOP-004` | P0 | 4 | `P04-T004` |
| `DESKTOP-005` | P1 | 4 | `P04-T005` |
| `DESKTOP-006` | P0 | 4 | `P00-T005`, `P04-T006` |
| `DESKTOP-007` | P0 | 4 | `P04-T007` |
| `DESKTOP-008` | P0 | 4 | `P04-T008` |
| `DESKTOP-009` | P0 | 4 | `P04-T002`, `P04-T018` |
| `DESKTOP-010` | P2 | 4 | `P04-T009` |
| `DESKTOP-011` | P0 | 4 | `P04-T010` |
| `DESKTOP-012` | P1 | 4 | `P04-T001`, `P04-T003` |
| `DESKTOP-013` | P0 | 4 | `P00-T005`, `P04-T011` |
| `DESKTOP-014` | P0 | 4 | `P04-T012` |
| `VISION-001` | P0 | 6 | `P06-T001`, `P06-T011` |
| `VISION-002` | P0 | 6 | `P06-T002` |
| `VISION-003` | P1 | 6 | `P06-T005` |
| `VISION-004` | P1 | 6 | `P00-T006`, `P06-T003` |
| `VISION-005` | P1 | 6 | `P06-T006` |
| `VISION-006` | P0 | 6 | `P06-T007` |
| `VISION-007` | P2 | 6 | `P06-T008` |
| `VISION-008` | P2 | 6 | `P06-T008` |
| `VISION-009` | P1 | 6 | `P00-T005`, `P06-T009` |
| `VISION-010` | P0 | 6 | `P00-T006`, `P06-T004`, `P06-T011` |
| `VISION-011` | P1 | 6 | `P06-T010` |
| `MEMORY-001` | P0 | 5 | `P05-T002` |
| `MEMORY-002` | P1 | 5 | `P05-T003` |
| `MEMORY-003` | P0 | 5 | `P05-T004` |
| `MEMORY-004` | P2 | 5 | `P05-T005` |
| `MEMORY-005` | P0 | 5 | `P05-T008` |
| `MEMORY-006` | P0 | 5 | `P05-T004` |
| `MEMORY-007` | P0 | 5 | `P05-T009` |
| `MEMORY-008` | P0 | 5 | `P05-T006` |
| `MEMORY-009` | P0 | 5 | `P00-T004`, `P05-T007` |
| `MEMORY-010` | P1 | 5 | `P05-T010` |
| `MEMORY-011` | P0 | 5 | `P05-T011`, `P05-T014` |
| `MEMORY-012` | P0 | 5 | `P05-T012` |
| `MEMORY-013` | P0 | 5 | `P05-T013` |
| `DEV-001` | P0 | 7 | `P07-T002`, `P07-T017` |
| `DEV-002` | P0 | 7 | `P07-T004` |
| `DEV-003` | P0 | 7 | `P07-T005` |
| `DEV-004` | P0 | 7 | `P07-T003` |
| `DEV-005` | P0 | 7 | `P07-T006` |
| `DEV-006` | P1 | 7 | `P07-T007` |
| `DEV-007` | P1 | 7 | `P07-T008` |
| `DEV-008` | P1 | 7 | `P07-T009` |
| `DEV-009` | P0 | 7 | `P07-T010` |
| `DEV-010` | P1 | 7 | `P07-T011` |
| `DEV-011` | P2 | 7 | `P07-T012` |
| `DEV-012` | P0 | 7 | `P00-T011`, `P07-T001` |
| `DEV-013` | P1 | 7 | `P00-T011`, `P07-T013`, `P07-T017` |
| `DEV-014` | P0 | 7 | `P07-T014` |
| `SYSTEM-001` | P0 | 4 | `P04-T013`, `P04-T018` |
| `SYSTEM-002` | P1 | 4 | `P04-T013` |
| `SYSTEM-003` | P1 | 4 | `P04-T013` |
| `SYSTEM-004` | P0 | 4 | `P04-T014` |
| `SYSTEM-005` | P1 | 4 | `P04-T015` |
| `SYSTEM-006` | P1 | 4 | `P04-T015` |
| `SYSTEM-007` | P2 | 4 | `P04-T016` |
| `SYSTEM-008` | P1 | 4 | `P04-T016` |
| `AUTO-001` | P1 | 8 | `P08-T011` |
| `AUTO-002` | P1 | 8 | `P08-T012` |
| `AUTO-003` | P0 | 8 | `P08-T003` |
| `AUTO-004` | P1 | 8 | `P08-T004` |
| `AUTO-005` | P0 | 8 | `P08-T002` |
| `AUTO-006` | P0 | 8 | `P08-T005` |
| `AUTO-007` | P0 | 8 | `P08-T006` |
| `AUTO-008` | P0 | 8 | `P08-T007` |
| `AUTO-009` | P0 | 8 | `P08-T001`, `P08-T008` |
| `AUTO-010` | P0 | 8 | `P08-T009` |
| `AUTO-011` | P1 | 8 | `P08-T001`, `P08-T010` |
| `NEWS-001` | P0 | 9 | `P09-T001`, `P09-T008` |
| `NEWS-002` | P0 | 9 | `P09-T001` |
| `NEWS-003` | P1 | 9 | `P09-T002` |
| `NEWS-004` | P1 | 9 | `P09-T003` |
| `NEWS-005` | P2 | 9 | `P09-T005` |
| `NEWS-006` | P1 | 9 | `P09-T004` |
| `NEWS-007` | P1 | 9 | `P09-T006` |
| `NEWS-008` | P1 | 9 | `P09-T006` |
| `NEWS-009` | P0 | 9 | `P09-T007`, `P09-T008` |
| `NEWS-010` | P0 | 9 | `P09-T003` |
| `PROD-001` | P1 | 9 | `P09-T009` |
| `PROD-002` | P2 | 9 | `P09-T013` |
| `PROD-003` | P0 | 9 | `P09-T010`, `P09-T016` |
| `PROD-004` | P0 | 9 | `P09-T011`, `P09-T016` |
| `PROD-005` | P0 | 9 | `P09-T012`, `P09-T016` |
| `PROD-006` | P1 | 9 | `P09-T014` |
| `PROD-007` | P1 | 9 | `P09-T015` |
| `PLUG-001` | P1 | 8 | `P08-T013` |
| `PLUG-002` | P1 | 8 | `P08-T014` |
| `PLUG-003` | P0 | 8 | `P08-T015` |
| `PLUG-004` | P0 | 7 | `P07-T015`, `P07-T017` |
| `PLUG-005` | P0 | 7 | `P07-T016` |
| `PLUG-006` | P2 | 10 | `P10-T007` |
| `SEC-001` | P0 | 1 | `P01-T003` |
| `SEC-002` | P0 | 1 | `P01-T008` |
| `SEC-003` | P0 | 1 | `P01-T009` |
| `SEC-004` | P0 | 1 | `P01-T009` |
| `SEC-005` | P0 | 1 | `P01-T010`, `P01-T019`, `P02-T002` |
| `SEC-006` | P0 | 1 | `P00-T010`, `P01-T002`, `P01-T012`, `P02-T002` |
| `SEC-007` | P0 | 2 | `P02-T010` |
| `SEC-008` | P0 | 1 | `P00-T003`, `P01-T003`, `P01-T014` |
| `SEC-009` | P0 | 1 | `P01-T009` |
| `SEC-010` | P0 | 2 | `P02-T005` |
| `SEC-011` | P0 | 1 | `P01-T013`, `P04-T011` |
| `SEC-012` | P0 | 1 | `P01-T011`, `P01-T019` |
| `SEC-013` | P0 | 3 | `P03-T004` |
| `SEC-014` | P0 | 5 | `P05-T012` |
| `SEC-015` | P0 | 1 | `P01-T008` |
| `API-001` | P0 | 1 | `P01-T005` |
| `API-002` | P0 | 1 | `P01-T005`, `P01-T007` |
| `API-003` | P0 | 1 | `P01-T006` |
| `API-004` | P0 | 1 | `P01-T005` |
| `API-005` | P1 | 1 | `P01-T006` |
| `API-006` | P0 | 1 | `P01-T005` |
| `API-007` | P1 | 8 | `P08-T009` |
| `API-008` | P0 | 1 | `P01-T003` |
| `UI-001` | P0 | 1 | `P01-T015` |
| `UI-002` | P0 | 3 | `P00-T002`, `P03-T012` |
| `UI-003` | P0 | 4 | `P04-T012` |
| `UI-004` | P0 | 1 | `P01-T016`, `P04-T011` |
| `UI-005` | P0 | 1 | `P01-T016` |
| `UI-006` | P1 | 1 | `P01-T016` |
| `UI-007` | P0 | 1 | `P01-T018` |
| `UI-008` | P0 | 1 | `P01-T017` |
| `UI-009` | P0 | 1 | `P01-T017` |
| `UI-010` | P1 | 1 | `P01-T015` |
| `UI-011` | P0 | 1 | `P01-T013`, `P01-T019` |
| `UI-012` | P1 | 1 | `P01-T015` |
| `PERF-001` | P0 | 10 | `P00-T003`, `P10-T002` |
| `PERF-002` | P0 | 10 | `P00-T003`, `P10-T003` |
| `PERF-003` | P0 | 10 | `P10-T003` |
| `PERF-004` | P0 | 1 | `P01-T016` |
| `PERF-005` | P0 | 1 | `P01-T022` |
| `PERF-006` | P0 | 3 | `P00-T007`, `P03-T003` |
| `PERF-007` | P0 | 2 | `P02-T005` |
| `PERF-008` | P0 | 2 | `P00-T009`, `P02-T013` |
| `PERF-009` | P0 | 1 | `P01-T006` |
| `PERF-010` | P0 | 5 | `P00-T004`, `P05-T001`, `P05-T006` |
| `TEST-001` | P0 | 1 | `P01-T002`, `P01-T022` |
| `TEST-002` | P0 | 1 | `P01-T004`, `P01-T022`, `P04-T019` |
| `TEST-003` | P1 | 10 | `P10-T004` |
| `TEST-004` | P0 | 1 | `P01-T021`, `P10-T005` |
| `TEST-005` | P1 | 5 | `P05-T015`, `P10-T006` |
| `TEST-006` | P1 | 3 | `P03-T013`, `P10-T006` |
| `TEST-007` | P1 | 10 | `P10-T001` |
| `TEST-008` | P0 | 1 | `P01-T001`, `P01-T020`, `P10-T010` |

## 6. Related Documents

- [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) | [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md)
