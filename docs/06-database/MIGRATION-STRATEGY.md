# Migration Strategy — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define deterministic, forward-only SQLite schema migrations with pre-migration backups, checksum verification, and safe failure recovery.

## 2. Migration Lifecycle

1. **Sequential Numbered SQL Scripts:** Stored under `apps/backend/src/jarvis/db/migrations/` (`0001_initial_schema.sql`, `0002_...`).
2. **Pre-Migration Automatic Snapshot:** Before applying any pending migration (`current_version < target_version`), `MigrationRunner` executes `sqlite3.Connection.backup()` to `~/.local/share/jarvis-ai/backups/pre-migrate-v{N}.db`.
3. **Checksum Verification:** Previously applied migrations recorded in `schema_migrations` are SHA-256 verified at startup; tampering or accidental edits abort startup loudly rather than corrupting data.
4. **Transactional Execution:** Each migration runs inside `BEGIN IMMEDIATE ... COMMIT` (where SQLite DDL allows), recording `version`, `name`, `checksum`, and `applied_at`.

## 3. Rollback & Recovery Policy

- SQLite `DROP COLUMN` / table rewrites can be lossy; therefore migrations are **forward-only**.
- If a migration fails mid-upgrade, the transaction rolls back and `MigrationRunner` restores the pre-migration snapshot automatically or instructs the user cleanly via startup diagnostics (`SCR-086`).

## 4. Related Documents

- [DATABASE-ARCHITECTURE.md](DATABASE-ARCHITECTURE.md) | [BACKUP-RESTORE.md](BACKUP-RESTORE.md) | [UPDATE-STRATEGY.md](../13-deployment/UPDATE-STRATEGY.md)
