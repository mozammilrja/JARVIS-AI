# Phase 10 — Hardening, Performance & v1.0 Release — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)  
**Phase ID:** `PHASE-10` | **Nominal Duration:** 4 weeks | **Task Effort:** 31 engineer-days | **Exit Gate:** `GATE-P10`

---

## 1. Objective

Harden and release v1.0: measure and optimise against performance targets, complete E2E/security/AI/voice test plans, publish the Plugin SDK, and ship Ubuntu packages with systemd integration, update strategy and a validated traceability report.

### 1.1 Goals

1. Measured performance against `PERF-001`–`PERF-003` with reproducible benchmarks (`TEST-007`).
2. Full E2E + accessibility suite (`TEST-003`) and all test plans green.
3. Plugin SDK and compatibility guide (`PLUG-006`).
4. Installable, updatable Ubuntu 24.04 release with complete traceability.

## 2. Scope

### 2.1 In Scope

- Benchmarks, optimisation, packaging (`.deb`/AppImage), systemd user units, update/rollback, release CI.
- Final validation artifacts in `docs/16-validation/`.

### 2.2 Out of Scope

- New features (any new requirement goes to a post-v1.0 backlog).
- Windows/macOS builds.

## 3. Dependencies & Entry Criteria

| Dependency | Required State | Reference |
| :--- | :--- | :--- |
| **Phases 1–9 gates** | All functional requirements `VERIFIED` or formally deferred | [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) |
| **Phase 0 baselines** | Benchmark baselines | [PHASE-00-POC.md](PHASE-00-POC.md) |

## 4. Requirements Covered

Requirements whose target phase is **Phase 10** in the requirement catalogs (6 total). Requirements from other phases touched by a task are listed in §4.2.

### 4.1 Owned Requirements

| Requirement | Description | Priority | Tasks |
| :--- | :--- | :---: | :--- |
| `PLUG-006` | Provide a documented Python/JSON-schema Plugin SDK and compatibility versioning guide. | P2 | `P10-T007` |
| `PERF-001` | Target desktop cold startup time under `3.0 seconds` to interactive Command Center UI. | P0 | `P10-T002` |
| `PERF-002` | Target idle memory footprint under `300 MB` RSS across Tauri + FastAPI core (excluding loaded AI models). | P0 | `P10-T003` |
| `PERF-003` | Target idle CPU utilization under `2%` on baseline 4-core/8-thread Ubuntu 24.04 laptop. | P0 | `P10-T003` |
| `TEST-003` | Maintain E2E desktop tests (`Playwright`) covering onboarding, chat, approvals, workflows, and accessibility checks. | P1 | `P10-T004` |
| `TEST-007` | Maintain reproducible performance benchmark scripts tracking startup, idle RAM/CPU, API p95, and model load/unload times. | P1 | `P10-T001` |

### 4.2 Cross-Phase Requirements Touched

| Requirement | Owning Phase | Contribution in This Phase | Tasks |
| :--- | :---: | :--- | :--- |
| `TEST-004` | [Phase 1](PHASE-01-FOUNDATION.md) | Re-verification / extension | `P10-T005` |
| `TEST-005` | [Phase 5](PHASE-05-MEMORY-RAG.md) | Re-verification / extension | `P10-T006` |
| `TEST-006` | [Phase 3](PHASE-03-VOICE.md) | Re-verification / extension | `P10-T006` |
| `TEST-008` | [Phase 1](PHASE-01-FOUNDATION.md) | Re-verification / extension | `P10-T010` |

## 5. Task Breakdown

Estimates are ideal engineer-days (`d`) for one engineer and exclude review latency. All statuses start at `NOT_STARTED`; live status is maintained only in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md).

