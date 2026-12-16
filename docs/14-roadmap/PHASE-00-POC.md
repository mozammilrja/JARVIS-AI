# Phase 0 — Technical Proof of Concept (POC) — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)  
**Phase ID:** `PHASE-00` | **Nominal Duration:** 2 weeks | **Task Effort:** 21 engineer-days | **Exit Gate:** `GATE-P00`

---

## 1. Objective

De-risk the architecture before any production code is written by empirically validating the platform assumptions that the specification marks as `requires Phase 0 verification`: Tauri 2/WebKitGTK window behaviour and XDG Desktop Portal capabilities on Ubuntu 24.04 GNOME 46 Wayland (and X11), `sqlite-vec` packaging inside Python 3.12+, and local voice/LLM latency on target hardware tiers.

### 1.1 Goals

1. Produce measured (not assumed) evidence for each POC gate `POC-01`–`POC-07` on Tier 1 and Tier 2 reference hardware ([HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md)).
2. Select a documented fallback for every POC that fails (e.g., solid-surface orb, NumPy `VectorStoreAdapter`, Push-to-Talk-only on Wayland without `GlobalShortcuts`).
3. Record baseline numbers that Phase 10 performance work is measured against (`PERF-001`–`PERF-008`).
4. Issue an explicit Go / Go-with-fallback / No-Go decision per POC before Phase 1 starts.

## 2. Scope

### 2.1 In Scope

- Throw-away spike code in a scratch branch/folder (`spikes/`), never merged into `apps/*`.
- `POC-01` Tauri 2 transparent floating orb window (`SCR-087`) + WebKitGTK DMA-BUF behaviour on Wayland/X11, sidecar spawn + per-boot token handshake.
- `POC-02` `sqlite-vec` loadable-extension availability in system Python 3.12 and `uv`/venv Python, WAL + FTS5 + `vec0` hybrid query.
- `POC-03` XDG Desktop Portal probes: `Screenshot`, `ScreenCast` + `RestoreToken`, `RemoteDesktop`, `GlobalShortcuts`; active-window/AT-SPI introspection limits.
- `POC-04` voice pipeline latency: `openWakeWord` + `Silero VAD` + `Faster Whisper` + `Piper`/`Kokoro` over PipeWire, EN/HI/Hinglish samples, barge-in stop time.
- `POC-05` Ollama local LLM time-to-first-token, tokens/s, tool-call JSON validity, and load/unload (`keep_alive`) timings.
- `POC-06` OS keyring (`libsecret`) access from Rust and Python, including locked/absent keyring behaviour.
- `POC-07` developer CLI capability snapshot (`claude`, `codex`, `agy`/`antigravity`, `cursor`, `code` `--help` probes) referenced as `Verify in Phase 0/7` in [05-developer](../05-developer/DEVELOPER-AGENT.md).

### 2.2 Out of Scope

- Production-quality code, UI polish, database migrations, or any requirement implementation (no requirement reaches `IMPLEMENTED` in Phase 0).
- Windows/macOS validation (deferred per [ADR-007](../15-decisions/ADR-007-CROSS-PLATFORM.md) and [CROSS-PLATFORM-STRATEGY.md](../04-desktop/CROSS-PLATFORM-STRATEGY.md)).
- Cloud provider integration (local-only per [ADR-001](../15-decisions/ADR-001-LOCAL-FIRST.md)).

## 3. Dependencies & Entry Criteria

| Dependency | Required State | Reference |
| :--- | :--- | :--- |
| **Reference hardware** | At least one Tier 1 (CPU-only, 8 GB) and one Tier 2 (8 GB VRAM) Ubuntu 24.04 machine with both GNOME Wayland and X11 sessions | [HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md) |
| **Toolchains** | Rust stable, Node.js 20+, Python 3.12+, `uv`, Ollama, FFmpeg, PipeWire | [LOCAL-DEVELOPMENT.md](../13-deployment/LOCAL-DEVELOPMENT.md) |
| **Architecture baseline** | ADR-001–ADR-007 accepted | [ADR Index](../15-decisions/README.md) |

## 4. Requirements Covered

Phase 0 **owns no requirements** and moves none to `IMPLEMENTED`. It produces evidence that de-risks the requirements below; their implementation and verification remain in the phase listed in [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) / [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md).

