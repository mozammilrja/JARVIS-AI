-- Phase 5: memory proposal lifecycle (MEMORY-010) and FTS sync triggers for
-- memories, document chunks and intel items. vec0 rows have no FK support and are
-- removed by the service inside the same transaction as the base row (MEMORY-011).
ALTER TABLE memories ADD COLUMN status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','proposed'));
CREATE INDEX idx_memories_status ON memories(status, updated_at DESC);

CREATE TRIGGER memories_fts_ai AFTER INSERT ON memories BEGIN
  INSERT INTO memories_fts(memory_id, content, summary) VALUES (new.id, new.content, coalesce(new.summary, ''));
END;
CREATE TRIGGER memories_fts_au AFTER UPDATE OF content, summary ON memories BEGIN
  DELETE FROM memories_fts WHERE memory_id = old.id;
  INSERT INTO memories_fts(memory_id, content, summary) VALUES (new.id, new.content, coalesce(new.summary, ''));
END;
CREATE TRIGGER memories_fts_ad AFTER DELETE ON memories BEGIN
  DELETE FROM memories_fts WHERE memory_id = old.id;
END;

CREATE TRIGGER document_chunks_fts_ai AFTER INSERT ON document_chunks BEGIN
  INSERT INTO document_chunks_fts(chunk_id, content) VALUES (new.id, new.content);
END;
CREATE TRIGGER document_chunks_fts_ad AFTER DELETE ON document_chunks BEGIN
  DELETE FROM document_chunks_fts WHERE chunk_id = old.id;
END;

CREATE TRIGGER intel_items_fts_ai AFTER INSERT ON intel_items BEGIN
  INSERT INTO intel_items_fts(item_id, title, ai_summary) VALUES (new.id, new.title, coalesce(new.ai_summary, ''));
END;
CREATE TRIGGER intel_items_fts_au AFTER UPDATE OF title, ai_summary ON intel_items BEGIN
  DELETE FROM intel_items_fts WHERE item_id = old.id;
  INSERT INTO intel_items_fts(item_id, title, ai_summary) VALUES (new.id, new.title, coalesce(new.ai_summary, ''));
END;
CREATE TRIGGER intel_items_fts_ad AFTER DELETE ON intel_items BEGIN
  DELETE FROM intel_items_fts WHERE item_id = old.id;
END;
