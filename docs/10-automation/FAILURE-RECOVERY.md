# Workflow Failure Recovery — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define retry policies, timeout cancellation, idempotent checkpoint resume, and dead-letter diagnostics for workflow execution failures (`AUTO-007`, `AUTO-008`, `AUTO-010`).

## 2. Recovery Mechanisms

1. **Exponential Backoff Retries (`AUTO-007`):** Transient errors (`ERR_AI_PROVIDER_OFFLINE`, `ERR_RES_TIMEOUT`, network 5xx) retry up to `max_attempts` (capped at `5`) with jittered exponential delay; security/validation errors (`ERR_SEC_*`, `ERR_VAL_*`) fail immediately without retry.
2. **Timeout Preemption (`SEC-009`):** Each node wraps execution in `asyncio.wait_for(timeout_seconds)`, killing any child tool subprocess cleanly on expiry.
3. **Checkpoint Resume (`AUTO-008`, `SCR-042`):** Because every completed step persists `workflow_step_runs.output_json` in SQLite, users can resume a `failed` run from the failed step without re-executing earlier completed mutating steps.
4. **Emergency Stop Priority (`SEC-011`):** Preempts retries and transitions active runs to `emergency_stopped`.

## 3. Related Documents

- [WORKFLOW-STATE-MACHINE.md](WORKFLOW-STATE-MACHINE.md) | [ERROR-HANDLING.md](../02-architecture/ERROR-HANDLING.md) | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md)