| Requirement | Description | Priority | Implemented In | Validated By |
| :--- | :--- | :---: | :---: | :--- |
| `UI-002` | Render an always-available floating JARVIS Voice Orb overlay (`SCR-087`) with real-time audio waveform and state ring. | P0 | [Phase 3](PHASE-03-VOICE.md) | `P00-T002` |
| `SEC-008` | Bind local backend HTTP/WS services exclusively to `127.0.0.1` and require per-boot cryptographic session authentication tokens. | P0 | [Phase 1](PHASE-01-FOUNDATION.md) | `P00-T003` |
| `PERF-001` | Target desktop cold startup time under `3.0 seconds` to interactive Command Center UI. | P0 | [Phase 10](PHASE-10-HARDENING-RELEASE.md) | `P00-T003` |
| `PERF-002` | Target idle memory footprint under `300 MB` RSS across Tauri + FastAPI core (excluding loaded AI models). | P0 | [Phase 10](PHASE-10-HARDENING-RELEASE.md) | `P00-T003` |
| `MEMORY-009` | Perform hybrid semantic (`sqlite-vec`) + keyword (FTS5) RAG search with source citations. | P0 | [Phase 5](PHASE-05-MEMORY-RAG.md) | `P00-T004` |
| `PERF-010` | Configure SQLite WAL mode, targeted B-tree/FTS5/vec0 indexes, and incremental file-hash document indexing. | P0 | [Phase 5](PHASE-05-MEMORY-RAG.md) | `P00-T004` |
| `DESKTOP-006` | Capture desktop/window/region screenshots via XDG Desktop Portal (Wayland) or native X11 adapter. | P0 | [Phase 4](PHASE-04-DESKTOP-SYSTEM.md) | `P00-T005` |
| `DESKTOP-013` | Register global keyboard shortcuts (Push-to-Talk, Command Palette, Emergency Stop) respecting Wayland GlobalShortcuts portal / X11 grabs. | P0 | [Phase 4](PHASE-04-DESKTOP-SYSTEM.md) | `P00-T005` |
| `VISION-009` | Execute permission-based GUI automation (click/type) only via authorized Wayland RemoteDesktop portal / X11 + per-step approval. | P1 | [Phase 6](PHASE-06-VISION.md) | `P00-T005` |
| `VISION-004` | Detect active application metadata (window title/app ID via permitted D-Bus/AT-SPI/X11 interfaces). | P1 | [Phase 6](PHASE-06-VISION.md) | `P00-T006` |
| `VISION-010` | Enforce a configurable sensitive application exclusion list (password managers, banking, private tabs) that blocks capture & vision inference. | P0 | [Phase 6](PHASE-06-VISION.md) | `P00-T006` |
| `VOICE-001` | Detect default "Hey JARVIS" wake word locally via `openWakeWord`. | P0 | [Phase 3](PHASE-03-VOICE.md) | `P00-T007` |
| `VOICE-009` | Detect speech boundaries accurately using `Silero VAD`. | P0 | [Phase 3](PHASE-03-VOICE.md) | `P00-T007` |
| `PERF-006` | Target local wake-word detection latency under `500 ms` from end of trigger phrase to capture trigger. | P0 | [Phase 3](PHASE-03-VOICE.md) | `P00-T007` |
| `VOICE-005` | Transcribe user speech locally using `Faster Whisper` with streaming/chunked capture. | P0 | [Phase 3](PHASE-03-VOICE.md) | `P00-T008` |
| `VOICE-006` | Synthesize natural spoken responses locally using `Piper` or `Kokoro` TTS engines. | P0 | [Phase 3](PHASE-03-VOICE.md) | `P00-T008` |
| `VOICE-008` | Support voice interruption (barge-in) that halts active TTS playback when user speech is detected. | P0 | [Phase 3](PHASE-03-VOICE.md) | `P00-T008` |
| `VOICE-014` | Support English, Hindi, and Hinglish speech recognition and appropriate voice output routing offline. | P0 | [Phase 3](PHASE-03-VOICE.md) | `P00-T008` |
| `AI-006` | Support local providers (Ollama: Qwen, Llama, embeddings, vision) and optional cloud providers (OpenAI, Anthropic, Gemini) behind a uniform adapter interface. | P0 | [Phase 2](PHASE-02-AI-CORE.md) | `P00-T009` |
| `AI-011` | Support JSON-schema-validated structured responses for internal agents and UI cards. | P0 | [Phase 2](PHASE-02-AI-CORE.md) | `P00-T009` |
| `AI-015` | Operate core chat, tool calling, and memory workflows completely offline using local Ollama models. | P0 | [Phase 2](PHASE-02-AI-CORE.md) | `P00-T009` |
| `PERF-008` | Load LLM, vision, STT, and TTS models on demand and automatically unload them after configurable idle TTL. | P0 | [Phase 2](PHASE-02-AI-CORE.md) | `P00-T009` |
| `SEC-006` | Store all API keys, OAuth tokens, and session secrets in the OS keyring (`libsecret`/`SecretStorage`) and redact secrets from all logs. | P0 | [Phase 1](PHASE-01-FOUNDATION.md) | `P00-T010` |
| `DEV-012` | Implement a provider-independent `DevToolAdapter` interface with runtime capability detection (`detect_capabilities`). | P0 | [Phase 7](PHASE-07-DEVELOPER-MCP.md) | `P00-T011` |
| `DEV-013` | Provide documented adapters for Claude Code, Cursor, Codex CLI, Antigravity, and VS Code with explicit fallbacks when no official automation API exists. | P1 | [Phase 7](PHASE-07-DEVELOPER-MCP.md) | `P00-T011` |

