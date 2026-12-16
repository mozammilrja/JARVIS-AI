# Implementation Roadmap — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)  
**Target Platform:** Ubuntu 24.04 LTS (GNOME, Wayland/X11) | **Phases:** 0–10 | **Tasks:** 167 | **Total Task Effort:** 388 engineer-days

---

## 1. Objective

Define the phased delivery plan that takes JARVIS AI from an approved documentation baseline (implementation `NOT_STARTED`) to a validated v1.0 release. Each phase owns the requirements whose **Phase** column in [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) and [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) names it, has an explicit exit gate, and must not start dependent work before its prerequisites pass their gates.

## 2. Scope

- **In Scope:** Phase sequencing, dependencies, exit gates, requirement ownership per phase, and links to per-phase plans, the [TASK-BACKLOG.md](TASK-BACKLOG.md) and the [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md).
- **Out of Scope:** Calendar commitments (durations are nominal, single-team estimates), staffing plans, and post-v1.0 platforms (Windows/macOS per [CROSS-PLATFORM-STRATEGY.md](../04-desktop/CROSS-PLATFORM-STRATEGY.md)).

## 3. Phase Overview

| Phase | Plan Document | Focus | Owned Reqs | Tasks | Effort | Nominal Weeks | Depends On | Exit Gate |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- | :--- |
| **0** | [PHASE-00-POC.md](PHASE-00-POC.md) | Technical Proof of Concept (POC) | 0 | 12 | 21 d | 2 | — | `GATE-P00` |
| **1** | [PHASE-01-FOUNDATION.md](PHASE-01-FOUNDATION.md) | Foundation, Security Core & Desktop Shell | 35 | 22 | 53 d | 5 | P0 | `GATE-P01` |
| **2** | [PHASE-02-AI-CORE.md](PHASE-02-AI-CORE.md) | AI Conversation Engine | 19 | 15 | 38 d | 4 | P1 | `GATE-P02` |
| **3** | [PHASE-03-VOICE.md](PHASE-03-VOICE.md) | Voice Intelligence | 19 | 13 | 30 d | 4 | P2 | `GATE-P03` |
| **4** | [PHASE-04-DESKTOP-SYSTEM.md](PHASE-04-DESKTOP-SYSTEM.md) | Desktop Control & System Monitoring | 23 | 19 | 43 d | 5 | P1, P2 | `GATE-P04` |
| **5** | [PHASE-05-MEMORY-RAG.md](PHASE-05-MEMORY-RAG.md) | Personal Memory & RAG | 17 | 15 | 34.5 d | 4 | P2 | `GATE-P05` |
| **6** | [PHASE-06-VISION.md](PHASE-06-VISION.md) | Vision Intelligence | 11 | 11 | 25.5 d | 3 | P4, P5 | `GATE-P06` |
| **7** | [PHASE-07-DEVELOPER-MCP.md](PHASE-07-DEVELOPER-MCP.md) | Developer Intelligence & MCP Client | 16 | 17 | 40 d | 5 | P4, P5 | `GATE-P07` |
| **8** | [PHASE-08-AUTOMATION-PLUGINS.md](PHASE-08-AUTOMATION-PLUGINS.md) | Automation Engine & Plugin Platform | 15 | 15 | 36 d | 5 | P2, P4, P7 | `GATE-P08` |
| **9** | [PHASE-09-INTELLIGENCE-PRODUCTIVITY.md](PHASE-09-INTELLIGENCE-PRODUCTIVITY.md) | Technology Intelligence & Personal Productivity | 17 | 16 | 36 d | 5 | P5, P8 | `GATE-P09` |
| **10** | [PHASE-10-HARDENING-RELEASE.md](PHASE-10-HARDENING-RELEASE.md) | Hardening, Performance & v1.0 Release | 6 | 12 | 31 d | 4 | P1, P2, P3, P4, P5, P6, P7, P8, P9 | `GATE-P10` |
| | **Total** | | **178** | **167** | **388 d** | **46** (sequential) | | |

## 4. Phase Dependency Graph

Edges are **hard** gate dependencies: a phase may not start until every predecessor has passed its exit gate. Phases 3 and 4 may run in parallel once Phase 2 passes; Phases 5 and 4 may also overlap.

