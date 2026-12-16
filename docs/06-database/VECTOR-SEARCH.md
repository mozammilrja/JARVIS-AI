# Vector Search Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify local vector embedding storage, KNN similarity querying, embedding model dimension standardization, and hybrid Reciprocal Rank Fusion (RRF) using `sqlite-vec`.

## 2. Vector Virtual Tables & Dimensions

- **Default Local Embedding Model:** `nomic-embed-text` via Ollama (`768` dimensions, normalized float32).
- **Virtual Tables:**
  - `memory_embeddings(memory_id TEXT PRIMARY KEY, embedding float[768])`
  - `document_chunk_embeddings(chunk_id TEXT PRIMARY KEY, embedding float[768])`
- **Dimension Safety:** Switching to an embedding model with different dimensions triggers a tracked re-indexing job on `knowledge_documents` and `memories` rather than mixing incompatible vector spaces.

## 3. Hybrid Search & Reciprocal Rank Fusion (RRF)

```mermaid
flowchart LR
    Query["User Query"] --> Embed["Local Embedding (Ollama)"]
    Query --> FTS["FTS5 BM25 Keyword Match"]
    Embed --> KNN["sqlite-vec KNN Top-20"]
    KNN --> RRF["Reciprocal Rank Fusion (k=60)"]
    FTS --> RRF
    RRF --> Filter["Filter by Scope, Retention & Exclusions"]
    Filter --> TopK["Top-K Grounded Context Chunks"]
```

## 4. Fallback & POC Gate (`POC-02`)

- **Primary:** `sqlite-vec` C extension loaded via `sqlite_vec.load(conn)`.
- **Fallback Adapter:** If a user's Python runtime disables `enable_load_extension`, `VectorStoreAdapter` falls back cleanly to an in-memory NumPy cosine index loaded lazily from serialized BLOB vectors for datasets under `25,000` chunks and alerts the user in `SCR-086`.

## 5. Related Documents

- [ADR-003-SQLITE.md](../15-decisions/ADR-003-SQLITE.md) | [RAG-ARCHITECTURE.md](../03-ai/RAG-ARCHITECTURE.md) | [PHASE-00-POC.md](../14-roadmap/PHASE-00-POC.md)
