-- 0002_indexes_fts: from docs/06-database/INDEXING-STRATEGY.md.
-- FTS tokenizer uses plain unicode61 (no porter) so Hindi/Hinglish tokens match; see GAP-ANALYSIS (porter is English-only).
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
CREATE VIRTUAL TABLE messages_fts USING fts5(message_id UNINDEXED, content, tokenize='unicode61 remove_diacritics 2');
CREATE VIRTUAL TABLE memories_fts USING fts5(memory_id UNINDEXED, content, summary, tokenize='unicode61 remove_diacritics 2');
CREATE VIRTUAL TABLE document_chunks_fts USING fts5(chunk_id UNINDEXED, content, tokenize='unicode61 remove_diacritics 2');
CREATE VIRTUAL TABLE intel_items_fts USING fts5(item_id UNINDEXED, title, ai_summary, tokenize='unicode61 remove_diacritics 2');

-- Keep messages_fts in sync with messages.
CREATE TRIGGER messages_fts_ai AFTER INSERT ON messages BEGIN
  INSERT INTO messages_fts(message_id, content) VALUES (new.id, new.content);
END;
CREATE TRIGGER messages_fts_au AFTER UPDATE OF content ON messages BEGIN
  DELETE FROM messages_fts WHERE message_id = old.id;
  INSERT INTO messages_fts(message_id, content) VALUES (new.id, new.content);
END;
CREATE TRIGGER messages_fts_ad AFTER DELETE ON messages BEGIN
  DELETE FROM messages_fts WHERE message_id = old.id;
END;