```mermaid
flowchart LR
    P0["Phase 0\nPOC"]
    P1["Phase 1\nFOUNDATION"]
    P2["Phase 2\nAI-CORE"]
    P3["Phase 3\nVOICE"]
    P4["Phase 4\nDESKTOP-SYSTEM"]
    P5["Phase 5\nMEMORY-RAG"]
    P6["Phase 6\nVISION"]
    P7["Phase 7\nDEVELOPER-MCP"]
    P8["Phase 8\nAUTOMATION-PLUGINS"]
    P9["Phase 9\nINTELLIGENCE-PRODUCTIVITY"]
    P10["Phase 10\nHARDENING-RELEASE"]
    P0 --> P1
    P1 --> P2
    P2 --> P3
    P1 --> P4
    P2 --> P4
    P2 --> P5
    P4 --> P6
    P5 --> P6
    P4 --> P7
    P5 --> P7
    P2 --> P8
    P4 --> P8
    P7 --> P8
    P5 --> P9
    P8 --> P9
    P3 --> P10
    P6 --> P10
    P9 --> P10
```

*Phase 10 depends on all of Phases 1–9; only its direct leaf predecessors are drawn.*

## 5. Nominal Timeline

Durations are nominal planning weeks for one small team, shown relative to an unspecified start (week 0). They are **not** commitments; re-baseline after the Phase 0 gate using measured velocity.

```mermaid
gantt
    title JARVIS AI v1.0 Nominal Roadmap (relative weeks)
    dateFormat  YYYY-MM-DD
    axisFormat  W%W
    section Validate
    P0 Technical POC            :p0, 2000-01-03, 2w
    section Platform
    P1 Foundation & Security    :p1, after p0, 5w
    P2 AI Conversation Engine   :p2, after p1, 4w
    section Capabilities
    P3 Voice Intelligence       :p3, after p2, 4w
    P4 Desktop & System         :p4, after p2, 5w
    P5 Memory & RAG             :p5, after p3, 4w
    P6 Vision Intelligence      :p6, after p5, 3w
    P7 Developer & MCP          :p7, after p5, 5w
    section Orchestration
    P8 Automation & Plugins     :p8, after p7, 5w
    P9 Intelligence & Productivity :p9, after p8, 5w
    section Release
    P10 Hardening & Release     :p10, after p9, 4w
```

*The `2000-01-03` anchor is a placeholder required by Mermaid `gantt` syntax; read the axis as relative weeks only.*

## 6. Phase Summaries & Exit Gates

### 6.1 Phase 0 — Technical Proof of Concept (POC)

- **Plan:** [PHASE-00-POC.md](PHASE-00-POC.md)
- **Goal:** De-risk the architecture before any production code is written by empirically validating the platform assumptions that the specification marks as `requires Phase 0 verification`: Tauri 2/WebKitGTK window behaviour and XDG Desktop Portal capabilities on Ubuntu 24.04 GNOME 46 Wayland (and X11), `sqlite-vec` packaging inside Python 3.12+, and local voice/LLM latency on target hardware tiers.
- **Owned Requirements:** none (validation only; de-risks `UI-002`, `SEC-006`, `SEC-008`, `MEMORY-009`, `DESKTOP-006`, `DESKTOP-013`, `VISION-004`, `VISION-009`, `VISION-010`, `VOICE-*`, `AI-006`, `AI-011`, `AI-015`, `DEV-012`, `DEV-013`, `PERF-*`).
- **Depends On:** —
- **Exit Gate `GATE-P00`:**
  - Every POC (`POC-01`–`POC-07`) has a recorded outcome of `PASS`, `PASS_WITH_FALLBACK`, or `FAIL` backed by measured data — no estimated values.
  - `POC-01`, `POC-02`, `POC-03`, `POC-06` are `PASS` or `PASS_WITH_FALLBACK` (these block Phase 1 scaffolding decisions).
  - `POC-04` and `POC-05` have recorded latencies per hardware tier; any target miss (`PERF-006` `< 500 ms` wake, `< 200 ms` barge-in per `AC-VOICE-02`) has a documented mitigation (smaller model, GPU tier recommendation, Push-to-Talk default).
  - Risk register entries created/updated for every `FAIL` or `PASS_WITH_FALLBACK` outcome.
  - Project owner sign-off recorded in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) (Phase 0 → `VERIFIED`).

### 6.2 Phase 1 — Foundation, Security Core & Desktop Shell

