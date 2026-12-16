# Database Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the local persistence architecture for JARVIS AI built on **SQLite (WAL mode + FTS5) + `sqlite-vec`**, providing ACID durability, concurrent read access, transactional vector search, and single-file local backups (`ADR-003`).

## 2. Storage Layout & Pragmas

- **Primary Database Path:** `~/.local/share/jarvis-ai/jarvis.db` (respecting `$XDG_DATA_HOME`).
- **Telemetry/Cache Option:** Downsampled `system_metrics_snapshots` and temporary RSS HTML bodies may optionally rotate into `telemetry.db` or stay pruned via retention jobs to keep `jarvis.db` compact for fast backups.
- **Mandatory Connection Pragmas:**
  ```sql
  PRAGMA journal_mode = WAL;
  PRAGMA synchronous = NORMAL;
  PRAGMA foreign_keys = ON;
  PRAGMA busy_timeout = 5000;
  PRAGMA temp_store = MEMORY;
  PRAGMA cache_size = -16384; -- 16 MB page cache
  ```

## 3. Concurrency & Access Architecture

```mermaid
flowchart LR
    Readers["Async Read Queries\n(UI, RAG Search, Audit View)"] -->|"Concurrent WAL Snapshots"| DB[("jarvis.db (SQLite WAL + FTS5 + sqlite-vec)")]
    Writers["Domain Services\n(Chat, Memory, Workflows, Audit)"] -->|"Single-Writer Async Queue"| DB
    Backup["Backup Manager"] -->|"sqlite3.Connection.backup()"| Archive["Encrypted / Checksummed Backup"]
```

- **Parameterized Queries Only:** All repositories use bound parameters (`?`) via `aiosqlite` / `sqlite3`; raw string interpolation of identifiers or values is forbidden (`SEC-002`).
- **Secrets Exclusion:** API keys, passwords, and OAuth tokens are NEVER stored in SQLite; `ai_providers` and `mcp_servers` store only keyring reference IDs (`SEC-006`).

## 4. Related Documents

- [DATABASE-SCHEMA.md](DATABASE-SCHEMA.md) | [ERD.md](ERD.md) | [DATA-DICTIONARY.md](DATA-DICTIONARY.md) | [ADR-003-SQLITE.md](../15-decisions/ADR-003-SQLITE.md)
