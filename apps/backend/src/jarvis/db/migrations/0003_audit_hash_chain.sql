-- 0003_audit_hash_chain: makes audit_logs tamper-evident (SEC-012).
-- Resolves GAP-ANALYSIS finding "audit_logs has no hash-chain/HMAC column".
-- entry_hash = sha256(prev_hash || canonical_json(row)); verified by AuditLog.verify_chain().
ALTER TABLE audit_logs ADD COLUMN seq INTEGER;
ALTER TABLE audit_logs ADD COLUMN prev_hash TEXT NOT NULL DEFAULT '';
ALTER TABLE audit_logs ADD COLUMN entry_hash TEXT NOT NULL DEFAULT '';
CREATE UNIQUE INDEX idx_audit_seq ON audit_logs(seq);
CREATE TRIGGER audit_logs_no_update BEFORE UPDATE ON audit_logs BEGIN
  SELECT RAISE(ABORT, 'audit_logs is append-only');
END;
-- Approvals are bound to the exact argument set (SEC-009 approval binding).
ALTER TABLE approval_requests ADD COLUMN args_hash TEXT NOT NULL DEFAULT '';
ALTER TABLE approval_requests ADD COLUMN consumed_at TEXT;