- **Plan:** [PHASE-01-FOUNDATION.md](PHASE-01-FOUNDATION.md)
- **Goal:** Scaffold the Turborepo monorepo and deliver the security-first platform every later phase builds on: the authenticated localhost FastAPI core, Tauri 2 shell with sidecar supervision, typed `ToolRegistry`, `ApprovalEngine`, `PathGuard`, audit log, keyring bridge, Emergency Stop, the React design-system shell with onboarding, and CI quality gates.
- **Owned Requirements (35):** `SEC-001`–`SEC-006`, `SEC-008`, `SEC-009`, `SEC-011`, `SEC-012`, `SEC-015`, `API-001`–`API-006`, `API-008`, `UI-001`, `UI-004`–`UI-012`, `PERF-004`, `PERF-005`, `PERF-009`, `TEST-001`, `TEST-002`, `TEST-004`, `TEST-008`
- **Depends On:** [Phase 0](PHASE-00-POC.md)
- **Exit Gate `GATE-P01`:**
  - `AC-SEC-01` and `AC-SEC-02` pass in CI ([ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md)).
  - Testing Strategy Phase 1 Gate met: `TEST-001`, `TEST-002`, `TEST-004`, `TEST-008` passing with `>= 80%` core coverage ([TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md)).
  - Every REST/WS route in scope validates against `OPENAPI.yaml`; error envelopes match [API-ERROR-CATALOG.md](../07-api/API-ERROR-CATALOG.md).
  - Emergency Stop cancels a long-running dummy tool and a dummy workflow within one event-loop tick (measured in test).
  - All Phase 1 tasks `VERIFIED` in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md).

### 6.3 Phase 2 — AI Conversation Engine

- **Plan:** [PHASE-02-AI-CORE.md](PHASE-02-AI-CORE.md)
- **Goal:** Deliver the hybrid local-first conversation engine: provider adapters (Ollama first, consent-gated cloud), model registry and fallback, streaming chat with cancellation, context/token management, structured outputs, and tool calling routed exclusively through `ToolRegistry` + `ApprovalEngine`, with prompt-injection isolation.
- **Owned Requirements (19):** `AI-001`–`AI-004`, `AI-006`–`AI-016`, `SEC-007`, `SEC-010`, `PERF-007`, `PERF-008`
- **Depends On:** [Phase 1](PHASE-01-FOUNDATION.md)
- **Exit Gate `GATE-P02`:**
  - `AC-AI-01` – `AC-AI-04` pass ([ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md)).
  - Network-disabled run completes chat, model fallback and a Low-tier tool call (`AI-015`).
  - Prompt-injection fixtures cannot trigger unapproved tools (`SEC-007`, [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md)).
  - Cancellation stops token emission and provider request within the latency recorded in [AI-EVALUATION-PLAN.md](../12-testing/AI-EVALUATION-PLAN.md).
  - All Phase 2 tasks `VERIFIED` in the tracker.

### 6.4 Phase 3 — Voice Intelligence

- **Plan:** [PHASE-03-VOICE.md](PHASE-03-VOICE.md)
- **Goal:** Deliver the offline voice pipeline — wake word, VAD, streaming STT, TTS, barge-in, multilingual routing — with consent-first audio capture and always-visible microphone indicators, surfaced through the floating Voice Orb.
- **Owned Requirements (19):** `VOICE-001`–`VOICE-015`, `SEC-013`, `UI-002`, `PERF-006`, `TEST-006`
- **Depends On:** [Phase 2](PHASE-02-AI-CORE.md)
- **Exit Gate `GATE-P03`:**
  - `AC-VOICE-01` – `AC-VOICE-03` pass on reference hardware (measured, not estimated).
  - No audio capture possible without visible indicator; continuous listening disabled by default (`SEC-013`).
  - `TEST-006` suite green with zero regression on safety controls ([TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md) Phase 3 gate).
  - All Phase 3 tasks `VERIFIED` in the tracker.

### 6.5 Phase 4 — Desktop Control & System Monitoring

