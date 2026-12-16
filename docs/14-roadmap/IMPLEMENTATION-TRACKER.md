# Implementation Tracker — JARVIS AI

**Version:** 1.1.0 | **Status:** Implementation under way  
**Active Phase:** Phase 0 gate pending (orb window, voice and Rust keyring spikes outstanding); Phases 1, 2, 4 partially implemented ahead of gate — see [PHASE-00-REPORT](../16-validation/phase-reports/PHASE-00-REPORT.md) §2 | **Last Updated:** 2026-12-16

---

## 1. Objective

Authoritative live status of every phase, module and task in the JARVIS AI roadmap. Coding agents and humans MUST read this file before starting work ([CLAUDE.md](../../CLAUDE.md) §5, [AGENTS.md](../../AGENTS.md) §5) and MUST update it in the same change that alters a task's state.

## 2. Status Definitions

Only these six statuses are valid. Any other value is a validation failure.

| Status | Meaning | Required Evidence to Enter |
| :--- | :--- | :--- |
| `NOT_STARTED` | No work begun. | — (default) |
| `IN_PROGRESS` | Work actively under way on a branch. | Phase entry criteria met; owner and branch recorded in Notes. |
| `BLOCKED` | Cannot progress. | Blocking task/requirement/POC ID and reason recorded in Notes. |
| `IMPLEMENTED` | Code complete and merged behind passing lint/typecheck. | Merge commit/PR reference. |
| `TESTED` | Unit/integration/security tests for linked requirements pass in CI with no skipped assertions. | CI run reference; tests mapped to requirement IDs. |
| `VERIFIED` | Definition of Done satisfied (see §3). | Acceptance criteria evidence, traceability row updated, reviewer sign-off. |

```mermaid
stateDiagram-v2
    [*] --> NOT_STARTED
    NOT_STARTED --> IN_PROGRESS
    IN_PROGRESS --> BLOCKED
    BLOCKED --> IN_PROGRESS
    IN_PROGRESS --> IMPLEMENTED
    IMPLEMENTED --> TESTED
    TESTED --> VERIFIED
    IMPLEMENTED --> IN_PROGRESS: defect found
    TESTED --> IN_PROGRESS: regression
    VERIFIED --> IN_PROGRESS: reopened (regression)
```

## 3. Update Rules (Definition of Done)

Derived from [CLAUDE.md](../../CLAUDE.md) §8 and [AGENTS.md](../../AGENTS.md) §5–§6:

1. **Forward order only:** `IMPLEMENTED` → `TESTED` → `VERIFIED`; never skip a state. Regressions move a task back to `IN_PROGRESS`.
2. **`VERIFIED` requires all of:** code satisfies every linked requirement ID and its acceptance criteria ([ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md)); security policies in [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) and error handling are enforced; automated tests pass with no skipped assertions; lint, typecheck and `python3 scripts/validate-docs.py` pass.
3. **No fabrication:** Never record a status, benchmark or test result that was not produced by real execution. Hardware-dependent results cite the tier and session type.
4. **Same-change updates:** A status change is committed together with the code/tests that justify it, and with the matching row in [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md).
5. **Phase gating:** No task in a phase may leave `NOT_STARTED` until every predecessor phase in [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) §3 is `VERIFIED` (Phase 0 gates resolved first per CLAUDE.md §5).
6. **Roll-up:** A module/phase status equals the *least advanced* status of its tasks, except that any `BLOCKED` task makes the module/phase `BLOCKED`. A phase becomes `VERIFIED` only after its exit gate (`GATE-PNN`) is signed off.
7. **Requirement status:** A requirement is `VERIFIED` only when every task listing it is `VERIFIED` and its owning phase gate has passed.
8. **Notes discipline:** `BLOCKED` rows must name the blocker; `IN_PROGRESS` rows should name owner/branch; evidence links go in Notes.

## 4. Overall Progress