## 5. Task Breakdown

Estimates are ideal engineer-days (`d`) for one engineer and exclude review latency. All statuses start at `NOT_STARTED`; live status is maintained only in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md).

| Task ID | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `P00-T001` | Provision reference hardware matrix (Tier 1 CPU-only, Tier 2 GPU) with GNOME 46 Wayland + X11 sessions; record CPU/RAM/GPU/driver/portal versions | `poc` | — (enabling) | P0 | 1 d |
| `P00-T002` | `POC-01a` Tauri 2 transparent, frameless, always-on-top orb window on Wayland & X11; test NVIDIA `WEBKIT_DISABLE_DMABUF_RENDERER=1` fallback | `poc` | `UI-002` | P0 | 2 d |
| `P00-T003` | `POC-01b` Tauri spawns a minimal FastAPI sidecar on a random `127.0.0.1` port with per-boot token and `/api/v1/ready` handshake; measure cold start and idle RSS | `poc` | `SEC-008`, `PERF-001`, `PERF-002` | P0 | 2 d |
| `P00-T004` | `POC-02` Load `sqlite-vec` in system and `uv` Python 3.12; run WAL + FTS5 + `vec0` hybrid query on 10k/100k vectors; benchmark NumPy cosine fallback | `poc` | `MEMORY-009`, `PERF-010` | P0 | 1.5 d |
| `P00-T005` | `POC-03a` Probe `xdg-desktop-portal-gnome`: `Screenshot`, `ScreenCast` + `RestoreToken`, `RemoteDesktop`, `GlobalShortcuts`; compare X11 equivalents | `poc` | `DESKTOP-006`, `DESKTOP-013`, `VISION-009` | P0 | 3 d |
| `P00-T006` | `POC-03b` Assess active-window metadata and AT-SPI2 tree access on Wayland vs X11 (feeds `AppExclusionGuard` fail-safe design) | `poc` | `VISION-004`, `VISION-010` | P0 | 1.5 d |
| `P00-T007` | `POC-04a` `openWakeWord` + `Silero VAD` on PipeWire capture; measure wake latency, idle CPU, false accepts over a 1-hour ambient sample | `poc` | `VOICE-001`, `VOICE-009`, `PERF-006` | P0 | 2 d |
| `P00-T008` | `POC-04b` `Faster Whisper` (`tiny`/`base`/`small`, `int8`) latency + EN/HI/Hinglish sample WER; `Piper` (`en_US`, `hi_IN`) and `Kokoro` synthesis latency; barge-in stop time | `poc` | `VOICE-005`, `VOICE-006`, `VOICE-008`, `VOICE-014` | P0 | 3 d |
| `P00-T009` | `POC-05` Ollama `qwen2.5:3b`/`7b`, `llama3.1:8b`: time-to-first-token, tokens/s, tool-call JSON validity rate, model load/unload (`keep_alive=0`) timings | `poc` | `AI-006`, `AI-011`, `AI-015`, `PERF-008` | P0 | 2 d |
| `P00-T010` | `POC-06` `libsecret` keyring read/write from Rust (Tauri command) and Python (`SecretStorage`); locked/absent keyring behaviour | `poc` | `SEC-006` | P0 | 1 d |
| `P00-T011` | `POC-07` Snapshot developer CLI capability probes (`claude`, `codex`, `agy`/`antigravity`, `cursor`, `code` `--help`/`--version`) | `poc` | `DEV-012`, `DEV-013` | P1 | 1 d |
| `P00-T012` | Compile POC findings: per-gate Go / Go-with-fallback / No-Go, measured values, chosen fallbacks; raise risk updates for [RISK-REGISTER.md](../16-validation/RISK-REGISTER.md) | `poc` | — (enabling) | P0 | 1 d |

