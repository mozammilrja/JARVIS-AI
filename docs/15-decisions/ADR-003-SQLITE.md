# ADR-003: SQLite WAL + sqlite-vec vs External Databases

**Version:** 1.0.0 | **Status:** Accepted | **Date:** 2026-12-16

---

## 1. Context

JARVIS AI persists conversations, 4-tier personal memories, vector embeddings, document chunks, workflow DAGs/runs, system metrics history, tech intel items, and audit logs. We must choose relational storage and vector indexing engines suited for a single-user desktop laptop.

## 2. Alternatives Considered

### Relational Storage: SQLite vs PostgreSQL vs MongoDB
- **PostgreSQL (+ pgvector):** Powerful concurrency, but requires installing/managing a separate background DB cluster daemon, socket auth, and extra memory on end-user Ubuntu machines.
- **MongoDB:** Schema-less document overhead, heavier RAM footprint, weak relational integrity for workflows/audit logs.
- **SQLite (WAL Mode + FTS5):** Zero-daemon embedded library, single-file ACID database, concurrent reads during writes via Write-Ahead Logging (`WAL`), native full-text search (`FTS5`), trivial file-copy/online-backup (`BACKUP-RESTORE.md`).

### Vector Search: `sqlite-vec` vs External Vector DBs (Qdrant / Chroma / Milvus)
- **External Vector DB (Qdrant/Milvus):** Adds another background process/container, duplicates metadata synchronization, and risks relational/vector drift on delete (`MEMORY-011`).
- **`sqlite-vec` (`vec0` virtual tables):** In-process C extension storing vectors inside the same SQLite database file, enabling transactional delete/update consistency and hybrid SQL + FTS5 + KNN queries.

## 3. Selected Approach

Select **SQLite (WAL mode + FTS5) + `sqlite-vec`** inside a single primary database (`jarvis.db`) with optional isolated telemetry/cache DB (`telemetry.db`) if write volume warrants separation.

## 4. Rationale

- Guarantees transactional consistency: deleting a memory or document removes its `vec0` row in the same unit of work (`MEMORY-011`).
- Zero external daemon administration for single-user desktop installation (`UBUNTU-PACKAGING.md`).
- Meets `< 300 MB` idle RAM target (`PERF-002`) and single-archive backup/export (`MEMORY-013`).

## 5. Trade-offs & Risks

- **Trade-off:** SQLite supports one writer at a time (mitigated by WAL mode, short transactions, and single-writer async queue).
- **Risk (`POC-02`):** Packaging precompiled `sqlite-vec` loadable extension reliably inside Python 3.12+ on Ubuntu 24.04 (`sqlite3.enable_load_extension` availability in system/pyenv Python).
- **Mitigation:** Verify `sqlite-vec` Python wheel loading in Phase 0; maintain a pure-NumPy/cosine fallback interface behind `VectorStoreAdapter` for small datasets (`< 10k` vectors) if extension loading fails on a custom Python build.

## 6. Future Migration Strategy

All queries sit behind repository interfaces (`ConversationRepo`, `MemoryRepo`, `VectorStoreAdapter`), permitting seamless migration to PostgreSQL + `pgvector` if a multi-device sync server edition is ever introduced.

## 7. Related Documents

- [DATABASE-ARCHITECTURE.md](../06-database/DATABASE-ARCHITECTURE.md) | [VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md) | [PHASE-00-POC.md](../14-roadmap/PHASE-00-POC.md)
