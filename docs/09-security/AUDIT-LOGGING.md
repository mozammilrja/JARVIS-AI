# Audit Logging — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Maintain a structured, tamper-evident, secret-scrubbed audit trail in SQLite (`audit_logs`) and rotating JSONL diagnostic logs covering every tool execution, approval decision, security block, and configuration change (`SEC-012`).

## 2. Audited Event Categories

- All `ToolRegistry` invocations (`actor`, `tool_name`, `risk_tier`, `target_resource`, `outcome`, `correlation_id`).
- All `ApprovalEngine` requests & decisions (`approved` / `rejected` / `expired` / `cancelled`).
- Policy denials, `PathGuard` rejections, excluded-app vision blocks, and auth failures (`401`/`403`).
- `EmergencyStop` activations and resets.
- Changes to `approved_applications`, `dev_workspaces`, `ai_providers`, `plugins`, and `mcp_servers`.

## 3. Integrity & Redaction Rules

- `audit_logs` rows are append-only from application services (no `UPDATE`/`DELETE` endpoint exposed; retention pruning only via explicit policy).
- All payloads pass through `SecretRedactor` prior to persistence.
- Searchable and exportable in `SCR-079` (Audit Log & Forensic Timeline).

## 4. Related Documents

- [DATA-DICTIONARY.md](../06-database/DATA-DICTIONARY.md) | [SECRET-MANAGEMENT.md](SECRET-MANAGEMENT.md) | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md)
