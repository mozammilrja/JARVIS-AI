# Phase 3 — Voice Intelligence — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)  
**Phase ID:** `PHASE-03` | **Nominal Duration:** 4 weeks | **Task Effort:** 30 engineer-days | **Exit Gate:** `GATE-P03`

---

## 1. Objective

Deliver the offline voice pipeline — wake word, VAD, streaming STT, TTS, barge-in, multilingual routing — with consent-first audio capture and always-visible microphone indicators, surfaced through the floating Voice Orb.

### 1.1 Goals

1. Hands-free `"Hey JARVIS"` (opt-in) and Push-to-Talk input (`VOICE-001`–`VOICE-004`, `PERF-006`).
2. Local STT/TTS with barge-in and follow-up turns (`VOICE-005`–`VOICE-009`).
3. Device management, audio processing, voices and speed (`VOICE-010`–`VOICE-013`).
4. EN/HI/Hinglish support and visible capture indicators (`VOICE-014`, `VOICE-015`, `SEC-013`, `UI-002`).
5. Voice benchmark suite with WAV fixtures (`TEST-006`).

## 2. Scope

### 2.1 In Scope

- `voice` backend domain with bounded thread/process pool for CPU-bound inference ([CONCURRENCY-MODEL.md](../02-architecture/CONCURRENCY-MODEL.md)).
- Voice Orb `SCR-087` and voice screens `SCR-019`–`SCR-024`.
- Push-to-Talk via in-app shortcut and UI button; system-wide shortcut registration arrives with `DESKTOP-013` (Phase 4).

### 2.2 Out of Scope

- Cloud STT/TTS providers (not in v1.0 scope).
- Speaker identification / voice biometrics.

## 3. Dependencies & Entry Criteria

| Dependency | Required State | Reference |
| :--- | :--- | :--- |
| **Phase 2 gate** | Streaming chat (`AI-002`) for spoken responses | [PHASE-02-AI-CORE.md](PHASE-02-AI-CORE.md) |
| **`POC-04`** | Measured wake/STT/TTS latency, chosen default models per tier | [PHASE-00-POC.md](PHASE-00-POC.md) |
| **Voice spec** | Pipeline states and audio routing | [VOICE-ENGINE.md](../03-ai/VOICE-ENGINE.md), [VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md) |

## 4. Requirements Covered

Requirements whose target phase is **Phase 3** in the requirement catalogs (19 total). Requirements from other phases touched by a task are listed in §4.2.

### 4.1 Owned Requirements

| Requirement | Description | Priority | Tasks |
| :--- | :--- | :---: | :--- |
| `VOICE-001` | Detect default "Hey JARVIS" wake word locally via `openWakeWord`. | P0 | `P03-T003` |
| `VOICE-002` | Support configuring custom wake word models and sensitivity thresholds. | P1 | `P03-T003` |
| `VOICE-003` | Support continuous wake-word listening strictly via explicit user opt-in toggle. | P0 | `P03-T004` |
| `VOICE-004` | Support Push-to-Talk activation via configurable global shortcut and UI button. | P0 | `P03-T005` |
| `VOICE-005` | Transcribe user speech locally using `Faster Whisper` with streaming/chunked capture. | P0 | `P03-T007` |
| `VOICE-006` | Synthesize natural spoken responses locally using `Piper` or `Kokoro` TTS engines. | P0 | `P03-T008` |
| `VOICE-007` | Support multi-turn hands-free conversational follow-up window after response completion. | P1 | `P03-T010` |
| `VOICE-008` | Support voice interruption (barge-in) that halts active TTS playback when user speech is detected. | P0 | `P03-T009` |
| `VOICE-009` | Detect speech boundaries accurately using `Silero VAD`. | P0 | `P03-T006` |
| `VOICE-010` | Apply PipeWire-compatible noise suppression and FFmpeg audio normalization/resampling. | P1 | `P03-T002` |
| `VOICE-011` | Allow selecting and hot-switching PipeWire input microphones and output speakers. | P0 | `P03-T001` |
| `VOICE-012` | Manage multiple TTS voice profiles (Piper/Kokoro voices, pitch/style metadata). | P1 | `P03-T008` |
| `VOICE-013` | Configure TTS playback speed (`0.75x`–`2.0x`) without pitch distortion. | P1 | `P03-T008` |
| `VOICE-014` | Support English, Hindi, and Hinglish speech recognition and appropriate voice output routing offline. | P0 | `P03-T011` |
| `VOICE-015` | Display persistent visible microphone active/listening/processing indicators whenever audio capture is open. | P0 | `P03-T004` |
| `SEC-013` | Strictly respect Wayland XDG Desktop Portal, X11, and PipeWire consent models; forbid hidden mic or screen recording. | P0 | `P03-T004` |
| `UI-002` | Render an always-available floating JARVIS Voice Orb overlay (`SCR-087`) with real-time audio waveform and state ring. | P0 | `P03-T012` |
| `PERF-006` | Target local wake-word detection latency under `500 ms` from end of trigger phrase to capture trigger. | P0 | `P03-T003` |
| `TEST-006` | Maintain voice pipeline benchmarks measuring wake-word FAR/FRR, Silero VAD segmentation, and Faster Whisper WER on EN/HI/Hinglish fixtures. | P1 | `P03-T013` |

