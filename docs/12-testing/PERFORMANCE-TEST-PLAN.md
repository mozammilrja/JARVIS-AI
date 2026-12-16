# Performance Test Plan — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define reproducible, hardware-specific benchmarks that verify JARVIS AI's performance targets (`PERF-001`–`PERF-010`, `TEST-007`):

| Target | Value | Requirement |
| :--- | :---: | :--- |
| Cold start to interactive Command Center | `< 3.0 s` | `PERF-001` |
| Idle memory (Tauri + FastAPI core, excluding AI models) | `< 300 MB` | `PERF-002` |
| Idle CPU (baseline 4-core/8-thread laptop) | `< 2%` | `PERF-003` |
| UI interaction latency | `< 100 ms` | `PERF-004` |
| Simple local REST round-trip (p95, no LLM) | `< 100 ms` | `PERF-005` |
| Wake-word detection latency | `< 500 ms` | `PERF-006` |

> [!IMPORTANT]
> These are **engineering design targets, not measurements**. No benchmark has been run because no code exists. Phase 0 produces the first feasibility numbers on prototype components; Phase 10 produces the release measurements. Results that miss a target are recorded honestly; targets are only changed via an explicit NFR revision.

## 2. Scope

- **In Scope:** Startup, idle resource usage, UI responsiveness, REST/WS latency, wake-word latency, model load/unload lifecycle, SQLite/RAG query latency, Emergency Stop latency, and long-running soak behavior (memory leaks, CPU creep).
- **Out of Scope:** LLM tokens-per-second (model/hardware bound; reported for information only), Ollama daemon memory (excluded from `PERF-002` by definition), cloud provider latency.

## 3. Dependencies

- [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) (`PERF-001`–`PERF-010`, `TEST-007`)
- [HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md) (tiers, idle memory budget §4.3)
- [SYSTEM-ARCHITECTURE.md](../02-architecture/SYSTEM-ARCHITECTURE.md) | [CONCURRENCY-MODEL.md](../02-architecture/CONCURRENCY-MODEL.md) | [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md)
- [INDEXING-STRATEGY.md](../06-database/INDEXING-STRATEGY.md) | [VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md)
- [EMERGENCY-STOP.md](../09-security/EMERGENCY-STOP.md) (`< 100 ms` target) | [VOICE-TEST-PLAN.md](VOICE-TEST-PLAN.md) (wake-word method)
- [PHASE-00-POC.md](../14-roadmap/PHASE-00-POC.md) | [TESTING-STRATEGY.md](TESTING-STRATEGY.md)

## 4. Reference Hardware & Environment

| Profile | Spec | Purpose |
| :--- | :--- | :--- |
| `BENCH-T1` | Tier 1: 4 cores / 8 threads, 8 GB RAM, integrated GPU, SATA/NVMe SSD, Ubuntu 24.04 GNOME 46 Wayland | **Normative** for `PERF-003` (NFR names a 4c/8t laptop) and worst-case `PERF-001`/`PERF-002` |
| `BENCH-T2` | Tier 2: 8 cores / 16 threads, 16–32 GB RAM, 8 GB VRAM NVIDIA, NVMe | Primary development/reference machine; AI/voice benchmarks |
| `BENCH-X11` | `BENCH-T1` or `BENCH-T2` booted into GNOME on X11 | Display-server parity checks |

**Environment controls for every run:** fresh user session, AC power (plus a separate battery run for `PERF-003`), `performance` power profile recorded, no other user apps open, Ollama daemon running but no model loaded unless the test says otherwise, network connected but cloud providers disabled, kernel/Mesa/NVIDIA/WebKitGTK/Tauri versions recorded. Each metric is the median of ≥ 10 runs with p95 and stdev reported.

## 5. Measurement Methodology

### 5.1 Cold Start (`PERF-001`)

- **Start mark:** `exec` of the launcher (`/usr/bin/jarvis-ai` or AppImage) captured by a wrapper using `CLOCK_MONOTONIC`.
- **End mark ("interactive"):** all of (a) Command Center (`SCR-007`) first contentful paint, (b) `GET /api/v1/ready` returns `200`, and (c) WebSocket `auth.ok` received. The frontend emits a `performance.mark("jarvis:interactive")` and reports it through a test-only IPC hook.
- **Cold vs warm:** *Cold* = after reboot (or page-cache drop performed by the benchmark harness on the bench machine, outside the app, never by JARVIS). *Warm* = second launch. `PERF-001` applies to cold; warm is reported.
- **Breakdown recorded:** Tauri init, WebKitGTK process spawn, Python interpreter start, FastAPI import/lifespan, SQLite open + migration check, `sqlite-vec` load, first route render.

