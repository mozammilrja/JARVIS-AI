# Phase 8 — Automation Engine & Plugin Platform — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)  
**Phase ID:** `PHASE-08` | **Nominal Duration:** 5 weeks | **Task Effort:** 36 engineer-days | **Exit Gate:** `GATE-P08`

---

## 1. Objective

Deliver the deterministic DAG workflow engine (scheduler, triggers, approval steps, retries, recovery, idempotency, versioning, natural-language and visual authoring) and the local plugin registry with permission-scoped, isolated plugins.

### 1.1 Goals

1. Workflow execution semantics and safety (`AUTO-003`–`AUTO-010`, `API-007`).
2. Authoring: NL generation, visual builder, templates/versioning (`AUTO-001`, `AUTO-002`, `AUTO-011`).
3. Plugin registry, lifecycle and isolation (`PLUG-001`–`PLUG-003`).

## 2. Scope

### 2.1 In Scope

- `automation` and `plugins` domains; screens `SCR-037`–`SCR-043`, plugin section of `SCR-084`.
- Migrating the Phase 7 internal adapter manifest onto the plugin registry.

### 2.2 Out of Scope

- Plugin SDK documentation (`PLUG-006`, Phase 10).
- Remote/cloud workflow runners.

## 3. Dependencies & Entry Criteria

| Dependency | Required State | Reference |
| :--- | :--- | :--- |
| **Phase 2 gate** | Structured outputs (`AI-011`) for NL workflows | [PHASE-02-AI-CORE.md](PHASE-02-AI-CORE.md) |
| **Phase 4 gate** | Notifications and system events for triggers | [PHASE-04-DESKTOP-SYSTEM.md](PHASE-04-DESKTOP-SYSTEM.md) |
| **Phase 7 gate** | MCP client and adapter manifest | [PHASE-07-DEVELOPER-MCP.md](PHASE-07-DEVELOPER-MCP.md) |
| **Automation spec** | Schema and state machine | [WORKFLOW-SCHEMA.md](../10-automation/WORKFLOW-SCHEMA.md), [WORKFLOW-STATE-MACHINE.md](../10-automation/WORKFLOW-STATE-MACHINE.md) |

## 4. Requirements Covered

Requirements whose target phase is **Phase 8** in the requirement catalogs (15 total). Requirements from other phases touched by a task are listed in §4.2.

### 4.1 Owned Requirements

| Requirement | Description | Priority | Tasks |
| :--- | :--- | :---: | :--- |
| `AUTO-001` | Generate valid workflow definitions from natural language instructions via `WorkflowAgent`. | P1 | `P08-T011` |
| `AUTO-002` | Provide a visual DAG workflow builder UI supporting nodes, edges, conditions, and parameter editing. | P1 | `P08-T012` |
| `AUTO-003` | Support cron/interval scheduled triggers via `APScheduler` persistent job store. | P0 | `P08-T003` |
| `AUTO-004` | Support event-based triggers subscribed to internal Event Bus topics (system alerts, file changes, webhook/intel events). | P1 | `P08-T004` |
| `AUTO-005` | Execute conditional branches, sequential steps, and bounded parallel fan-out steps. | P0 | `P08-T002` |
| `AUTO-006` | Pause workflow execution cleanly at `ApprovalStep` nodes until user approves/rejects or timeout expires. | P0 | `P08-T005` |
| `AUTO-007` | Enforce per-step retry policies (exponential backoff) and configurable execution timeouts. | P0 | `P08-T006` |
| `AUTO-008` | Support instant cancellation, failure recovery/resume from checkpoint, and Emergency Stop preemption. | P0 | `P08-T007` |
| `AUTO-009` | Persist detailed workflow run history, step inputs/outputs, durations, and error traces. | P0 | `P08-T001`, `P08-T008` |
| `AUTO-010` | Enforce global/per-workflow concurrency limits and idempotency keys to prevent duplicate side effects. | P0 | `P08-T009` |
| `AUTO-011` | Provide reusable workflow templates and immutable workflow definition versioning with diff/rollback. | P1 | `P08-T001`, `P08-T010` |
| `PLUG-001` | Maintain a local plugin registry parsing signed/verified `jarvis-plugin.json` manifests (version, compatibility, permissions). | P1 | `P08-T013` |
| `PLUG-002` | Manage plugin lifecycle (discover, install with explicit approval, enable, disable, update, uninstall). | P1 | `P08-T014` |
| `PLUG-003` | Enforce declared plugin permission scopes and process/sandbox isolation boundaries. | P0 | `P08-T015` |
| `API-007` | Support idempotency keys on mutating workflow and approval endpoints to avoid duplicate actions on retry. | P1 | `P08-T009` |