- **Plan:** [PHASE-04-DESKTOP-SYSTEM.md](PHASE-04-DESKTOP-SYSTEM.md)
- **Goal:** Deliver permission-gated desktop control through the capability-driven `PlatformDesktopAdapter` (Wayland portals primary, X11 fallback), plus local system telemetry, alerts and safe remediation — including system-wide shortcuts and the tray.
- **Owned Requirements (23):** `DESKTOP-001`–`DESKTOP-014`, `SYSTEM-001`–`SYSTEM-008`, `UI-003`
- **Depends On:** [Phase 1](PHASE-01-FOUNDATION.md), [Phase 2](PHASE-02-AI-CORE.md)
- **Exit Gate `GATE-P04`:**
  - `AC-DESKTOP-01` – `AC-DESKTOP-03` and `AC-SYSTEM-01` pass ([ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md)).
  - Emergency Stop reachable system-wide on both session types (or documented portal fallback accepted at gate review).
  - Idle telemetry collector CPU measured and recorded against `< 2%` target.
  - All Phase 4 tasks `VERIFIED` in the tracker.

### 6.6 Phase 5 — Personal Memory & RAG

- **Plan:** [PHASE-05-MEMORY-RAG.md](PHASE-05-MEMORY-RAG.md)
- **Goal:** Deliver the four-tier personal memory (working, episodic, semantic, procedural), incremental document indexing, hybrid `sqlite-vec` + FTS5 retrieval with citations, privacy controls, and backup/restore — plus the RAG evaluation harness.
- **Owned Requirements (17):** `AI-005`, `MEMORY-001`–`MEMORY-013`, `SEC-014`, `PERF-010`, `TEST-005`
- **Depends On:** [Phase 2](PHASE-02-AI-CORE.md)
- **Exit Gate `GATE-P05`:**
  - `AC-MEMORY-01` – `AC-MEMORY-03` pass.
  - `TEST-005` harness green in CI with deterministic fixtures ([TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md) Phase 5 gate).
  - Purge and delete verified to remove rows, vectors and FTS entries (no orphan embeddings).
  - All Phase 5 tasks `VERIFIED` in the tracker.

### 6.7 Phase 6 — Vision Intelligence

- **Plan:** [PHASE-06-VISION.md](PHASE-06-VISION.md)
- **Goal:** Deliver consent-based screen understanding: local VLM analysis, OCR, active-app context, error recognition, AT-SPI element detection, sensitive-app exclusions, capture history and per-step-approved GUI automation.
- **Owned Requirements (11):** `VISION-001`–`VISION-011`
- **Depends On:** [Phase 4](PHASE-04-DESKTOP-SYSTEM.md), [Phase 5](PHASE-05-MEMORY-RAG.md)
- **Exit Gate `GATE-P06`:**
  - `AC-VISION-01` and `AC-VISION-02` pass.
  - No capture path bypasses `AppExclusionGuard` (security test).
  - GUI automation impossible without per-step approval and halts on E-Stop.
  - All Phase 6 tasks `VERIFIED` in the tracker.

### 6.8 Phase 7 — Developer Intelligence & MCP Client

- **Plan:** [PHASE-07-DEVELOPER-MCP.md](PHASE-07-DEVELOPER-MCP.md)
- **Goal:** Deliver the Developer Agent and provider-independent `DevToolAdapter` layer (Git, GitHub, Docker, tests, builds, external AI coding tools) together with the MCP client that imports namespaced, risk-classified tools into `ToolRegistry`.
- **Owned Requirements (16):** `DEV-001`–`DEV-014`, `PLUG-004`, `PLUG-005`
- **Depends On:** [Phase 4](PHASE-04-DESKTOP-SYSTEM.md), [Phase 5](PHASE-05-MEMORY-RAG.md)
- **Exit Gate `GATE-P07`:**
  - `AC-DEV-01`, `AC-DEV-02` and `AC-PLUG-01` pass.
  - No adapter executes a capability not confirmed by `detect_capabilities()`.
  - All write/exec developer actions follow `POL-02`, `POL-06`, `POL-07` approvals in tests.
  - All Phase 7 tasks `VERIFIED` in the tracker.

### 6.9 Phase 8 — Automation Engine & Plugin Platform

