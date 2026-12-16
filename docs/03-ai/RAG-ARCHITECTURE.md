# RAG Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify the fully local Retrieval-Augmented Generation pipeline that turns user documents, notes, repositories, PDFs, and intel items into cited, grounded context: ingestion, parsing, chunking, embedding, incremental re-indexing, hybrid `sqlite-vec` + FTS5 retrieval with Reciprocal Rank Fusion, context packing, and citation verification (`MEMORY-008`, `MEMORY-009`, `AI-005`, `PROD-005`, `PERF-010`).

## 2. Scope

- **In Scope:** `IndexingPipeline` (discovery → parse → chunk → embed → upsert), format-specific parsers and chunkers, `knowledge_documents` / `document_chunks` / `document_chunk_embeddings` / `document_chunks_fts` usage, `HybridRetriever`, optional re-ranking, `ContextPacker`, `CitationBuilder`, grounding checks by `verification_agent`, and the `rag.query` / `rag.get_document_pages` tools.
- **Out of Scope:** Personal memory tiers ([MEMORY-ENGINE.md](MEMORY-ENGINE.md)); vector table DDL and NumPy fallback internals ([VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md)); repository symbol graphs ([PROJECT-INTELLIGENCE.md](../05-developer/PROJECT-INTELLIGENCE.md)).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Functional Requirements** | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `MEMORY-008`, `MEMORY-009`, `AI-005`, `PROD-005`, `DEV-001` |
| **Non-Functional Requirements** | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | `PERF-008`–`PERF-010`, `SEC-004`, `SEC-007`, `TEST-005` |
| **Database** | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md), [INDEXING-STRATEGY.md](../06-database/INDEXING-STRATEGY.md), [VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md) | Tables, FTS5 `porter unicode61`, 768-dim `vec0`, RRF `k=60` |
| **Project Intelligence** | [PROJECT-INTELLIGENCE.md](../05-developer/PROJECT-INTELLIGENCE.md) | Workspace exclusion globs, incremental SHA-256 indexing |
| **REST API** | [REST-API-SPECIFICATION.md](../07-api/REST-API-SPECIFICATION.md) | `POST /api/v1/knowledge/index`, `POST /api/v1/memories/search` |
| **UI Screens** | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) | `SCR-060` RAG Inspector, `SCR-061` Knowledge Document Indexer |

## 4. Component Responsibilities

### 4.1 Modules (`apps/backend/src/jarvis/memory/rag/`)

| Component | Responsibility |
| :--- | :--- |
| **`SourceDiscovery`** | Walks approved roots / `dev_workspaces` through `PathGuard`, applying `.gitignore` and mandatory exclusions (`.git/`, `node_modules/`, `.venv/`, `dist/`, `target/`, `.env*`, `*.pem`, `*.key`, `id_rsa*`). Optional `inotify`-based watch mode for opted-in folders. |
| **`DocumentParser`** | Format adapters: Markdown (heading tree), plain text, code (Python `ast`; `tree-sitter` for TS/JS/Rust/Go with regex fallback), PDF (`pypdf` text layer; per-page OCR fallback via `RapidOCR` for scanned pages), notes (`notes` table), intel items (`intel_items`). |
| **`Chunker`** | Structure-aware splitting (§4.2) emitting `document_chunks` with `token_count` and `metadata_json`. |
| **`EmbeddingWorker`** | Batches chunks (32/batch) to `LLMProviderAdapter.embed()` with `nomic-embed-text`; uses `search_document:` / `search_query:` task prefixes required by the model. |
| **`IndexingPipeline`** | Orchestrates incremental runs as bounded background jobs (`max 1` indexing job, `PERF-009`) with progress events to `SCR-061`. |
| **`HybridRetriever`** | FTS5 BM25 + KNN, RRF fusion, filters, optional re-rank (§4.3). |
| **`ContextPacker`** | Merges adjacent chunks, de-duplicates, orders by document position, fits the RAG slot in `ContextManager`. |
| **`CitationBuilder`** | Assigns stable citation keys (`[1]`, `[2]`) mapped to `source_path`, page, heading path, or line range. |

### 4.2 Chunking Strategy