### 5.2 Idle Memory (`PERF-002`)

- **Process set:** Tauri main process, all `WebKitWebProcess` / `WebKitNetworkProcess` / GPU children (one per window, including the orb window if open), and the Python sidecar with its worker children. **Excludes** `ollama` and any process hosting loaded models.
- **Metric:** Sum of **RSS** (as the NFR states) **and** sum of **PSS** from `/proc/<pid>/smaps_rollup`. RSS double-counts shared libraries across WebKit processes; PSS is the more accurate number and is reported alongside. Pass/fail uses RSS until the NFR is revised.
- **States measured:** (a) idle, main window visible, wake word **off**; (b) idle with continuous wake word **on** (`openWakeWord` + `Silero VAD` resident); (c) main window hidden to tray. Sampling after 5 min settle, for 10 min at 1 Hz; report median and max.

### 5.3 Idle CPU (`PERF-003`)

- Same process set as 5.2. `pidstat -u -h 1` (or `psutil` sampler at 1 Hz) for 10 min after 5 min settle; metric = mean total CPU of the process set as a percentage of **all logical CPUs**.
- Measured with wake word off and on, telemetry dashboard open and closed, and on battery. Wake word on is expected to be the dominant idle cost and must be reported separately.

### 5.4 UI Interaction Latency (`PERF-004`)

- Playwright drives the built Tauri/Vite app; latency = input event timestamp → next frame presenting the visual response (Event Timing API `duration` / `requestAnimationFrame` probe).
- Interactions: keypress in chat input, Command Palette open (`Ctrl+K`) and filtering 500 items, route switch between 10 primary screens, theme toggle, approval modal open. Pass = p95 `< 100 ms` on `BENCH-T1`.

### 5.5 REST / WebSocket Latency (`PERF-005`)

- `httpx` async load script against the running sidecar: `GET /api/v1/health`, list conversations (1,000 rows), get settings, list approvals. 1, 4, and 16 concurrent clients; 5,000 requests each. Pass = p95 `< 100 ms` at 4 clients.
- WS: event fan-out latency from backend emit → client receive for `chat.token` and `system.metrics.updated` while streaming.

### 5.6 Wake-Word Latency (`PERF-006`)

- Uses the PipeWire virtual-source hardware loop defined in [VOICE-TEST-PLAN.md](VOICE-TEST-PLAN.md) (`TC-VOICE-03`). Latency = labeled end of "Hey JARVIS" in injected audio → `voice.state=listening` WS event. Pass = p95 `< 500 ms` on `BENCH-T1` with the system otherwise idle, and reported under 80% CPU load from a background compile.

### 5.7 Model Lifecycle, Storage & Safety Latencies (`PERF-007`–`PERF-010`)

- **First-token latency** (`PERF-007`): prompt submit → first `chat.token` rendered, for warm and cold-loaded local models (informational, model-bound).
- **Model load/unload** (`PERF-008`): time to load/unload Faster Whisper, Piper/Kokoro, OCR, and Ollama models; verify RSS returns to within 10% of idle baseline after idle TTL expiry.
- **Bounded queues** (`PERF-009`): queue depths and thread counts sampled under load never exceed configured bounds.
- **SQLite/RAG** (`PERF-010`): hybrid search p95 at 10k and 100k chunks; incremental re-index of a 5,000-file workspace after 1% file change (only changed hashes re-embedded).
- **Emergency Stop:** trigger → global lockdown flag set and all tasks cancelled; target `< 100 ms` from [EMERGENCY-STOP.md](../09-security/EMERGENCY-STOP.md).

## 6. Test Case Matrix (`TC-PERF-01` – `TC-PERF-14`)