- **Plan:** [PHASE-08-AUTOMATION-PLUGINS.md](PHASE-08-AUTOMATION-PLUGINS.md)
- **Goal:** Deliver the deterministic DAG workflow engine (scheduler, triggers, approval steps, retries, recovery, idempotency, versioning, natural-language and visual authoring) and the local plugin registry with permission-scoped, isolated plugins.
- **Owned Requirements (15):** `AUTO-001`–`AUTO-011`, `PLUG-001`–`PLUG-003`, `API-007`
- **Depends On:** [Phase 2](PHASE-02-AI-CORE.md), [Phase 4](PHASE-04-DESKTOP-SYSTEM.md), [Phase 7](PHASE-07-DEVELOPER-MCP.md)
- **Exit Gate `GATE-P08`:**
  - `AC-AUTO-01` passes, including E-Stop halt mid-run.
  - Duplicate-request tests prove idempotency on workflow/approval endpoints (`API-007`).
  - Plugin with undeclared permission is blocked at runtime (security test).
  - All Phase 8 tasks `VERIFIED` in the tracker.

### 6.10 Phase 9 — Technology Intelligence & Personal Productivity

- **Plan:** [PHASE-09-INTELLIGENCE-PRODUCTIVITY.md](PHASE-09-INTELLIGENCE-PRODUCTIVITY.md)
- **Goal:** Deliver the RSS/official-API Technology Intelligence hub (dedup, summaries with attribution, trending, CVE alerts, briefings) and personal productivity features (calendar, tasks, notes, PDF analysis, approval-gated email, daily briefing, focus mode).
- **Owned Requirements (17):** `NEWS-001`–`NEWS-010`, `PROD-001`–`PROD-007`
- **Depends On:** [Phase 5](PHASE-05-MEMORY-RAG.md), [Phase 8](PHASE-08-AUTOMATION-PLUGINS.md)
- **Exit Gate `GATE-P09`:**
  - `AC-NEWS-01` and `AC-PROD-01` pass.
  - Every summarised item shows source, timestamp and original URL (`NEWS-010`).
  - Feed injection fixtures cannot trigger tools (`SEC-007`).
  - All Phase 9 tasks `VERIFIED` in the tracker.

### 6.11 Phase 10 — Hardening, Performance & v1.0 Release

- **Plan:** [PHASE-10-HARDENING-RELEASE.md](PHASE-10-HARDENING-RELEASE.md)
- **Goal:** Harden and release v1.0: measure and optimise against performance targets, complete E2E/security/AI/voice test plans, publish the Plugin SDK, and ship Ubuntu packages with systemd integration, update strategy and a validated traceability report.
- **Owned Requirements (6):** `PLUG-006`, `PERF-001`–`PERF-003`, `TEST-003`, `TEST-007`
- **Depends On:** [Phase 1](PHASE-01-FOUNDATION.md), [Phase 2](PHASE-02-AI-CORE.md), [Phase 3](PHASE-03-VOICE.md), [Phase 4](PHASE-04-DESKTOP-SYSTEM.md), [Phase 5](PHASE-05-MEMORY-RAG.md), [Phase 6](PHASE-06-VISION.md), [Phase 7](PHASE-07-DEVELOPER-MCP.md), [Phase 8](PHASE-08-AUTOMATION-PLUGINS.md), [Phase 9](PHASE-09-INTELLIGENCE-PRODUCTIVITY.md)
- **Exit Gate `GATE-P10`:**
  - Testing Strategy Phase 10 Release Gate: all 7 test plans report `0` failing P0 cases and `0` open critical/high security defects.
  - `AC-PERF-01`: benchmarks recorded honestly; any target miss documented with rationale (no fabricated numbers).
  - All P0 requirements `VERIFIED`; any P1/P2 deferral explicitly recorded in [GAP-ANALYSIS.md](../16-validation/GAP-ANALYSIS.md).
  - Install, update and rollback verified on clean machines.

## 7. Requirement Ownership Summary