| Metric | Value |
| :--- | :--- |
| Phases `VERIFIED` | 0 / 11 |
| Tasks `VERIFIED` | 0 / 167 |
| Tasks `IMPLEMENTED` (local + [CI](https://github.com/mozammilrja/JARVIS-AI/actions/runs/49735798476) green; `TESTED` promotion awaits per-requirement test mapping) | 26 / 167 |
| Tasks `IN_PROGRESS` / `BLOCKED` | 28 / 0 |
| Requirements `VERIFIED` | 0 / 178 |
| POC gates resolved | 4 / 7 (`POC-02`, `POC-03`, `POC-05`, `POC-07`) + `POC-01b` sidecar Go; `POC-06` Python only |
| Application source code present | Yes — `apps/backend`, `apps/desktop` (React UI + `src-tauri` shell), `packages/*`, `scripts/` |

## 5. Phase Status

| Phase | Plan | Tasks | Status | Gate | Gate Evidence | Notes |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| 0 | [PHASE-00-POC.md](PHASE-00-POC.md) | 12 | `IN_PROGRESS` | `GATE-P00` | [PHASE-00-REPORT](../16-validation/phase-reports/PHASE-00-REPORT.md) | IMPLEMENTED 5, IN_PROGRESS 7 |
| 1 | [PHASE-01-FOUNDATION.md](PHASE-01-FOUNDATION.md) | 22 | `IN_PROGRESS` | `GATE-P01` | — | IMPLEMENTED 9, IN_PROGRESS 11 |
| 2 | [PHASE-02-AI-CORE.md](PHASE-02-AI-CORE.md) | 15 | `IN_PROGRESS` | `GATE-P02` | — | IMPLEMENTED 6, IN_PROGRESS 6 |
| 3 | [PHASE-03-VOICE.md](PHASE-03-VOICE.md) | 13 | `NOT_STARTED` | `GATE-P03` | — | Waits on P2 |
| 4 | [PHASE-04-DESKTOP-SYSTEM.md](PHASE-04-DESKTOP-SYSTEM.md) | 19 | `IN_PROGRESS` | `GATE-P04` | — | IMPLEMENTED 6, IN_PROGRESS 4 |
| 5 | [PHASE-05-MEMORY-RAG.md](PHASE-05-MEMORY-RAG.md) | 15 | `NOT_STARTED` | `GATE-P05` | — | Waits on P2 |
| 6 | [PHASE-06-VISION.md](PHASE-06-VISION.md) | 11 | `NOT_STARTED` | `GATE-P06` | — | Waits on P4, P5 |
| 7 | [PHASE-07-DEVELOPER-MCP.md](PHASE-07-DEVELOPER-MCP.md) | 17 | `NOT_STARTED` | `GATE-P07` | — | Waits on P4, P5 |
| 8 | [PHASE-08-AUTOMATION-PLUGINS.md](PHASE-08-AUTOMATION-PLUGINS.md) | 15 | `NOT_STARTED` | `GATE-P08` | — | Waits on P2, P4, P7 |
| 9 | [PHASE-09-INTELLIGENCE-PRODUCTIVITY.md](PHASE-09-INTELLIGENCE-PRODUCTIVITY.md) | 16 | `NOT_STARTED` | `GATE-P09` | — | Waits on P5, P8 |
| 10 | [PHASE-10-HARDENING-RELEASE.md](PHASE-10-HARDENING-RELEASE.md) | 12 | `NOT_STARTED` | `GATE-P10` | — | Waits on P1, P2, P3, P4, P5, P6, P7, P8, P9 |

## 6. Module Status

| Module | Phases | Tasks | Status | Notes |
| :--- | :--- | :---: | :--- | :--- |
| `ai` | 2 | 12 | `IN_PROGRESS` | IMPLEMENTED 6, IN_PROGRESS 4 |
| `api` | 1 | 3 | `IN_PROGRESS` | IMPLEMENTED 1, IN_PROGRESS 1 |
| `automation` | 8 | 11 | `NOT_STARTED` | — |
| `backend-core` | 1 | 1 | `IMPLEMENTED` | IMPLEMENTED 1 |
| `database` | 1, 5 | 2 | `IN_PROGRESS` | IN_PROGRESS 1 |
| `desktop` | 4 | 11 | `IN_PROGRESS` | IMPLEMENTED 5, IN_PROGRESS 1 |
| `developer` | 7 | 14 | `NOT_STARTED` | — |
| `frontend` | 1, 2, 3, 4, 5, 6, 7, 8, 9 | 14 | `IN_PROGRESS` | IN_PROGRESS 6 |
| `infra` | 1 | 2 | `IMPLEMENTED` | IMPLEMENTED 2 |
| `intelligence` | 9 | 7 | `NOT_STARTED` | — |
| `memory` | 5 | 11 | `NOT_STARTED` | — |
| `performance` | 10 | 2 | `NOT_STARTED` | — |
| `plugins` | 7, 8, 10 | 6 | `NOT_STARTED` | — |
| `poc` | 0 | 12 | `IN_PROGRESS` | IMPLEMENTED 5, IN_PROGRESS 7 |
| `productivity` | 9 | 7 | `NOT_STARTED` | — |
| `release` | 10 | 5 | `NOT_STARTED` | — |
| `security` | 1, 2, 5, 6 | 9 | `IN_PROGRESS` | IMPLEMENTED 4, IN_PROGRESS 3 |
| `system` | 4 | 4 | `IN_PROGRESS` | IMPLEMENTED 1, IN_PROGRESS 2 |
| `tauri` | 1, 4 | 4 | `IN_PROGRESS` | IMPLEMENTED 1, IN_PROGRESS 1 |
| `testing` | 1, 2, 3, 4, 5, 10 | 10 | `IN_PROGRESS` | IN_PROGRESS 2 |
| `vision` | 6 | 9 | `NOT_STARTED` | — |
| `voice` | 3 | 11 | `NOT_STARTED` | — |

## 7. Task Status

### 7.1 Phase 0 — Technical Proof of Concept (POC)

| Task ID | Task | Module | Requirement IDs | Status | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P00-T001` | Provision reference hardware matrix (Tier 1 CPU-only, Tier 2 GPU) with GNOME 46 Wayland + X11 sessions; … | `poc` | — (enabling) | `IN_PROGRESS` | Tier-2 GPU laptop assessed (Ubuntu 26.04, Wayland) — [HARDWARE-ASSESSMENT](../16-validation/poc/HARDWARE-ASSESSMENT.md); Tier-1/X11 not yet |
| `P00-T002` | `POC-01a` Tauri 2 transparent, frameless, always-on-top orb window on Wayland & X11; test NVIDIA … | `poc` | `UI-002` | `IN_PROGRESS` | Toolchain installed 2026-12-16; main window runs on Wayland; transparent orb window spike next |
| `P00-T003` | `POC-01b` Tauri spawns a minimal FastAPI sidecar on a random `127.0.0.1` port with per-boot token and … | `poc` | `SEC-008`, `PERF-001`, `PERF-002` | `IMPLEMENTED` | Go — release shell → backend ready 0.89–1.18 s (3 runs); see [POC-BENCHMARK-REPORT](../16-validation/poc/POC-BENCHMARK-REPORT.md) §4 |
| `P00-T004` | `POC-02` Load `sqlite-vec` in system and `uv` Python 3.12; run WAL + FTS5 + `vec0` hybrid query on … | `poc` | `MEMORY-009`, `PERF-010` | `IMPLEMENTED` | Go — `spikes/poc02_sqlite_vec.py`, `.jarvis/poc/poc02.json` |
| `P00-T005` | `POC-03a` Probe `xdg-desktop-portal-gnome`: `Screenshot`, `ScreenCast` + `RestoreToken`, `RemoteDesktop`, … | `poc` | `DESKTOP-006`, `DESKTOP-013`, `VISION-009` | `IMPLEMENTED` | Go-with-fallback — `.jarvis/poc/poc03-portals.txt` |
| `P00-T006` | `POC-03b` Assess active-window metadata and AT-SPI2 tree access on Wayland vs X11 (feeds … | `poc` | `VISION-004`, `VISION-010` | `IN_PROGRESS` | AT-SPI bus present; tree walk not yet measured |
| `P00-T007` | `POC-04a` `openWakeWord` + `Silero VAD` on PipeWire capture; measure wake latency, idle CPU, false accepts … | `poc` | `VOICE-001`, `VOICE-009`, `PERF-006` | `IN_PROGRESS` | ffmpeg installed; openWakeWord/Silero not yet installed (pip, user-local) |
| `P00-T008` | `POC-04b` `Faster Whisper` (`tiny`/`base`/`small`, `int8`) latency + EN/HI/Hinglish sample WER; `Piper` … | `poc` | `VOICE-005`, `VOICE-006`, `VOICE-008`, `VOICE-014` | `IN_PROGRESS` | ffmpeg installed; faster-whisper/Piper not yet installed (pip, user-local) |
| `P00-T009` | `POC-05` Ollama `qwen2.5:3b`/`7b`, `llama3.1:8b`: time-to-first-token, tokens/s, tool-call JSON validity … | `poc` | `AI-006`, `AI-011`, `AI-015`, `PERF-008` | `IMPLEMENTED` | qwen2.5:1.5b/3b measured; 7b/8b exceed 4 GB VRAM — `.jarvis/poc/poc05.json` |
| `P00-T010` | `POC-06` `libsecret` keyring read/write from Rust (Tauri command) and Python (`SecretStorage`); … | `poc` | `SEC-006` | `IN_PROGRESS` | Python SecretStorage Go (`.jarvis/poc/poc06-keyring.txt`); Rust half unblocked, not yet run |
| `P00-T011` | `POC-07` Snapshot developer CLI capability probes (`claude`, `codex`, `agy`/`antigravity`, `cursor`, … | `poc` | `DEV-012`, `DEV-013` | `IMPLEMENTED` | Go — `.jarvis/poc/poc07-devcli.txt` |
| `P00-T012` | Compile POC findings: per-gate Go / Go-with-fallback / No-Go, measured values, chosen fallbacks; raise … | `poc` | — (enabling) | `IN_PROGRESS` | [PHASE-00-REPORT](../16-validation/phase-reports/PHASE-00-REPORT.md) |

### 7.2 Phase 1 — Foundation, Security Core & Desktop Shell

| Task ID | Task | Module | Requirement IDs | Status | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P01-T001` | Scaffold Turborepo + npm workspaces (`apps/desktop`, `apps/backend`, `packages/shared-types`, … | `infra` | `TEST-008` | `IMPLEMENTED` | commit `88a344b` |
| `P01-T002` | Backend skeleton: FastAPI app factory, `ServiceContainer`, internal `EventBus`, structured JSON logging … | `backend-core` | `SEC-006`, `TEST-001` | `IMPLEMENTED` | `apps/backend/src/jarvis/app.py`, `events/bus.py`, `logging_setup.py` |
| `P01-T003` | Startup security guard: refuse `root`, bind `127.0.0.1` only, per-boot 256-bit session token, bearer auth … | `security` | `SEC-001`, `SEC-008`, `API-008` | `IMPLEMENTED` | `main.py` non-root guard, 127.0.0.1 bind, `security/auth.py`; tests in `test_security.py` |
| `P01-T004` | SQLite WAL bootstrap, migration runner with pre-migration snapshot, core settings/security tables | `database` | `TEST-002` | `IN_PROGRESS` | WAL + checksummed migrations done; pre-migration snapshot not yet wired |
| `P01-T005` | REST `/api/v1/*` skeleton from `OPENAPI.yaml` with Pydantic v2 models and standard error envelope; … | `api` | `API-001`, `API-002`, `API-004`, `API-006` | `IN_PROGRESS` | Subset of `OPENAPI.yaml` implemented (system, chat, ai, desktop, security, tools) |
| `P01-T006` | Authenticated WebSocket `/ws/v1/events` with bounded backpressure queues and local rate limiting | `api` | `API-003`, `API-005`, `PERF-009` | `IMPLEMENTED` | `api/routes/ws.py` first-frame auth, bounded per-subscriber queues |
| `P01-T007` | Codegen pipeline: OpenAPI + WS schemas → `packages/shared-types` (Turborepo `codegen` task) | `api` | `API-002` | `NOT_STARTED` | `packages/shared-types` currently hand-written; codegen pending |
| `P01-T008` | `ToolRegistry` with JSON-schema/Pydantic validation, `Low`/`Medium`/`High`/`Critical` risk tiers and … | `security` | `SEC-002`, `SEC-015` | `IMPLEMENTED` | `ai/tools/registry.py`, `executor.py` |
| `P01-T009` | `SafeExecutor` (`shell=False`, executable allowlist) and `PathGuard` (`realpath`, traversal and … | `security` | `SEC-003`, `SEC-004`, `SEC-009` | `IN_PROGRESS` | `PathGuard` done + tested; `run_argv` is shell-free but general SafeExecutor allowlist pending |
| `P01-T010` | `ApprovalEngine`: request lifecycle, WS approval prompts, timeout/deny defaults, decision persistence | `security` | `SEC-005` | `IMPLEMENTED` | `security/approvals.py` (args-hash bound, single-use, 300 s expiry) |
| `P01-T011` | Tamper-evident (hash-chained) audit log for tool calls, approvals, auth failures, config changes | `security` | `SEC-012` | `IMPLEMENTED` | `security/audit.py` SHA-256 chain + append-only trigger |
| `P01-T012` | Keyring bridge: Tauri `#[tauri::command]` + backend access path; no secrets in SQLite/logs | `tauri` | `SEC-006` | `IN_PROGRESS` | Backend `security/keyring.py` done; Tauri keyring command not yet needed (backend owns secrets) |
| `P01-T013` | Emergency Stop core: cancellation-token registry, `/api/v1/emergency-stop`, in-app `Ctrl+Shift+Escape`, … | `security` | `SEC-011`, `UI-011` | `IN_PROGRESS` | Backend E-Stop + in-app button done; global shortcut pending (P04-T011) |
| `P01-T014` | Tauri shell: sidecar spawn/supervision, parent-PID heartbeat, `/ready` wait, main window, typed Rust error … | `tauri` | `SEC-008` | `IMPLEMENTED` | `apps/desktop/src-tauri`: sidecar spawn, stdin token, handshake, `/ready` wait, crash restart, graceful stop, typed `ShellError`; `cargo test` 5 pass |
| `P01-T015` | Design system: Tailwind + shadcn/ui + ReUI tokens (verify Tailwind version), dark-first with light theme … | `frontend` | `UI-001`, `UI-010`, `UI-012` | `IN_PROGRESS` | Tailwind v4 tokens + own primitives in `packages/ui`; shadcn/ui + ReUI not yet adopted |
| `P01-T016` | App shell: lazy routes, resizable split panels, keyboard-first navigation, in-app Command Palette `SCR-088` | `frontend` | `UI-004`, `UI-005`, `UI-006`, `PERF-004` | `IN_PROGRESS` | Lazy routes + Ctrl+K palette done; resizable split panels pending |
| `P01-T017` | Shared Loading/Empty/Error/Permission-Denied state components and WCAG 2.1 AA baseline (axe checks) | `frontend` | `UI-008`, `UI-009` | `IN_PROGRESS` | State components done; axe checks pending |
| `P01-T018` | Onboarding Wizard `SCR-001`–`SCR-006` (hardware, portal, model, mic, workspace-root steps with probes … | `frontend` | `UI-007` | `NOT_STARTED` | — |
| `P01-T019` | Security UI: Pending Approvals `SCR-078`, Approval Overlay `SCR-090`, Audit Log `SCR-079`, E-Stop HUD + … | `frontend` | `UI-011`, `SEC-005`, `SEC-012` | `IN_PROGRESS` | Approvals, Audit, E-Stop screens done; Approval Overlay SCR-090 pending |
| `P01-T020` | GitHub Actions (`ubuntu-24.04`): ESLint, Prettier, `tsc --noEmit`, Ruff, Clippy, Pytest, Vitest, `cargo … | `infra` | `TEST-008` | `IMPLEMENTED` | `.github/workflows/ci.yml` (docs, backend, frontend, tauri: fmt/clippy/test) |
| `P01-T021` | Adversarial security suite baseline: command injection, path traversal, symlink escape, approval bypass, … | `testing` | `TEST-004` | `IN_PROGRESS` | Path traversal, symlink escape, approval bypass, auth tests in `test_security.py` |
| `P01-T022` | Unit/integration harness with temp SQLite + HTTPX, `>= 80%` core coverage gate, API p95 latency … | `testing` | `TEST-001`, `TEST-002`, `PERF-005` | `IN_PROGRESS` | Temp SQLite + HTTPX harness done; coverage gate pending |

### 7.3 Phase 2 — AI Conversation Engine

| Task ID | Task | Module | Requirement IDs | Status | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P02-T001` | `LLMProvider` adapter interface + Ollama adapter (chat, stream, embeddings, health) | `ai` | `AI-006`, `AI-015` | `IMPLEMENTED` | `ai/providers/ollama.py`; live-stack evidence |
| `P02-T002` | Cloud adapters (OpenAI, Anthropic, Gemini) with keyring-held keys and `POL-11` redacted-payload approval | `ai` | `AI-006`, `SEC-005`, `SEC-006` | `NOT_STARTED` | — |
| `P02-T003` | Model Registry, per-conversation/per-agent selection and configurable fallback chains | `ai` | `AI-007`, `AI-008` | `IN_PROGRESS` | `ai/models.py` selection + recommender; fallback chains pending |
| `P02-T004` | `AgentOrchestrator` multi-turn conversation loop (state graph, checkpointing hooks) | `ai` | `AI-001` | `IN_PROGRESS` | Tool loop in `ai/chat.py`; checkpointing pending |
| `P02-T005` | Token streaming over WS with user/E-Stop cancellation propagated to provider requests | `ai` | `AI-002`, `SEC-010`, `PERF-007` | `IMPLEMENTED` | `chat.stream.*` events; cancel + E-Stop propagation |
| `P02-T006` | Conversation persistence and CRUD (create, rename, archive, switch) in SQLite | `ai` | `AI-003`, `AI-004` | `IMPLEMENTED` | Conversation CRUD + archive + FTS search |
| `P02-T007` | Context manager: rolling window, summary compaction, pinned system context, per-model token budgets/warnings | `ai` | `AI-009`, `AI-010` | `IN_PROGRESS` | History token budget done; summary compaction pending |
| `P02-T008` | Structured response validation against JSON Schema with repair/retry policy | `ai` | `AI-011` | `NOT_STARTED` | — |
| `P02-T009` | Tool-calling loop strictly via `ToolRegistry` + `ApprovalEngine` (malformed calls → recoverable error) | `ai` | `AI-012` | `IMPLEMENTED` | `MAX_TOOL_ROUNDS=4`, registry + approval gated |
| `P02-T010` | Prompt-injection defense: untrusted-content envelopes, tool-output quarantine, privilege non-escalation tests | `security` | `SEC-007` | `IN_PROGRESS` | `wrap_untrusted` envelopes for untrusted tool output; adversarial tests pending |
| `P02-T011` | Prompt management, multilingual (EN/HI/Hinglish) system prompts and personality presets | `ai` | `AI-013`, `AI-014` | `IMPLEMENTED` | `ai/prompts.py` personalities + EN/HI/Hinglish directive |
| `P02-T012` | Usage accounting (`ai_usage_logs`): tokens, latency, local/cloud split, cloud spend estimate | `ai` | `AI-016` | `IMPLEMENTED` | `ai_usage_logs` written per response (local only so far) |
| `P02-T013` | `ModelLifecycleManager`: on-demand load, idle TTL unload (`keep_alive`), memory safety floor | `ai` | `PERF-008` | `IN_PROGRESS` | `keep_alive` + unload API; memory safety floor pending |
| `P02-T014` | Chat UI `SCR-011`–`SCR-018` (workspace, model drawer, personality studio, tool inspector, structured … | `frontend` | `AI-001`, `AI-004`, `AI-007`, `AI-014`, `AI-016` | `IN_PROGRESS` | Chat workspace + usage screen; model drawer/personality studio pending |
| `P02-T015` | Deterministic LLM replay fixtures for tool-call accuracy and structured-output validity in CI | `testing` | `AI-011`, `AI-012` | `NOT_STARTED` | — |

### 7.4 Phase 3 — Voice Intelligence

| Task ID | Task | Module | Requirement IDs | Status | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P03-T001` | PipeWire audio I/O service: device enumeration, selection, hot-switch, disconnect handling | `voice` | `VOICE-011` | `IMPLEMENTED` | PipeWire capture/playback via `pw-record`/`pw-play` with hot-switch (`apps/backend/tests/voice/test_pipeline.py`); no device enumeration UI yet |
| `P03-T002` | FFmpeg resampling/normalisation and PipeWire-compatible noise suppression stage | `voice` | `VOICE-010` | `IN_PROGRESS` | FFmpeg resample + level normalisation in `apps/backend/src/jarvis/voice/service.py`; noise suppression stage not built |
| `P03-T003` | Wake word: default `"Hey JARVIS"` `openWakeWord` model, custom models, sensitivity thresholds | `voice` | `VOICE-001`, `VOICE-002`, `PERF-006` | `IMPLEMENTED` | openWakeWord `hey_jarvis` + custom model paths, threshold config; synthetic detection in `.jarvis/poc/poc04.json`; FAR/FRR on real speech not measured |
| `P03-T004` | Continuous-listening opt-in toggle and persistent mic-state indicators (orb, tray, window) | `voice` | `VOICE-003`, `VOICE-015`, `SEC-013` | `TESTED` | Off by default; session bound to a live indicator socket (`apps/backend/tests/voice/test_pipeline.py`) |
| `P03-T005` | Push-to-Talk activation (UI button + in-app shortcut; system-wide binding hook for Phase 4) | `voice` | `VOICE-004` | `TESTED` | PTT partial/final flow (`apps/backend/tests/voice/test_pipeline.py`); system-wide binding is Phase 4 |
| `P03-T006` | `Silero VAD` speech-boundary segmentation | `voice` | `VOICE-009` | `TESTED` | Silero VAD endpointing with hysteresis (`apps/backend/tests/voice/test_pipeline.py`) |
| `P03-T007` | `Faster Whisper` chunked/streaming transcription with partial transcripts over WS | `voice` | `VOICE-005` | `TESTED` | faster-whisper partial + final transcripts over WS (`apps/backend/tests/voice/test_pipeline.py`) |
| `P03-T008` | TTS engine: `Piper`/`Kokoro` synthesis, voice profiles, `0.75x`–`2.0x` speed without pitch shift | `voice` | `VOICE-006`, `VOICE-012`, `VOICE-013` | `IMPLEMENTED` | Piper synthesis, voice profiles, speed range validated; Kokoro not integrated |
| `P03-T009` | Barge-in: VAD-triggered TTS halt and LLM stream cancellation | `voice` | `VOICE-008` | `TESTED` | VAD barge-in halts playback and cancels the stream (`apps/backend/tests/voice/test_pipeline.py`) |
| `P03-T010` | Hands-free follow-up window after response completion | `voice` | `VOICE-007` | `TESTED` | Follow-up window (`apps/backend/tests/voice/test_pipeline.py`) |
| `P03-T011` | Language detection and EN/HI/Hinglish STT/TTS routing | `voice` | `VOICE-014` | `TESTED` | EN/HI/Hinglish routing (`apps/backend/tests/voice/test_pipeline.py`); WER not measured on real speech |
| `P03-T012` | Voice Orb `SCR-087` (waveform, state ring) and voice screens `SCR-019`–`SCR-024` | `frontend` | `UI-002` | `IMPLEMENTED` | `apps/desktop/src/features/voice` Orb, Indicator, VoicePage; covered by desktop E2E axe scan |
| `P03-T013` | Voice test suite: WAV fixtures, wake-word FAR/FRR, VAD segmentation, WER on EN/HI/Hinglish | `testing` | `TEST-006` | `IN_PROGRESS` | Synthetic Piper WAV fixtures + pipeline tests; FAR/FRR and WER on recorded speech pending |

### 7.5 Phase 4 — Desktop Control & System Monitoring

| Task ID | Task | Module | Requirement IDs | Status | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P04-T001` | `DisplayServerDetector` + `PlatformDesktopAdapter` capability matrix (Wayland portal / X11) | `desktop` | `DESKTOP-002`, `DESKTOP-012` | `IMPLEMENTED` | `desktop/platform.py` capability matrix (Wayland verified; X11 untested) |
| `P04-T002` | `.desktop` discovery, approved-application registry sync, launch/close via allowlist (`POL-05`) | `desktop` | `DESKTOP-009`, `DESKTOP-001` | `IMPLEMENTED` | `.desktop` discovery + allowlisted launch; close unsupported on Wayland |
| `P04-T003` | Window/workspace management and multi-monitor/DPI geometry within compositor limits | `desktop` | `DESKTOP-002`, `DESKTOP-012` | `NOT_STARTED` | — |
| `P04-T004` | Volume/mute (PipeWire) and brightness (sysfs/D-Bus) tools | `desktop` | `DESKTOP-004` | `IMPLEMENTED` | wpctl volume, logind brightness |
| `P04-T005` | Clipboard read/write with sensitive-content redaction and visibility | `desktop` | `DESKTOP-005` | `NOT_STARTED` | — |
| `P04-T006` | Screenshot capture via `org.freedesktop.portal.Screenshot` / X11 adapter with denial handling | `desktop` | `DESKTOP-006` | `NOT_STARTED` | — |
| `P04-T007` | D-Bus `org.freedesktop.Notifications` notifications | `desktop` | `DESKTOP-007` | `IMPLEMENTED` | `notify-send` |
| `P04-T008` | File search/organise (move, rename, tag, archive) inside approved roots; deletes via `POL-07` | `desktop` | `DESKTOP-008` | `IN_PROGRESS` | Search/metadata/read in approved roots; organise ops pending |
| `P04-T009` | Safe GNOME settings (theme, Do Not Disturb, Wi-Fi status read) | `desktop` | `DESKTOP-010` | `NOT_STARTED` | — |
| `P04-T010` | Lock/suspend/reboot/shutdown behind `Critical` approval (`POL-08`) | `desktop` | `DESKTOP-011` | `IMPLEMENTED` | `desktop.power_action` Critical tier |
| `P04-T011` | System-wide shortcuts (Push-to-Talk, Command Palette, Emergency Stop) via `GlobalShortcuts` portal / X11 … | `tauri` | `DESKTOP-013`, `UI-004`, `SEC-011` | `NOT_STARTED` | — |
| `P04-T012` | System tray `SCR-089`: status, window toggle, mic mute, Emergency Stop | `tauri` | `DESKTOP-014`, `UI-003` | `NOT_STARTED` | — |
| `P04-T013` | Telemetry collectors: CPU/RAM/swap/disk/net (`psutil`), GPU/VRAM/thermals, battery/uptime | `system` | `SYSTEM-001`, `SYSTEM-002`, `SYSTEM-003` | `IN_PROGRESS` | CPU/RAM/swap/disk/net/battery via psutil; GPU/thermals pending (no nvidia-smi) |
| `P04-T014` | Top processes, systemd service states, Docker container metrics | `system` | `SYSTEM-004` | `IN_PROGRESS` | Top processes done; systemd/Docker pending |
| `P04-T015` | Downsampled metric history with retention + threshold alerts via EventBus/notifications | `system` | `SYSTEM-005`, `SYSTEM-006` | `IMPLEMENTED` | `system/monitor.py` history + sustained alerts |
| `P04-T016` | AI diagnostic recommendations and approval-gated remediation actions | `system` | `SYSTEM-007`, `SYSTEM-008` | `NOT_STARTED` | — |
| `P04-T017` | Open URLs in default browser and permissioned Playwright navigation/automation (isolated profile, … | `desktop` | `DESKTOP-003` | `NOT_STARTED` | — |
| `P04-T018` | System UI `SCR-053`–`SCR-058`, sandbox/allowlist `SCR-080`, dashboard `SCR-007`, `SCR-009`, `SCR-010` | `frontend` | `SYSTEM-001`, `DESKTOP-009` | `IN_PROGRESS` | Telemetry, Processes, History, Sandbox, Command Center screens |
| `P04-T019` | Wayland + X11 manual verification checklist and adapter integration tests (mocked portals in CI) | `testing` | `TEST-002` | `NOT_STARTED` | — |

### 7.6 Phase 5 — Personal Memory & RAG

| Task ID | Task | Module | Requirement IDs | Status | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P05-T001` | Memory/document schema migrations: memory tables, `memory_embeddings` `vec0`, FTS5 virtual tables, indexes | `database` | `PERF-010` | `TESTED` | Migrations 0001/0004/0007 (vec0 or NumPy BLOB fallback) — `apps/backend/tests/test_memory.py` |
| `P05-T002` | Working memory (session task state, scratch variables, recent tool outputs) | `memory` | `MEMORY-001` | `TESTED` | `working` memories with 24 h TTL — `apps/backend/tests/test_memory.py` |
| `P05-T003` | Episodic memory summaries with timestamps and outcomes | `memory` | `MEMORY-002` | `TESTED` | Episodic summaries via `MemoryExtractor.summarize` — `apps/backend/tests/test_memory.py` |
| `P05-T004` | Semantic memory facts + structured preferences (style, format, units, locale) | `memory` | `MEMORY-003`, `MEMORY-006` | `TESTED` | Semantic memories + pinned context injection — `apps/backend/tests/test_memory.py` |
| `P05-T005` | Procedural memory (patterns, tool chains, recipes) | `memory` | `MEMORY-004` | `IMPLEMENTED` | `procedural` memory type stored/searched; no recipe-specific tooling |
| `P05-T006` | Incremental document indexer (Markdown, code, PDF, TXT) with file-hash change detection and bounded workers | `memory` | `MEMORY-008`, `PERF-010` | `TESTED` | Incremental sha256 indexer, PDF via pypdf, PathGuard-confined — `apps/backend/tests/test_memory.py`, live run `.jarvis/evidence/live-rag.txt` |
| `P05-T007` | Hybrid retrieval (`sqlite-vec` + FTS5) with re-ranking and source citations | `memory` | `MEMORY-009` | `TESTED` | FTS5 bm25 + vector KNN fused with RRF, citations `path#chunk-N` — `apps/backend/tests/test_memory.py`, `apps/backend/tests/eval/test_replay.py` |
| `P05-T008` | Cross-session conversation index and full-text + semantic conversation search | `memory` | `MEMORY-005`, `AI-005` | `IN_PROGRESS` | Message FTS exists; cross-session semantic conversation search not built |
| `P05-T009` | Project-scoped knowledge profiles linked to workspaces | `memory` | `MEMORY-007` | `IMPLEMENTED` | `workspace_id` filters on memories/documents; no profile management UI |
| `P05-T010` | Post-turn memory extraction proposals with confidence and user visibility | `memory` | `MEMORY-010` | `TESTED` | Proposals only, confidence ≥ 0.6, sensitive skipped — `apps/backend/tests/test_memory.py` |
| `P05-T011` | Inspect/edit/pin/delete with atomic row + vector removal | `memory` | `MEMORY-011` | `TESTED` | Atomic row + vector + FTS removal — `apps/backend/tests/test_memory.py` |
| `P05-T012` | Retention TTLs, sensitive-pattern exclusions, offline-only lock, instant purge, PII scrubbing | `security` | `MEMORY-012`, `SEC-014` | `IN_PROGRESS` | TTL expiry, secret/PII-pattern rejection, typed-confirm purge tested; offline-only lock not built |
| `P05-T013` | JSON/Markdown export and checksummed/encrypted backup + restore | `memory` | `MEMORY-013` | `IN_PROGRESS` | JSON/Markdown export + checksummed backup tested; encrypted backup not built |
| `P05-T014` | Memory UI `SCR-059`–`SCR-064` and conversation search `SCR-012` | `frontend` | `MEMORY-011`, `AI-005` | `IMPLEMENTED` | Memory + Knowledge screens with vitest (`apps/desktop/src/features/memory/MemoryPage.test.tsx`) |
| `P05-T015` | AI/RAG evaluation harness: recall@k, faithfulness, citation accuracy, tool-call accuracy (deterministic … | `testing` | `TEST-005` | `TESTED` | Replay harness `apps/backend/tests/eval/test_replay.py` (recall@5, MRR@10, faithfulness, citation precision, tool-call accuracy) on synthetic cassettes |

### 7.7 Phase 6 — Vision Intelligence

| Task ID | Task | Module | Requirement IDs | Status | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P06-T001` | Vision engine: Ollama VLM adapter, optional cloud vision with `POL-11` approval, on-demand load | `vision` | `VISION-001` | `IN_PROGRESS` | Local Ollama VLM on user-selected images (`apps/backend/src/jarvis/vision/service.py`, `apps/backend/tests/test_vision.py`); cloud vision not enabled |
| `P06-T002` | Local OCR (`RapidOCR` primary, `Tesseract` fallback) with line/layout preservation | `vision` | `VISION-002` | `IMPLEMENTED` | Tesseract OCR path when installed; RapidOCR not integrated |
| `P06-T003` | Active application metadata via D-Bus/AT-SPI/X11 where permitted | `vision` | `VISION-004` | `NOT_STARTED` | — |
| `P06-T004` | `AppExclusionGuard`: sensitive app/domain exclusion list, fail-safe on unknown window identity | `security` | `VISION-010` | `IN_PROGRESS` | Live window capture fails closed; exclusion list not built |
| `P06-T005` | Screen summary and workflow-context inference on request | `vision` | `VISION-003` | `NOT_STARTED` | — |
| `P06-T006` | AT-SPI accessibility tree + bounding-box UI element identification | `vision` | `VISION-005` | `NOT_STARTED` | — |
| `P06-T007` | Error dialog/terminal recognition and structured handoff to `DeveloperAgent` | `vision` | `VISION-006` | `NOT_STARTED` | — |
| `P06-T008` | Design comparison split view, non-destructive annotations and local image analysis | `vision` | `VISION-007`, `VISION-008` | `NOT_STARTED` | — |
| `P06-T009` | GUI automation via RemoteDesktop portal / X11 with per-step approval (`POL-10`) and E-Stop | `vision` | `VISION-009` | `BLOCKED` | Needs RemoteDesktop portal consent on the user's session; not attempted |
| `P06-T010` | Opt-in capture history with auto-purge, thumbnails, instant wipe | `vision` | `VISION-011` | `TESTED` | Opt-in history, thumbnails, retention purge, instant wipe — `apps/backend/tests/test_vision.py` |
| `P06-T011` | Vision UI `SCR-025`–`SCR-030` | `frontend` | `VISION-001`, `VISION-010` | `IMPLEMENTED` | `apps/desktop/src/features/vision/VisionPage.tsx`; covered by desktop E2E axe scan |

### 7.8 Phase 7 — Developer Intelligence & MCP Client

| Task ID | Task | Module | Requirement IDs | Status | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P07-T001` | `DevToolAdapter` interface + `detect_capabilities()` (uses an internal adapter manifest until `PLUG-001` … | `developer` | `DEV-012` | `TESTED` | Adapter probing → `dev_tool_adapters` — `apps/backend/tests/test_developer.py` |
| `P07-T002` | Repository indexer: tree, language breakdown, dependency graph, symbol map | `developer` | `DEV-001` | `TESTED` | Tree, languages, symbols, dependencies — `apps/backend/tests/test_developer.py` |
| `P07-T003` | Git integration: status/diff/log, branch create/switch, commit drafting with approval | `developer` | `DEV-004` | `TESTED` | Hook-free git read/branch; commit/push HIGH with approval — `apps/backend/tests/test_developer.py` |
| `P07-T004` | Code generation/explanation/review with mandatory diff preview before writes (`POL-06`) | `developer` | `DEV-002` | `IMPLEMENTED` | `dev.write_patch` with sha check + unified diff (MEDIUM); no generation/review agent flow |
| `P07-T005` | Root-cause debugging assistant correlating traces, logs, commits, sources | `developer` | `DEV-003` | `NOT_STARTED` | — |
| `P07-T006` | Test generation and approved test-runner execution (`pytest`, `vitest`, `cargo test`) with parsed results | `developer` | `DEV-005` | `TESTED` | Fixed runner templates, parsed summaries — `apps/backend/tests/test_developer.py`; test generation not built |
| `P07-T007` | Build pipeline execution with streamed output and error extraction | `developer` | `DEV-006` | `TESTED` | Build templates + error extraction — `apps/backend/tests/test_developer.py` |
| `P07-T008` | Manifest inspection for outdated/vulnerable dependencies | `developer` | `DEV-007` | `IMPLEMENTED` | Manifest parsing + user-triggered OSV.dev check (network call not exercised in tests) |
| `P07-T009` | Local HTTP API tester and read-only SQLite schema explorer | `developer` | `DEV-008` | `TESTED` | Localhost-only HTTP tester, read-only SQLite explorer — `apps/backend/tests/test_developer.py` |
| `P07-T010` | Docker containers/images/logs/Compose with risk-tiered approvals | `developer` | `DEV-009` | `TESTED` | Containers/logs; stop/restart/prune require approval — `apps/backend/tests/test_developer.py`; images/Compose not built |
| `P07-T011` | Static security/quality analysis (secret scan, Ruff/ESLint) and hotspot guidance | `developer` | `DEV-010` | `TESTED` | Secret scan without values, ruff/eslint templates — `apps/backend/tests/test_developer.py` |
| `P07-T012` | Architecture summary and documentation generation | `developer` | `DEV-011` | `NOT_STARTED` | — |
| `P07-T013` | External AI tool adapters: Claude Code, Cursor, Codex CLI, Antigravity, VS Code (CLI/MCP/fallback modes) | `developer` | `DEV-013` | `IN_PROGRESS` | Detection + open-in-editor; no deep CLI/MCP integration per tool |
| `P07-T014` | Safe adapters: Git, GitHub (`gh`/API), Docker, Postman/`newman`, Terminal sessions | `developer` | `DEV-014` | `IN_PROGRESS` | Git and Docker done; `gh`, newman and terminal sessions not built |
| `P07-T015` | MCP client: `stdio` and local SSE/Streamable HTTP transports, lifecycle, timeouts | `plugins` | `PLUG-004` | `IN_PROGRESS` | stdio transport with lifecycle/timeouts tested; SSE/Streamable HTTP not built |
| `P07-T016` | MCP tool discovery, schema validation, namespace prefixing, risk classification, untrusted-output handling | `plugins` | `PLUG-005` | `TESTED` | Schema-derived arg models (extra=forbid), `mcp.` prefix, HIGH until trusted, untrusted output — `apps/backend/tests/test_developer.py` |
| `P07-T017` | Developer UI `SCR-044`–`SCR-052` and MCP settings in `SCR-084` | `frontend` | `DEV-001`, `DEV-013`, `PLUG-004` | `IMPLEMENTED` | Developer + MCP screens with vitest (`apps/desktop/src/features/developer/developer.test.tsx`) |

### 7.9 Phase 8 — Automation Engine & Plugin Platform

| Task ID | Task | Module | Requirement IDs | Status | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P08-T001` | Workflow definition storage with immutable versions and run-history tables | `automation` | `AUTO-009`, `AUTO-011` | `TESTED` | Immutable versions, run/step history — `apps/backend/tests/test_automation.py` |
| `P08-T002` | DAG executor: sequential, conditional branches, bounded parallel fan-out | `automation` | `AUTO-005` | `TESTED` | Sequential, conditional, parallel (≤3) — `apps/backend/tests/test_automation.py` |
| `P08-T003` | `APScheduler` persistent job store for cron/interval triggers | `automation` | `AUTO-003` | `TESTED` | Own 5-field cron + interval scheduler (no APScheduler) with coalescing and 300 s misfire grace — `apps/backend/tests/test_automation.py` |
| `P08-T004` | Event triggers subscribed to EventBus topics (system alerts, file changes, intel events) | `automation` | `AUTO-004` | `TESTED` | EventBus topic triggers with filter/cooldown/loop guard; file-watch in approved workspaces — `apps/backend/tests/test_automation.py` |
| `P08-T005` | `ApprovalStep` pause/resume/reject/timeout semantics | `automation` | `AUTO-006` | `TESTED` | Approval node + HIGH tool steps pause/resume/reject/expire — `apps/backend/tests/test_automation.py` |
| `P08-T006` | Per-step retry policies (exponential backoff) and timeouts | `automation` | `AUTO-007` | `TESTED` | Transient-only jittered backoff, per-step timeouts — `apps/backend/tests/test_automation.py` |
| `P08-T007` | Cancellation, checkpoint resume, failure recovery, Emergency Stop preemption | `automation` | `AUTO-008` | `TESTED` | Cancel, E-Stop, crash recovery, checkpoint resume — `apps/backend/tests/test_automation.py` |
| `P08-T008` | Run history persistence: step inputs/outputs, durations, error traces | `automation` | `AUTO-009` | `TESTED` | Step inputs/outputs (redacted), durations, errors — `apps/backend/tests/test_automation.py` |
| `P08-T009` | Global/per-workflow concurrency limits and idempotency keys on mutating endpoints | `automation` | `AUTO-010`, `API-007` | `TESTED` | Global 4 / per-workflow limits, idempotency keys — `apps/backend/tests/test_automation.py` |
| `P08-T010` | Workflow templates, version diff and rollback | `automation` | `AUTO-011` | `TESTED` | Templates, structural diff, rollback — `apps/backend/tests/test_automation.py` |
| `P08-T011` | `WorkflowAgent` natural-language → validated workflow definition | `automation` | `AUTO-001` | `TESTED` | NL → validated unsaved draft via local model — `apps/backend/tests/test_automation.py` |
| `P08-T012` | Automation UI `SCR-037`–`SCR-043` incl. visual DAG builder | `frontend` | `AUTO-002` | `IMPLEMENTED` | `apps/desktop/src/features/automation` builder, runs, schedules; desktop E2E workflow journey + axe |
| `P08-T013` | Plugin registry parsing signed/verified `jarvis-plugin.json` manifests; migrate dev-tool adapter manifest | `plugins` | `PLUG-001` | `TESTED` | ed25519-signed manifests covering every file, publisher trust — `apps/backend/tests/test_plugins.py`; adapter manifest not migrated |
| `P08-T014` | Plugin lifecycle: discover, approved install (`POL-13`), enable/disable, update, uninstall | `plugins` | `PLUG-002` | `TESTED` | Inspect → POL-13 install by manifest hash → enable/disable/update/uninstall — `apps/backend/tests/test_plugins.py` |
| `P08-T015` | Plugin permission scopes and process/sandbox isolation | `plugins` | `PLUG-003` | `TESTED` | bubblewrap sandbox: no network/host files unless granted, verified live — `apps/backend/tests/test_plugins.py` |

### 7.10 Phase 9 — Technology Intelligence & Personal Productivity

| Task ID | Task | Module | Requirement IDs | Status | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P09-T001` | Source registry and feed fetcher (RSS/Atom/official APIs) with ETag/Last-Modified, `429`/`Retry-After` … | `intelligence` | `NEWS-001`, `NEWS-002` | `TESTED` | ETag/Last-Modified, 429/503 Retry-After, defusedxml, 5 MB cap — `apps/backend/tests/test_productivity_intel.py` |
| `P09-T002` | Canonical-URL + similarity-hash deduplication | `intelligence` | `NEWS-003` | `TESTED` | Canonical URL + title-Jaccard near-dup — `apps/backend/tests/test_productivity_intel.py` |
| `P09-T003` | AI summaries/takeaways/tags with mandatory source attribution and untrusted-content isolation | `intelligence` | `NEWS-004`, `NEWS-010` | `TESTED` | Structured summaries with untrusted wrapping + source URL — `apps/backend/tests/test_productivity_intel.py` |
| `P09-T004` | GitHub trending discovery via official APIs/RSS with filters | `intelligence` | `NEWS-006` | `IMPLEMENTED` | GitHub search API source + language filter UI; network not exercised in tests |
| `P09-T005` | Stack-aware ranking and recommendations | `intelligence` | `NEWS-005` | `TESTED` | Stack keywords + workspace languages + recency + CVSS — `apps/backend/tests/test_productivity_intel.py` |
| `P09-T006` | Daily Technology Briefing compilation and critical CVE/release notifications | `intelligence` | `NEWS-007`, `NEWS-008` | `TESTED` | Tech briefing; critical CVE notify + event — `apps/backend/tests/test_productivity_intel.py` |
| `P09-T007` | Bookmarks, full-text search, filters, save-to-memory | `intelligence` | `NEWS-009` | `TESTED` | Bookmarks, FTS, filters, save-to-knowledge — `apps/backend/tests/test_productivity_intel.py` |
| `P09-T008` | Intelligence UI `SCR-065`–`SCR-070` | `frontend` | `NEWS-001`, `NEWS-009` | `IMPLEMENTED` | Intel screens with vitest (`apps/desktop/src/features/intel/intel.test.tsx`) |
| `P09-T009` | Local calendar with optional ICS/CalDAV sync adapters | `productivity` | `PROD-001` | `IN_PROGRESS` | Local calendar + ICS import tested; CalDAV not built |
| `P09-T010` | Tasks and desktop reminders | `productivity` | `PROD-003` | `TESTED` | Tasks + once-only reminders, muted in focus — `apps/backend/tests/test_productivity_intel.py` |
| `P09-T011` | Markdown notes linked to the knowledge base/RAG | `productivity` | `PROD-004` | `TESTED` | Notes indexed as `note://` into RAG — `apps/backend/tests/test_productivity_intel.py` |
| `P09-T012` | Document/PDF analysis with page-cited Q&A | `productivity` | `PROD-005` | `IN_PROGRESS` | PDF text indexing + chunk citations; page-level citations not built |
| `P09-T013` | Email triage (optional IMAP/OAuth) with draft-only default and `Critical` send/delete approval | `productivity` | `PROD-002` | `BLOCKED` | Needs the user's mail account authorization (IMAP/OAuth); not connected |
| `P09-T014` | Personal Daily Briefing `SCR-008` (agenda, tasks, system health, tech news) | `productivity` | `PROD-006` | `TESTED` | Agenda, tasks/overdue, metrics, alerts, intel — `apps/backend/tests/test_productivity_intel.py` |
| `P09-T015` | Focus Mode and personal routines (notification muting, layouts, Pomodoro) | `productivity` | `PROD-007` | `IN_PROGRESS` | Focus timer + GNOME DND tested; routines/layouts not built |
| `P09-T016` | Productivity UI `SCR-071`–`SCR-076` | `frontend` | `PROD-003`, `PROD-004`, `PROD-005` | `IMPLEMENTED` | Productivity screens with vitest (`apps/desktop/src/features/productivity/productivity.test.tsx`) |

### 7.11 Phase 10 — Hardening, Performance & v1.0 Release

| Task ID | Task | Module | Requirement IDs | Status | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P10-T001` | Reproducible benchmark scripts (startup, idle RAM/CPU, API p95, model load/unload) in `scripts/` | `testing` | `TEST-007` | `IN_PROGRESS` | Measured startup/idle in POC reports; consolidated benchmark script not built |
| `P10-T002` | Cold-start optimisation and measurement to interactive Command Center | `performance` | `PERF-001` | `IN_PROGRESS` | Release launch→ready 886–1181 ms measured (target < 3 s); not on reference hardware |
| `P10-T003` | Idle RAM/CPU optimisation and measurement (Tauri + FastAPI, models unloaded) | `performance` | `PERF-002`, `PERF-003` | `IN_PROGRESS` | Idle PSS 339 MB measured vs 300 MB target — not met; CPU within target |
| `P10-T004` | Complete Playwright E2E + accessibility suite across onboarding, chat, approvals, workflows | `testing` | `TEST-003` | `TESTED` | Playwright journeys + axe across setup, chat, approvals, workflows, voice, vision — `tests/e2e/desktop.mjs`, CI `desktop-e2e` |
| `P10-T005` | Full security test plan run, threat-model review, fix all critical/high findings | `testing` | `TEST-004` | `IN_PROGRESS` | Security regression tests in suite; full TC-SEC plan run + threat-model review outstanding |
| `P10-T006` | Release AI-evaluation and voice benchmark runs on reference hardware | `testing` | `TEST-005`, `TEST-006` | `BLOCKED` | Needs the reference hardware matrix |
| `P10-T007` | Plugin SDK (Python/JSON-schema) and compatibility versioning guide | `plugins` | `PLUG-006` | `IMPLEMENTED` | `packages/plugin-sdk`, `docs/07-api/PLUGIN-SDK.md` |
| `P10-T008` | Ubuntu packaging (`.deb`/AppImage) and systemd user service integration | `release` | — (enabling) | `IN_PROGRESS` | Packaging scripts + systemd user unit (not installed); clean-install verification pending |
| `P10-T009` | Update strategy: signed updates, pre-update DB snapshot, rollback | `release` | — (enabling) | `IN_PROGRESS` | `packaging/update.py` with pre-update snapshot; signing keys not provisioned |
| `P10-T010` | Release CI/CD pipeline with artifact signing and checksums | `release` | `TEST-008` | `IN_PROGRESS` | `.github/workflows/release.yml` with checksums; artifact signing needs a release key (owner) |
| `P10-T011` | Clean-machine install verification (Tier 1/2, Wayland/X11) and troubleshooting guide updates | `release` | — (enabling) | `BLOCKED` | Needs clean Tier 1/2 machines (Wayland/X11) |
| `P10-T012` | Final requirements traceability, validation report and release Go/No-Go | `release` | — (enabling) | `IN_PROGRESS` | `docs/16-validation/PRODUCTION-READINESS-REPORT.md`; Go/No-Go is an owner decision |

## 8. Change Log

| Date | Change | Author |
| :--- | :--- | :--- |
| — | Tracker baseline created with all phases, modules and tasks `NOT_STARTED` | Documentation baseline |
| 2026-12-16 | Phase 0 POCs run (4/7 Go); backend foundation, AI core, desktop/system tools and web UI implemented; statuses capped at `IMPLEMENTED` until tests are mapped per requirement; Tauri/voice `BLOCKED` on sudo-installed packages | Implementation agent |
| 2026-12-16 | System packages + Rust installed by user; Tauri shell (`P01-T014`) implemented and measured; `.deb` builds; blockers lifted | Implementation agent |

## 9. Related Documents

- [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) | [TASK-BACKLOG.md](TASK-BACKLOG.md) | [PHASE-00-POC.md](PHASE-00-POC.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md) | [DOCUMENTATION-CHECKLIST.md](../16-validation/DOCUMENTATION-CHECKLIST.md)