| Test Case ID | Metric | Environment | Pass Criteria | Mapped IDs |
| :--- | :--- | :--- | :--- | :--- |
| `TC-PERF-01` | Cold start | `BENCH-T1`, `BENCH-T2` | Median `< 3.0 s`, p95 reported, breakdown archived | `PERF-001`, `PERF-007`, `TEST-007` |
| `TC-PERF-02` | Warm start | `BENCH-T1` | Reported; regression `> 10%` vs. last release fails nightly | `PERF-001` |
| `TC-PERF-03` | Idle memory, wake word off | `BENCH-T1` | RSS sum `< 300 MB`; PSS reported | `PERF-002` |
| `TC-PERF-04` | Idle memory, wake word on | `BENCH-T1` | RSS sum `< 300 MB` (see risk `RISK-007`); PSS reported | `PERF-002`, `VOICE-003` |
| `TC-PERF-05` | Idle CPU | `BENCH-T1` AC + battery | Mean `< 2%` wake word off; wake-word-on value reported against same target | `PERF-003`, `PERF-009` |
| `TC-PERF-06` | UI interaction latency | `BENCH-T1` | p95 `< 100 ms` for all listed interactions | `PERF-004`, `UI-004`, `UI-012` |
| `TC-PERF-07` | REST p95 | `BENCH-T1` | p95 `< 100 ms` at 4 clients | `PERF-005`, `API-005` |
| `TC-PERF-08` | Wake-word latency | `BENCH-T1` | p95 `< 500 ms` idle; loaded result reported | `PERF-006`, `VOICE-001` |
| `TC-PERF-09` | First-token latency | `BENCH-T1`, `BENCH-T2` | Reported per model; streaming begins before full response | `PERF-007`, `AI-002` |
| `TC-PERF-10` | Model load/unload & TTL | `BENCH-T2` | Unload after TTL; RSS returns within 10% of idle | `PERF-008` |
| `TC-PERF-11` | Bounded concurrency under load | `BENCH-T1` | No queue/thread bound exceeded; health p95 `< 100 ms` during indexing | `PERF-009`, `SEC-009` |
| `TC-PERF-12` | Hybrid search & incremental indexing | `BENCH-T1` | Search p95 `< 200 ms` at 10k chunks (provisional); only changed files re-indexed | `PERF-010`, `MEMORY-008`, `MEMORY-009` |
| `TC-PERF-13` | Emergency Stop latency | `BENCH-T1` | Lockdown `< 100 ms` with healthy event loop | `SEC-011` |
| `TC-PERF-14` | 8-hour soak | `BENCH-T1` | Idle RSS growth `< 5%`; no CPU creep; no orphan processes | `PERF-002`, `PERF-003` |

## 7. Tooling & Execution Commands

```bash
# Startup & idle resource benchmarks (bench machine, built release artifact)
python3 apps/backend/benchmarks/startup.py --runs 10 --mode cold --report perf-startup.json
python3 apps/backend/benchmarks/idle_resources.py --settle 300 --duration 600 --wake-word off,on

# REST latency
python3 apps/backend/benchmarks/api_latency.py --clients 1,4,16 --requests 5000

# UI latency (Playwright performance project)
npx playwright test --project=perf

# Soak
python3 apps/backend/benchmarks/soak.py --hours 8
```

Benchmark scripts live in `apps/backend/benchmarks/` and emit JSON with full environment metadata; reports are archived per commit for nightly trend charts.

## 8. Exit Criteria

- **Phase 0 (technical POC):** Prototype measurements for Tauri + WebKitGTK shell RSS, Python sidecar import/start time, `openWakeWord`/`Silero VAD` idle CPU and RSS, and wake-word latency on `BENCH-T1`. If the summed prototype idle RSS already exceeds ~250 MB, raise a budget decision before Phase 1.
- **Phase 1 gate:** `TC-PERF-06`, `TC-PERF-07`, `TC-PERF-11` automated and passing (`PERF-004`, `PERF-005`, `PERF-009` are Phase 1 requirements).
- **Phase 3 gate:** `TC-PERF-08` passing (`PERF-006`).
- **Phase 10 release gate:** All `TC-PERF-*` executed on `BENCH-T1` and `BENCH-T2`; results published with environment metadata; any missed target is either fixed or the NFR is formally revised (`AC-PERF-01`).

## 9. Related Documents

- [TESTING-STRATEGY.md](TESTING-STRATEGY.md) | [VOICE-TEST-PLAN.md](VOICE-TEST-PLAN.md) | [E2E-TEST-PLAN.md](E2E-TEST-PLAN.md)
- [HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md) | [CI-CD.md](../13-deployment/CI-CD.md) | [SYSTEM-MONITORING.md](../04-desktop/SYSTEM-MONITORING.md)
- [RISK-REGISTER.md](../16-validation/RISK-REGISTER.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