| Prefix | Count | Owning Phase(s) |
| :--- | :---: | :--- |
| `AI` | 16 | [Phase 2](PHASE-02-AI-CORE.md) (`AI-001`–`AI-004`, `AI-006`–`AI-016`); [Phase 5](PHASE-05-MEMORY-RAG.md) (`AI-005`) |
| `VOICE` | 15 | [Phase 3](PHASE-03-VOICE.md) |
| `DESKTOP` | 14 | [Phase 4](PHASE-04-DESKTOP-SYSTEM.md) |
| `VISION` | 11 | [Phase 6](PHASE-06-VISION.md) |
| `MEMORY` | 13 | [Phase 5](PHASE-05-MEMORY-RAG.md) |
| `DEV` | 14 | [Phase 7](PHASE-07-DEVELOPER-MCP.md) |
| `SYSTEM` | 8 | [Phase 4](PHASE-04-DESKTOP-SYSTEM.md) |
| `AUTO` | 11 | [Phase 8](PHASE-08-AUTOMATION-PLUGINS.md) |
| `NEWS` | 10 | [Phase 9](PHASE-09-INTELLIGENCE-PRODUCTIVITY.md) |
| `PROD` | 7 | [Phase 9](PHASE-09-INTELLIGENCE-PRODUCTIVITY.md) |
| `PLUG` | 6 | [Phase 7](PHASE-07-DEVELOPER-MCP.md) (`PLUG-004`, `PLUG-005`); [Phase 8](PHASE-08-AUTOMATION-PLUGINS.md) (`PLUG-001`–`PLUG-003`); [Phase 10](PHASE-10-HARDENING-RELEASE.md) (`PLUG-006`) |
| `SEC` | 15 | [Phase 1](PHASE-01-FOUNDATION.md) (`SEC-001`–`SEC-006`, `SEC-008`, `SEC-009`, `SEC-011`, `SEC-012`, `SEC-015`); [Phase 2](PHASE-02-AI-CORE.md) (`SEC-007`, `SEC-010`); [Phase 3](PHASE-03-VOICE.md) (`SEC-013`); [Phase 5](PHASE-05-MEMORY-RAG.md) (`SEC-014`) |
| `API` | 8 | [Phase 1](PHASE-01-FOUNDATION.md) (`API-001`–`API-006`, `API-008`); [Phase 8](PHASE-08-AUTOMATION-PLUGINS.md) (`API-007`) |
| `UI` | 12 | [Phase 1](PHASE-01-FOUNDATION.md) (`UI-001`, `UI-004`–`UI-012`); [Phase 3](PHASE-03-VOICE.md) (`UI-002`); [Phase 4](PHASE-04-DESKTOP-SYSTEM.md) (`UI-003`) |
| `PERF` | 10 | [Phase 1](PHASE-01-FOUNDATION.md) (`PERF-004`, `PERF-005`, `PERF-009`); [Phase 2](PHASE-02-AI-CORE.md) (`PERF-007`, `PERF-008`); [Phase 3](PHASE-03-VOICE.md) (`PERF-006`); [Phase 5](PHASE-05-MEMORY-RAG.md) (`PERF-010`); [Phase 10](PHASE-10-HARDENING-RELEASE.md) (`PERF-001`–`PERF-003`) |
| `TEST` | 8 | [Phase 1](PHASE-01-FOUNDATION.md) (`TEST-001`, `TEST-002`, `TEST-004`, `TEST-008`); [Phase 3](PHASE-03-VOICE.md) (`TEST-006`); [Phase 5](PHASE-05-MEMORY-RAG.md) (`TEST-005`); [Phase 10](PHASE-10-HARDENING-RELEASE.md) (`TEST-003`, `TEST-007`) |
| **Total** | **178** | 125 functional + 53 non-functional |

## 8. Cross-Phase Dependency Notes

The requirement catalogs contain dependencies that point **forward** to a later phase or form cycles. The roadmap resolves them as follows (also listed for follow-up in [GAP-ANALYSIS.md](../16-validation/GAP-ANALYSIS.md)):