### 5.1 POC Execution Flow

```mermaid
flowchart LR
    HW["P00-T001\nReference hardware"] --> P1["POC-01\nTauri orb + sidecar"]
    HW --> P2["POC-02\nsqlite-vec"]
    HW --> P3["POC-03\nWayland portals"]
    HW --> P4["POC-04\nVoice latency"]
    HW --> P5["POC-05\nOllama latency"]
    HW --> P6["POC-06\nKeyring"]
    HW --> P7["POC-07\nDev CLI probes"]
    P1 & P2 & P3 & P4 & P5 & P6 & P7 --> R["P00-T012\nFindings + Go/No-Go"]
    R -->|"GATE-P00 passed"| Next(["Phase 1 Foundation"])
    R -->|"FAIL without fallback"| ADR(["Revise ADR / spec"])
```

## 6. Deliverables

1. Completed POC Results table (§7.2 of this document) with measured values, hardware tier, session type, and date for every gate.
2. Spike repositories/branches archived with reproduction instructions (not merged into `apps/*`).
3. Fallback decisions recorded for each failed or partial gate and proposed spec change requests for affected docs (ADR-002, ADR-003, ADR-007, WAYLAND-INTEGRATION, VECTOR-SEARCH).
4. Baseline benchmark numbers handed to [PERFORMANCE-TEST-PLAN.md](../12-testing/PERFORMANCE-TEST-PLAN.md).

## 7. Acceptance & Exit Gate (`GATE-P00`)

The phase exits only when **every** check below is satisfied and evidenced (CI run link, benchmark log, or signed checklist). Statuses follow the Definition of Done in [CLAUDE.md](../../CLAUDE.md) §8.

| Check | Criterion |
| :--- | :--- |
| `G00-01` | Every POC (`POC-01`–`POC-07`) has a recorded outcome of `PASS`, `PASS_WITH_FALLBACK`, or `FAIL` backed by measured data — no estimated values. |
| `G00-02` | `POC-01`, `POC-02`, `POC-03`, `POC-06` are `PASS` or `PASS_WITH_FALLBACK` (these block Phase 1 scaffolding decisions). |
| `G00-03` | `POC-04` and `POC-05` have recorded latencies per hardware tier; any target miss (`PERF-006` `< 500 ms` wake, `< 200 ms` barge-in per `AC-VOICE-02`) has a documented mitigation (smaller model, GPU tier recommendation, Push-to-Talk default). |
| `G00-04` | Risk register entries created/updated for every `FAIL` or `PASS_WITH_FALLBACK` outcome. |
| `G00-05` | Project owner sign-off recorded in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) (Phase 0 → `VERIFIED`). |

### 7.1 POC Gate Definitions

| POC ID | Question Answered | Pass Threshold (Design Target) | Fallback if Failed | Referenced In |
| :--- | :--- | :--- | :--- | :--- |
| `POC-01` | Does a Tauri 2 transparent orb + sidecar boot work on GNOME 46 Wayland and X11? | Orb renders without artifacts; sidecar `/ready` within cold-start budget (`< 3.0 s` target) | Solid-surface orb; `WEBKIT_DISABLE_DMABUF_RENDERER=1` | [ADR-002](../15-decisions/ADR-002-TAURI.md), [VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md), [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) |
| `POC-02` | Can Python 3.12 load `sqlite-vec` reliably? | Extension loads in system + `uv` Python; hybrid query works | NumPy cosine `VectorStoreAdapter` (`< 10k` vectors) | [ADR-003](../15-decisions/ADR-003-SQLITE.md), [VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md) |
| `POC-03` | Which XDG portals work on Ubuntu 24.04 GNOME 46? | Capability matrix recorded for `Screenshot`, `ScreenCast`/`RestoreToken`, `RemoteDesktop`, `GlobalShortcuts`, AT-SPI | Capability flags + degraded UI paths | [ADR-007](../15-decisions/ADR-007-CROSS-PLATFORM.md), [WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md), [COMPUTER-CONTROL.md](../04-desktop/COMPUTER-CONTROL.md) |
| `POC-04` | Is the offline voice pipeline fast enough? | Wake `< 500 ms` (`PERF-006`), barge-in stop `< 200 ms` (`AC-VOICE-02`) | Smaller STT, Push-to-Talk default, Tier 2 recommendation | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) |
| `POC-05` | Is local LLM latency/tool-call validity acceptable per tier? | TTFT and tool-JSON validity recorded per model/tier | `qwen2.5:3b` on Tier 1; consent-gated cloud | [ADR-004](../15-decisions/ADR-004-HYBRID-AI.md), [HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md) |
| `POC-06` | Is `libsecret` usable from Rust and Python? | Read/write works; locked keyring prompts cleanly | Block cloud features until keyring available | [SECRET-MANAGEMENT.md](../09-security/SECRET-MANAGEMENT.md) |
| `POC-07` | Which developer CLI capabilities actually exist? | `--help` snapshots captured per installed tool | `fallback_only` adapter mode | [DEVELOPER-AGENT.md](../05-developer/DEVELOPER-AGENT.md) |