### 4.2 Cross-Phase Requirements Touched

None.

## 5. Task Breakdown

Estimates are ideal engineer-days (`d`) for one engineer and exclude review latency. All statuses start at `NOT_STARTED`; live status is maintained only in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md).

| Task ID | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `P08-T001` | Workflow definition storage with immutable versions and run-history tables | `automation` | `AUTO-009`, `AUTO-011` | P0 | 2 d |
| `P08-T002` | DAG executor: sequential, conditional branches, bounded parallel fan-out | `automation` | `AUTO-005` | P0 | 3 d |
| `P08-T003` | `APScheduler` persistent job store for cron/interval triggers | `automation` | `AUTO-003` | P0 | 2 d |
| `P08-T004` | Event triggers subscribed to EventBus topics (system alerts, file changes, intel events) | `automation` | `AUTO-004` | P1 | 2 d |
| `P08-T005` | `ApprovalStep` pause/resume/reject/timeout semantics | `automation` | `AUTO-006` | P0 | 2 d |
| `P08-T006` | Per-step retry policies (exponential backoff) and timeouts | `automation` | `AUTO-007` | P0 | 1.5 d |
| `P08-T007` | Cancellation, checkpoint resume, failure recovery, Emergency Stop preemption | `automation` | `AUTO-008` | P0 | 3 d |
| `P08-T008` | Run history persistence: step inputs/outputs, durations, error traces | `automation` | `AUTO-009` | P0 | 1.5 d |
| `P08-T009` | Global/per-workflow concurrency limits and idempotency keys on mutating endpoints | `automation` | `AUTO-010`, `API-007` | P0 | 2 d |
| `P08-T010` | Workflow templates, version diff and rollback | `automation` | `AUTO-011` | P1 | 2 d |
| `P08-T011` | `WorkflowAgent` natural-language → validated workflow definition | `automation` | `AUTO-001` | P1 | 3 d |
| `P08-T012` | Automation UI `SCR-037`–`SCR-043` incl. visual DAG builder | `frontend` | `AUTO-002` | P1 | 5 d |
| `P08-T013` | Plugin registry parsing signed/verified `jarvis-plugin.json` manifests; migrate dev-tool adapter manifest | `plugins` | `PLUG-001` | P1 | 2 d |
| `P08-T014` | Plugin lifecycle: discover, approved install (`POL-13`), enable/disable, update, uninstall | `plugins` | `PLUG-002` | P1 | 2 d |
| `P08-T015` | Plugin permission scopes and process/sandbox isolation | `plugins` | `PLUG-003` | P0 | 3 d |

## 6. Deliverables

1. Workflow engine with scheduler, triggers and approvals.
2. Visual and NL workflow authoring.
3. Plugin registry with isolation.

## 7. Acceptance & Exit Gate (`GATE-P08`)

The phase exits only when **every** check below is satisfied and evidenced (CI run link, benchmark log, or signed checklist). Statuses follow the Definition of Done in [CLAUDE.md](../../CLAUDE.md) §8.

| Check | Criterion |
| :--- | :--- |
| `G08-01` | `AC-AUTO-01` passes, including E-Stop halt mid-run. |
| `G08-02` | Duplicate-request tests prove idempotency on workflow/approval endpoints (`API-007`). |
| `G08-03` | Plugin with undeclared permission is blocked at runtime (security test). |
| `G08-04` | All Phase 8 tasks `VERIFIED` in the tracker. |

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| Checkpoint/resume corrupts side-effect state | Duplicate actions | Idempotency keys + step-level outbox |
| Plugin isolation weaker than declared | Privilege escape | Separate process + allowlisted IPC; security tests ([TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md)) |

## 9. Related Documents

- [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) | [TASK-BACKLOG.md](TASK-BACKLOG.md) | [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) | Previous: [PHASE-07-DEVELOPER-MCP.md](PHASE-07-DEVELOPER-MCP.md) | Next: [PHASE-09-INTELLIGENCE-PRODUCTIVITY.md](PHASE-09-INTELLIGENCE-PRODUCTIVITY.md)
- [AUTOMATION-ENGINE.md](../10-automation/AUTOMATION-ENGINE.md) | [SCHEDULER.md](../10-automation/SCHEDULER.md) | [TRIGGER-CATALOG.md](../10-automation/TRIGGER-CATALOG.md) | [FAILURE-RECOVERY.md](../10-automation/FAILURE-RECOVERY.md) | [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