| Requirement (Phase) | Declared Dependency (Phase) | Resolution in Roadmap |
| :--- | :--- | :--- |
| `DESKTOP-005` (P4) | `SEC-014` (P5) | Clipboard redaction ships with local rules in `P04-T005`; unified privacy controls from `P05-T012` applied and re-verified at `GATE-P05`. |
| `DEV-012` (P7) | `PLUG-001` (P8) | Internal adapter manifest in `P07-T001`; migrated to plugin registry in `P08-T013`. |
| `SYSTEM-001` (P4) | `PERF-003` (P10) | Collector CPU measured at `GATE-P04`; system-wide idle CPU verified in Phase 10. |
| `SEC-011` (P1) | `SEC-010` (P2) | Generic cancellation-token registry built in `P01-T013`; LLM stream cancellation wired in `P02-T005`. |
| `SEC-013` (P3) | `VISION-010` (P6) | Audio consent verified at `GATE-P03`; screen-capture consent re-verified at `GATE-P06` (`P06-T004`). |
| `UI-004` (P1) | `DESKTOP-013` (P4) | In-app palette shortcut in `P01-T016`; system-wide binding in `P04-T011`, re-verified at `GATE-P04`. |
| `UI-012` (P1) | `PERF-003` (P10) | Animation budget enforced in `P01-T015`; idle CPU impact measured in `P10-T003`. |
| `PERF-008` (P2) | `PERF-002` (P10) | Model unload implemented in `P02-T013`; idle RAM target measured in Phase 10 (`P10-T003`). |
| `PERF-009` (P1) | `PERF-003` (P10) | Bounded queues implemented in Phase 1 (`P01-T006`); idle CPU effect measured in Phase 10. |
| `TEST-004` (P1) | `SEC-007` (P2) | Phase 1 suite covers injection/traversal/approval bypass; prompt-injection cases added in `P02-T010`. |
| `VOICE-001` (P3) | `PERF-006` (P3) — **mutual dependency** | Same-phase target; measured together in `P03-T003`/`P03-T013`. |
| `VOICE-015` (P3) | `SEC-013` (P3) — **mutual dependency** | Co-delivered in `P03-T004`. |
| `VOICE-015` (P3) | `UI-002` (P3) — **mutual dependency** | Indicator state (`P03-T004`) and Orb rendering (`P03-T012`) co-delivered and verified at `GATE-P03`. |
| `DESKTOP-014` (P4) | `UI-003` (P4) — **mutual dependency** | Co-delivered in `P04-T012`. |
| `MEMORY-008` (P5) | `PERF-010` (P5) — **mutual dependency** | Co-delivered in `P05-T001`/`P05-T006`. |
| `MEMORY-012` (P5) | `SEC-014` (P5) — **mutual dependency** | Co-delivered in `P05-T012`. |

## 9. Governance & Change Control

1. **Gate reviews:** Each gate is reviewed against the phase document's §7 checklist; evidence links are recorded in the tracker's Phase Status table.
2. **No fabricated evidence:** Performance numbers, test results and POC outcomes are recorded only from real execution ([AGENTS.md](../../AGENTS.md) §6).
3. **Scope changes:** New requirements or re-phasing require updating the requirement catalogs, [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md), the affected phase document, [TASK-BACKLOG.md](TASK-BACKLOG.md) and the tracker in the same change.
4. **Deferral:** A P1/P2 requirement may be deferred past v1.0 only with a recorded entry in [GAP-ANALYSIS.md](../16-validation/GAP-ANALYSIS.md) and [RISK-REGISTER.md](../16-validation/RISK-REGISTER.md); P0 requirements cannot be deferred without re-approval of the PRD.
5. **Validation:** Run `python3 scripts/validate-docs.py` after any roadmap/tracker change (script delivered in `P01-T020`).

## 10. Related Documents

- [PHASE-00-POC.md](PHASE-00-POC.md) | [PHASE-01-FOUNDATION.md](PHASE-01-FOUNDATION.md) | [PHASE-02-AI-CORE.md](PHASE-02-AI-CORE.md) | [PHASE-03-VOICE.md](PHASE-03-VOICE.md) | [PHASE-04-DESKTOP-SYSTEM.md](PHASE-04-DESKTOP-SYSTEM.md) | [PHASE-05-MEMORY-RAG.md](PHASE-05-MEMORY-RAG.md) | [PHASE-06-VISION.md](PHASE-06-VISION.md) | [PHASE-07-DEVELOPER-MCP.md](PHASE-07-DEVELOPER-MCP.md) | [PHASE-08-AUTOMATION-PLUGINS.md](PHASE-08-AUTOMATION-PLUGINS.md) | [PHASE-09-INTELLIGENCE-PRODUCTIVITY.md](PHASE-09-INTELLIGENCE-PRODUCTIVITY.md) | [PHASE-10-HARDENING-RELEASE.md](PHASE-10-HARDENING-RELEASE.md)
- [TASK-BACKLOG.md](TASK-BACKLOG.md) | [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) | [PRD.md](../01-product/PRD.md) | [FEATURE-MATRIX.md](../01-product/FEATURE-MATRIX.md) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md)
- [SYSTEM-ARCHITECTURE.md](../02-architecture/SYSTEM-ARCHITECTURE.md) | [MONOREPO-ARCHITECTURE.md](../02-architecture/MONOREPO-ARCHITECTURE.md) | [TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md) | [ADR Index](../15-decisions/README.md) | [RISK-REGISTER.md](../16-validation/RISK-REGISTER.md)
