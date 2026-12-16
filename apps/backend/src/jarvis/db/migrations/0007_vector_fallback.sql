-- POC-02 fallback: when sqlite-vec cannot be loaded (e.g. Python built without loadable
-- SQLite extensions) 0001 skips the vec0 tables. Create plain BLOB tables with the same
-- names and columns so embeddings are still stored and searched with NumPy. Where the
-- vec0 virtual tables exist these statements are no-ops.
CREATE TABLE IF NOT EXISTS memory_embeddings (
    memory_id TEXT PRIMARY KEY,
    embedding BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS document_chunk_embeddings (
    chunk_id TEXT PRIMARY KEY,
    embedding BLOB NOT NULL
);
