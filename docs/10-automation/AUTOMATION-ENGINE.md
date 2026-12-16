# Automation Engine — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify the deterministic DAG automation engine enabling users to create, schedule, trigger, pause for approval, retry, monitor, version, and cancel multi-step workflows (`AUTO-001`–`AUTO-011`).

## 2. Architecture & Component Responsibilities

```mermaid
flowchart LR
    NL["Natural Language Prompt (AUTO-001)"] -->|"WorkflowAgent"| Schema["DAG Validator (Pydantic)"]
    Builder["Visual DAG Builder SCR-038 (AUTO-002)"] --> Schema
    Schema --> Store[("workflows & workflow_versions")]
    Cron["APScheduler (AUTO-003)"] --> Queue["Bounded Run Queue (AUTO-010)"]
    Bus["EventBus Triggers (AUTO-004)"] --> Queue
    Manual["REST / API Run (Idempotency Key)"] --> Queue
    Queue --> Exec["DAGExecutor (Conditional / Seq / Parallel)"]
    Exec --> Policy["PolicyEngine & ApprovalStep (AUTO-006)"]
    Policy --> Tools["Typed ToolRegistry"]
    Exec --> Runs[("workflow_runs & workflow_step_runs")]
```

- **Creation (`AUTO-001`, `AUTO-002`):** Both Natural Language generation (`SCR-039`) and Visual Builder (`SCR-038`) compile to the same strict JSON DAG schema (`WORKFLOW-SCHEMA.md`).
- **Execution Bounds (`AUTO-010`, `PERF-009`):** Global concurrency limit (`max 4` concurrent runs), per-workflow `max_concurrency`, and `max 3` parallel branches per step.
- **Human-in-the-Loop (`AUTO-006`):** `ApprovalStep` nodes suspend the run cleanly in `awaiting_approval` state (`SCR-090` / `SCR-078`) without blocking worker threads.
- **Idempotency (`AUTO-010`, `API-007`):** `workflow_runs.idempotency_key` prevents duplicate executions from event bursts or double clicks.

## 3. Related Documents

- [WORKFLOW-SCHEMA.md](WORKFLOW-SCHEMA.md) | [WORKFLOW-STATE-MACHINE.md](WORKFLOW-STATE-MACHINE.md) | [SCHEDULER.md](SCHEDULER.md) | [TRIGGER-CATALOG.md](TRIGGER-CATALOG.md) | [FAILURE-RECOVERY.md](FAILURE-RECOVERY.md)
