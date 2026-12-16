# Approval Engine — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify the asynchronous human-in-the-loop `ApprovalEngine` pausing `High` and `Critical` tool executions, workflow `ApprovalStep` nodes, and cloud-egress requests until explicit user confirmation (`SEC-005`, `AUTO-006`).

## 2. Approval State Machine

```mermaid
stateDiagram-v2
    [*] --> pending: Policy == REQUIRE_APPROVAL
    pending --> approved: User clicks Approve (POST /approvals/{id}/decision)
    pending --> rejected: User clicks Reject
    pending --> expired: TTL elapsed (default 120s interactive / 24h workflow)
    pending --> cancelled: Task Cancelled or Emergency Stop
```

## 3. Approval Payload & UX Guarantees

Every `approval_requests` record and `approval.requested` WebSocket event includes:
- `tool_name` and `risk_tier` (`high` | `critical`)
- Human-readable `action_summary` (e.g., `"Delete 14 build artifacts (420 MB) in ~/projects/app/dist"`)
- Secret-redacted `args_redacted_json` (plus unified diff preview for code patches or recipient/body for email drafts)
- Non-spoofable overlay focus (`SCR-090`) and queue view (`SCR-078`)

## 4. Security Rules

1. **No Auto-Approve by Untrusted Inputs:** Prompt text or workflow variables cannot set `auto_approve=true` on `High`/`Critical` tools.
2. **Fail-Closed Default:** Timeout expiration, backend restart while pending, or UI disconnect always resolves to `expired` / rejected—never approved.

## 5. Related Documents

- [PERMISSION-MATRIX.md](PERMISSION-MATRIX.md) | [EMERGENCY-STOP.md](EMERGENCY-STOP.md) | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md)