| Task ID | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `P10-T001` | Reproducible benchmark scripts (startup, idle RAM/CPU, API p95, model load/unload) in `scripts/` | `testing` | `TEST-007` | P1 | 2 d |
| `P10-T002` | Cold-start optimisation and measurement to interactive Command Center | `performance` | `PERF-001` | P0 | 3 d |
| `P10-T003` | Idle RAM/CPU optimisation and measurement (Tauri + FastAPI, models unloaded) | `performance` | `PERF-002`, `PERF-003` | P0 | 3 d |
| `P10-T004` | Complete Playwright E2E + accessibility suite across onboarding, chat, approvals, workflows | `testing` | `TEST-003` | P1 | 4 d |
| `P10-T005` | Full security test plan run, threat-model review, fix all critical/high findings | `testing` | `TEST-004` | P0 | 3 d |
| `P10-T006` | Release AI-evaluation and voice benchmark runs on reference hardware | `testing` | `TEST-005`, `TEST-006` | P1 | 2 d |
| `P10-T007` | Plugin SDK (Python/JSON-schema) and compatibility versioning guide | `plugins` | `PLUG-006` | P2 | 3 d |
| `P10-T008` | Ubuntu packaging (`.deb`/AppImage) and systemd user service integration | `release` | — (enabling) | P0 | 3 d |
| `P10-T009` | Update strategy: signed updates, pre-update DB snapshot, rollback | `release` | — (enabling) | P0 | 2 d |
| `P10-T010` | Release CI/CD pipeline with artifact signing and checksums | `release` | `TEST-008` | P0 | 2 d |
| `P10-T011` | Clean-machine install verification (Tier 1/2, Wayland/X11) and troubleshooting guide updates | `release` | — (enabling) | P0 | 2 d |
| `P10-T012` | Final requirements traceability, validation report and release Go/No-Go | `release` | — (enabling) | P0 | 2 d |

## 6. Deliverables

1. v1.0 packages with install/update/rollback verified on clean Ubuntu 24.04.
2. Benchmark report with measured values per tier ([PERFORMANCE-TEST-PLAN.md](../12-testing/PERFORMANCE-TEST-PLAN.md)).
3. Completed [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md) and [FINAL-VALIDATION-REPORT.md](../16-validation/FINAL-VALIDATION-REPORT.md).

## 7. Acceptance & Exit Gate (`GATE-P10`)

The phase exits only when **every** check below is satisfied and evidenced (CI run link, benchmark log, or signed checklist). Statuses follow the Definition of Done in [CLAUDE.md](../../CLAUDE.md) §8.

| Check | Criterion |
| :--- | :--- |
| `G10-01` | Testing Strategy Phase 10 Release Gate: all 7 test plans report `0` failing P0 cases and `0` open critical/high security defects. |
| `G10-02` | `AC-PERF-01`: benchmarks recorded honestly; any target miss documented with rationale (no fabricated numbers). |
| `G10-03` | All P0 requirements `VERIFIED`; any P1/P2 deferral explicitly recorded in [GAP-ANALYSIS.md](../16-validation/GAP-ANALYSIS.md). |
| `G10-04` | Install, update and rollback verified on clean machines. |

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| Performance targets missed on Tier 1 | Release blocked or targets revised | Tier-specific defaults; documented target revision via change control |
| Packaging Python sidecar bloats install | Disk/RAM targets missed | ONNX-only deps, no PyTorch ([HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md)) |

## 9. Related Documents

- [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) | [TASK-BACKLOG.md](TASK-BACKLOG.md) | [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) | Previous: [PHASE-09-INTELLIGENCE-PRODUCTIVITY.md](PHASE-09-INTELLIGENCE-PRODUCTIVITY.md)
- [UBUNTU-PACKAGING.md](../13-deployment/UBUNTU-PACKAGING.md) | [SYSTEMD-INTEGRATION.md](../13-deployment/SYSTEMD-INTEGRATION.md) | [UPDATE-STRATEGY.md](../13-deployment/UPDATE-STRATEGY.md) | [CI-CD.md](../13-deployment/CI-CD.md) | [TROUBLESHOOTING.md](../13-deployment/TROUBLESHOOTING.md) | [E2E-TEST-PLAN.md](../12-testing/E2E-TEST-PLAN.md) | [FINAL-VALIDATION-REPORT.md](../16-validation/FINAL-VALIDATION-REPORT.md)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