### 7.2 POC Results (measured; see [PHASE-00-REPORT](../16-validation/phase-reports/PHASE-00-REPORT.md))

| POC ID | Hardware Tier | Session | Measured Result | Outcome | Date | Evidence |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `POC-01` | Tier 2 | Wayland | Backend half: `/ready` in 0.49 s, RSS 87.2 MB; Tauri not built | `BLOCKED` | 2026-12-16 | [PHASE-00-REPORT](../16-validation/phase-reports/PHASE-00-REPORT.md) §5 |
| `POC-02` | Tier 2 | Wayland | 100k vectors hybrid p50 71.8 ms (10k: 7.5 ms); Hindi FTS OK; WAL | Go | 2026-12-16 | `.jarvis/poc/poc02.json` |
| `POC-03` | Tier 2 | Wayland | Screenshot v2, ScreenCast v5, RemoteDesktop v2, GlobalShortcuts v1; AT-SPI bus present; Shell.Eval denied | Go-with-fallback | 2026-12-16 | `.jarvis/poc/poc03-portals.txt` |
| `POC-04` | — | — | Voice stack + `ffmpeg` not installed | `BLOCKED` | — | — |
| `POC-05` | Tier 2 (Vulkan, 4 GB) | Wayland | `qwen2.5:3b` TTFT 137 ms, 30 tok/s, tool JSON 5/5; `1.5b` 219 ms, 56.5 tok/s, 5/5 | Go | 2026-12-16 | `.jarvis/poc/poc05.json` |
| `POC-06` | Tier 2 | Wayland | Python SecretStorage round trip 20.8 ms; Rust not built | Go (Python) / `BLOCKED` (Rust) | 2026-12-16 | `.jarvis/poc/poc06-keyring.txt` |
| `POC-07` | Tier 2 | Wayland | claude, codex, cursor, code, antigravity, agy, git, docker snapshots | Go | 2026-12-16 | `.jarvis/poc/poc07-devcli.txt` |

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| WebKitGTK transparency artifacts or blank window on NVIDIA Wayland | Orb (`SCR-087`) cannot be transparent | Solid `#0E1522` pill surface fallback ([VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md)); DMA-BUF env flag |
| `GlobalShortcuts` portal unavailable on GNOME 46 | No system-wide Push-to-Talk / E-Stop hotkey on Wayland | Tray + in-app shortcuts + persistent UI E-Stop; document GNOME custom shortcut calling a local CLI hook |
| `enable_load_extension` disabled in a Python build | `sqlite-vec` cannot load | Ship `uv`-managed Python with extension support; NumPy fallback for `< 10k` vectors ([ADR-003](../15-decisions/ADR-003-SQLITE.md)) |
| Tier 1 CPU-only latency too high for STT/LLM | Voice UX misses targets | Default to `whisper tiny` + `qwen2.5:3b`, Push-to-Talk default, recommend Tier 2 |
| Hindi/Hinglish TTS quality insufficient | `VOICE-014` partially met | Piper `hi_IN` for Hindi, English voice for Hinglish code-switched output; flag in [GAP-ANALYSIS.md](../16-validation/GAP-ANALYSIS.md) |

## 9. Related Documents

- [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) | [TASK-BACKLOG.md](TASK-BACKLOG.md) | [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) | Next: [PHASE-01-FOUNDATION.md](PHASE-01-FOUNDATION.md)
- [WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md) | [X11-INTEGRATION.md](../04-desktop/X11-INTEGRATION.md) | [VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md) | [VOICE-ENGINE.md](../03-ai/VOICE-ENGINE.md) | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) | [PERFORMANCE-TEST-PLAN.md](../12-testing/PERFORMANCE-TEST-PLAN.md) | [RISK-REGISTER.md](../16-validation/RISK-REGISTER.md)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
