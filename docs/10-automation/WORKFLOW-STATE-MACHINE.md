# Workflow State Machine — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify deterministic state transitions for `workflow_runs` and `workflow_step_runs` across execution, approval pauses, retries, cancellation, and Emergency Stop (`AUTO-005`–`AUTO-009`).

## 2. Run & Step State Machines

```mermaid
stateDiagram-v2
    [*] --> queued: Triggered + Idempotency Check
    queued --> running: Acquired Concurrency Slot
    running --> awaiting_approval: ApprovalStep / High-Risk Tool
    awaiting_approval --> running: Approved
    awaiting_approval --> cancelled: Rejected or Expired
    running --> completed: All Terminal Steps Done
    running --> failed: Unhandled Step Error
    running --> cancelled: User Cancel
    queued --> emergency_stopped: Emergency Stop
    running --> emergency_stopped: Emergency Stop
    awaiting_approval --> emergency_stopped: Emergency Stop
```

## 3. Persistence & Event Emission

- Every state transition updates SQLite (`workflow_runs` / `workflow_step_runs`) atomically and emits `workflow.run.updated` / `workflow.step.updated` on the `EventBus` (`EVENT-CATALOG.md`).
- On backend crash recovery at startup, any `running` run from a dead PID transitions cleanly to `failed` (`"Interrupted by process shutdown"`) and becomes eligible for checkpoint resume in `SCR-042`.

## 4. Related Documents

- [AUTOMATION-ENGINE.md](AUTOMATION-ENGINE.md) | [FAILURE-RECOVERY.md](FAILURE-RECOVERY.md) | [EMERGENCY-STOP.md](../09-security/EMERGENCY-STOP.md)