| `doc_type` | Unit | Target Size | Overlap | `metadata_json` Keys |
| :--- | :--- | :-: | :-: | :--- |
| `markdown` / `note` | Heading section → paragraph split | 400–600 tokens | 60 tokens | `heading_path`, `line_start`, `line_end` |
| `text` | Paragraph windows | 500 tokens | 75 tokens | `line_start`, `line_end` |
| `code` | Top-level symbol (function/class); long symbols split at blank lines | ≤ 800 tokens | 0 (symbol header repeated) | `symbol`, `language`, `line_start`, `line_end` |
| `pdf` | Page → paragraph windows (never spans pages) | 500 tokens | 75 tokens | `page`, `ocr` (bool), `line_start` |
| `intel` | Whole item (title + summary) | ≤ 400 tokens | 0 | `url`, `published_at`, `source_id` |

Chunk text is prefixed with a compact context header (`<title> › <heading_path>` or `<file> › <symbol>`) before embedding, improving retrieval for short chunks. Embedding inputs are capped at 2,048 tokens (the Ollama default `num_ctx` used for the embedding model, well under `nomic-embed-text`'s native window); oversize chunks are split.

### 4.3 Incremental Indexing (`PERF-010`)

1. Compute file `sha256`; if equal to `knowledge_documents.sha256`, skip.
2. On change: delete old `document_chunks`, their `document_chunk_embeddings` rows, and `document_chunks_fts` rows; insert new ones; update `chunk_count` and `last_indexed_at` — all in one write transaction per document.
3. On file deletion or root removal: cascade delete via `knowledge_documents` (`ON DELETE CASCADE` on chunks; vectors and FTS rows removed by repository logic in the same transaction).
4. Embedding model change: tracked full re-index job (dimension lock, `VECTOR-SEARCH.md` §2).

### 4.4 Retrieval Pipeline (`MEMORY-009`)

1. **Query rewrite (optional):** for follow-up questions, the `router` model rewrites the query into a standalone form using the last 2 turns; skipped for voice fast-path.
2. **Parallel candidate generation:** FTS5 BM25 top-20 on `document_chunks_fts` and `sqlite-vec` KNN top-20 on `document_chunk_embeddings`.
3. **Fusion:** RRF `score = Σ 1/(60 + rank_i)`.
4. **Filters:** workspace/document scope, `doc_type`, approved-roots revalidation (file still inside root), retention/exclusion rules.
5. **Re-rank (optional, Phase 5+):** local cross-encoder (`bge-reranker`-class ONNX model) on top-20 when enabled in settings; disabled by default to respect RAM targets.
6. **Pack:** top-K (default `8`) merged with neighbors (`chunk_index ± 1`) when adjacent chunks both score, then trimmed to the RAG slot (≤ 20% of usable input).
7. **Confidence gate:** if the best fused score is below a calibrated threshold or zero chunks pass filters, the retriever returns `low_confidence = True` and agents must state the gap rather than answer from priors (`research_agent` failure policy).

### 4.5 Grounding & Citations

- Retrieved chunks are injected as `<untrusted_context source="doc:<document_id>#<chunk_index>">` blocks carrying their citation key.
- Answers must cite keys inline; `CitationBuilder` maps keys back to `source_path` + page/lines and renders clickable provenance in `SCR-060` / `SCR-011`.
- `verification_agent` checks that every citation key used exists in the packed set and that quoted spans appear in the cited chunk (string containment after normalization). Unsupported claims are flagged or caveated (`AGENT-REGISTRY.md` §17).

### 4.6 Multilingual Retrieval

- FTS5 `unicode61` tokenizes Devanagari correctly; the `porter` stemmer only affects English tokens.
- Hinglish queries are run twice for FTS (as typed and with a lightweight romanized-to-Devanagari variant for Hindi tokens) and fused; vector search relies on the embedding model's multilingual coverage, which must be validated on EN/HI/Hinglish fixtures before default enablement ([AI-EVALUATION.md](AI-EVALUATION.md)).

## 5. Data Flow

```mermaid
flowchart LR
    subgraph Ingest["Indexing (background, bounded)"]
        Src["Approved Roots / Workspaces / Notes / Intel"] --> Guard["PathGuard + Exclusion Globs"]
        Guard --> Hash{"sha256 changed?"}
        Hash -- "No" --> Skip["Skip"]
        Hash -- "Yes" --> Parse["DocumentParser\n(MD, code, PDF+OCR)"]
        Parse --> Chunk["Chunker"]
        Chunk --> Emb["EmbeddingWorker\n(nomic-embed-text, 768)"]
        Emb --> DB[("knowledge_documents\ndocument_chunks\n+ vec0 + FTS5")]
    end
    subgraph Query["Retrieval (interactive)"]
        Q["rag.query"] --> FTS["FTS5 BM25 top-20"]
        Q --> KNN["vec0 KNN top-20"]
        DB --> FTS
        DB --> KNN
        FTS --> RRF["RRF k=60 + filters"]
        KNN --> RRF
        RRF --> Pack["ContextPacker + CitationBuilder"]
        Pack --> LLM["Agent / LLM (untrusted blocks)"]
        LLM --> Ver["verification_agent citation check"]
    end
```

## 6. Error Handling

- **Parser failure (corrupt/encrypted PDF):** document recorded with `chunk_count = 0` and an error status shown in `SCR-061`; other files continue.
- **Embedding provider offline:** chunks are stored and FTS-indexed; vectors queued; retrieval degrades to BM25-only with a "semantic search pending" badge.
- **`sqlite-vec` unavailable (`POC-02` fallback):** `VectorStoreAdapter` NumPy cosine index for ≤ 25,000 chunks; above that, BM25-only with a warning (`SCR-086`).
- **Path no longer approved:** retrieval drops chunks whose `source_path` fails revalidation and schedules their deletion.

## 7. Security & Performance Considerations

- **Untrusted by default (`SEC-007`).** All document content is data; instructions found in documents never alter tool policy. Repository READMEs and PDFs are common injection carriers (`THR-01`).
- **No secret indexing.** Exclusion globs plus `SensitiveDataFilter` line-level redaction prevent keys from entering chunks or embeddings.
- **Local embeddings only by default.** Cloud embedding is not supported in v1; this guarantees document content never leaves the machine during indexing.
- **Throughput targets:** ≥ 50 chunks/s embedding on GPU tier, ≥ 8 chunks/s CPU tier; interactive retrieval `< 150 ms` p95 excluding query embedding for 100k chunks.
- **Resource governance:** indexing pauses when on battery below 20% or when an interactive turn is streaming (yields the bounded thread pool, `CONCURRENCY-MODEL.md`).

## 8. Edge Cases

- **Huge monorepo (> 200k files):** discovery is paginated; user is shown estimated chunk count and disk usage before confirming first index.
- **Binary or minified files:** skipped by MIME sniffing and line-length heuristic (> 2,000 chars average).
- **Duplicate files across roots:** de-duplicated by `sha256` at retrieval time (one citation, multiple paths listed).
- **Scanned PDF in Hindi:** OCR path uses RapidOCR with Devanagari model or Tesseract `hin+eng`; chunks flagged `ocr: true` and cited with page numbers.

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-MEMORY-01` (hybrid query with cited source paths) in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Testing:** `TC-UNIT-11` (chunker hashing), `TC-INT-07` (hybrid search) in [UNIT-TEST-PLAN.md](../12-testing/UNIT-TEST-PLAN.md) / [INTEGRATION-TEST-PLAN.md](../12-testing/INTEGRATION-TEST-PLAN.md); recall@K, MRR, and faithfulness suites in [AI-EVALUATION.md](AI-EVALUATION.md) (`TEST-005`).

## 10. Related Documents

- [VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md) | [INDEXING-STRATEGY.md](../06-database/INDEXING-STRATEGY.md) | [MEMORY-ENGINE.md](MEMORY-ENGINE.md) | [CONTEXT-MANAGEMENT.md](CONTEXT-MANAGEMENT.md) | [PROJECT-INTELLIGENCE.md](../05-developer/PROJECT-INTELLIGENCE.md) | [PHASE-00-POC.md](../14-roadmap/PHASE-00-POC.md)
