# Indexing Strategy — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define relational B-tree indexes, FTS5 full-text search virtual tables, and `sqlite-vec` vector indexes ensuring `< 100 ms` local API query latency (`PERF-005`, `PERF-010`).

## 2. Relational B-Tree Indexes

```sql
CREATE INDEX idx_messages_convo_created ON messages(conversation_id, created_at);
CREATE INDEX idx_usage_created_provider ON ai_usage_logs(created_at, provider_id);
CREATE INDEX idx_memories_type_updated ON memories(memory_type, updated_at DESC);
CREATE INDEX idx_memories_expires ON memories(expires_at) WHERE expires_at IS NOT NULL;
CREATE INDEX idx_doc_chunks_doc_idx ON document_chunks(document_id, chunk_index);
CREATE INDEX idx_workflow_runs_status ON workflow_runs(status, started_at DESC);
CREATE INDEX idx_approval_status_req ON approval_requests(status, requested_at DESC);
CREATE INDEX idx_audit_created_actor ON audit_logs(created_at DESC, actor);
CREATE INDEX idx_metrics_recorded_at ON system_metrics_snapshots(recorded_at DESC);
CREATE INDEX idx_intel_items_pub ON intel_items(published_at DESC, is_bookmarked);
CREATE INDEX idx_tasks_status_due ON tasks_reminders(status, due_at);
```

## 3. FTS5 Full-Text Indexes

Full-text search combines with `sqlite-vec` for hybrid RAG (`MEMORY-009`, `AI-005`):
```sql
CREATE VIRTUAL TABLE messages_fts USING fts5(message_id UNINDEXED, content, tokenize='porter unicode61');
CREATE VIRTUAL TABLE memories_fts USING fts5(memory_id UNINDEXED, content, summary, tokenize='porter unicode61');
CREATE VIRTUAL TABLE document_chunks_fts USING fts5(chunk_id UNINDEXED, content, tokenize='porter unicode61');
CREATE VIRTUAL TABLE intel_items_fts USING fts5(item_id UNINDEXED, title, ai_summary, tokenize='porter unicode61');
```
Synchronized via repository transactions (or SQLite `AFTER INSERT/UPDATE/DELETE` triggers) to prevent index drift.

## 4. Maintenance & Optimization

- Periodic `PRAGMA optimize;` on clean shutdown and weekly `ANALYZE`.
- Incremental SHA-256 checks on `knowledge_documents` skip unchanged files completely (`PERF-010`).

## 5. Related Documents

- [DATABASE-SCHEMA.md](DATABASE-SCHEMA.md) | [VECTOR-SEARCH.md](VECTOR-SEARCH.md) | [RAG-ARCHITECTURE.md](../03-ai/RAG-ARCHITECTURE.md)