### 4.2 Cross-Phase Requirements Touched

None.

## 5. Task Breakdown

Estimates are ideal engineer-days (`d`) for one engineer and exclude review latency. All statuses start at `NOT_STARTED`; live status is maintained only in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md).

| Task ID | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `P03-T001` | PipeWire audio I/O service: device enumeration, selection, hot-switch, disconnect handling | `voice` | `VOICE-011` | P0 | 2 d |
| `P03-T002` | FFmpeg resampling/normalisation and PipeWire-compatible noise suppression stage | `voice` | `VOICE-010` | P1 | 2 d |
| `P03-T003` | Wake word: default `"Hey JARVIS"` `openWakeWord` model, custom models, sensitivity thresholds | `voice` | `VOICE-001`, `VOICE-002`, `PERF-006` | P0 | 3 d |
| `P03-T004` | Continuous-listening opt-in toggle and persistent mic-state indicators (orb, tray, window) | `voice` | `VOICE-003`, `VOICE-015`, `SEC-013` | P0 | 2 d |
| `P03-T005` | Push-to-Talk activation (UI button + in-app shortcut; system-wide binding hook for Phase 4) | `voice` | `VOICE-004` | P0 | 1 d |
| `P03-T006` | `Silero VAD` speech-boundary segmentation | `voice` | `VOICE-009` | P0 | 2 d |
| `P03-T007` | `Faster Whisper` chunked/streaming transcription with partial transcripts over WS | `voice` | `VOICE-005` | P0 | 3 d |
| `P03-T008` | TTS engine: `Piper`/`Kokoro` synthesis, voice profiles, `0.75x`–`2.0x` speed without pitch shift | `voice` | `VOICE-006`, `VOICE-012`, `VOICE-013` | P0 | 3 d |
| `P03-T009` | Barge-in: VAD-triggered TTS halt and LLM stream cancellation | `voice` | `VOICE-008` | P0 | 2 d |
| `P03-T010` | Hands-free follow-up window after response completion | `voice` | `VOICE-007` | P1 | 1 d |
| `P03-T011` | Language detection and EN/HI/Hinglish STT/TTS routing | `voice` | `VOICE-014` | P0 | 2 d |
| `P03-T012` | Voice Orb `SCR-087` (waveform, state ring) and voice screens `SCR-019`–`SCR-024` | `frontend` | `UI-002` | P0 | 4 d |
| `P03-T013` | Voice test suite: WAV fixtures, wake-word FAR/FRR, VAD segmentation, WER on EN/HI/Hinglish | `testing` | `TEST-006` | P1 | 3 d |

## 6. Deliverables

1. End-to-end voice conversation (wake → STT → chat → TTS) fully offline.
2. Voice Orb overlay with live state and privacy indicators.
3. Voice benchmark report per hardware tier in [VOICE-TEST-PLAN.md](../12-testing/VOICE-TEST-PLAN.md) format.

## 7. Acceptance & Exit Gate (`GATE-P03`)

The phase exits only when **every** check below is satisfied and evidenced (CI run link, benchmark log, or signed checklist). Statuses follow the Definition of Done in [CLAUDE.md](../../CLAUDE.md) §8.

| Check | Criterion |
| :--- | :--- |
| `G03-01` | `AC-VOICE-01` – `AC-VOICE-03` pass on reference hardware (measured, not estimated). |
| `G03-02` | No audio capture possible without visible indicator; continuous listening disabled by default (`SEC-013`). |
| `G03-03` | `TEST-006` suite green with zero regression on safety controls ([TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md) Phase 3 gate). |
| `G03-04` | All Phase 3 tasks `VERIFIED` in the tracker. |

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| Wake word FAR too high in noisy rooms | Unwanted activations | Sensitivity tuning, Push-to-Talk default, require opt-in |
| Bluetooth HFP profile switch degrades audio | Poor STT quality | Document wired/USB recommendation ([HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md)) |
| STT CPU load starves event loop | UI latency spikes | Bounded process pool, back-pressure, model size per tier |

## 9. Related Documents

- [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) | [TASK-BACKLOG.md](TASK-BACKLOG.md) | [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) | Previous: [PHASE-02-AI-CORE.md](PHASE-02-AI-CORE.md) | Next: [PHASE-04-DESKTOP-SYSTEM.md](PHASE-04-DESKTOP-SYSTEM.md)
- [VOICE-ENGINE.md](../03-ai/VOICE-ENGINE.md) | [VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md) | [VOICE-TEST-PLAN.md](../12-testing/VOICE-TEST-PLAN.md) | [DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
