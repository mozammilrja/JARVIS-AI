# Memory Engine Specification — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the 4-tier Personal Memory engine (`apps/backend/src/jarvis/memory/`) that lets JARVIS AI remember what matters across sessions, entirely locally, while keeping every stored fact inspectable, editable, and deletable by the user: working, episodic, semantic, and procedural memory; post-turn candidate extraction with confidence scoring; ranked retrieval; retention/TTL; and sensitive-data exclusion (`MEMORY-001`–`MEMORY-007`, `MEMORY-010`–`MEMORY-013`, `SEC-014`).

## 2. Scope

- **In Scope:** `MemoryService` tier semantics, `memories` / `memory_embeddings` / `memories_fts` usage, write paths (user-authored, agent-proposed, auto-extracted), `MemoryExtractor` scoring and thresholds, retrieval scoring, pinning, project-scoped memories (`workspace_id`), retention sweeps, exclusion filters, deletion guarantees, export/backup hooks.
- **Out of Scope:** Document indexing and chunk retrieval ([RAG-ARCHITECTURE.md](RAG-ARCHITECTURE.md)); vector index internals ([VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md)); backup archive format ([BACKUP-RESTORE.md](../06-database/BACKUP-RESTORE.md)).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Functional Requirements** | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `MEMORY-001`–`MEMORY-013`, `AI-005` |
| **Database Schema** | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md), [INDEXING-STRATEGY.md](../06-database/INDEXING-STRATEGY.md) | `memories`, `memory_embeddings` (`float[768]`), `memories_fts`, `messages_fts` |
| **Vector Search** | [VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md) | `nomic-embed-text`, KNN, RRF `k=60`, NumPy fallback |
| **Agent Registry** | [AGENT-REGISTRY.md](AGENT-REGISTRY.md) | `memory_agent` tools: `memory.search`, `memory.store_candidate`, `memory.update_or_pin`, `memory.delete` |
| **Privacy** | [DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md), [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | Retention, instant wipe, `POL-14` bulk purge |
| **REST API** | [REST-API-SPECIFICATION.md](../07-api/REST-API-SPECIFICATION.md) | `/api/v1/memories*`, `/api/v1/memory/backup` |
| **UI Screens** | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) | `SCR-059`–`SCR-064` |

## 4. Component Responsibilities

### 4.1 Tier Model

| Tier (`memory_type`) | Requirement | Content | Lifetime | Persisted? |
| :--- | :--- | :--- | :--- | :--- |
| `working` | `MEMORY-001` | Active task state, plan, scratch variables, recent tool outputs | Turn/session; held in `OrchestratorState` | Only if the user pins it or a session is suspended (then `expires_at = now + 24h`) |
| `episodic` | `MEMORY-002` | Dated summaries of interactions, decisions, outcomes ("On 12 Dec, migrated repo X to Python 3.12") | Default TTL `180 days`, configurable | Yes |
| `semantic` | `MEMORY-003`, `MEMORY-006`, `MEMORY-007` | Durable facts and preferences ("prefers pnpm", "uses UTC+5:30", project conventions) | No TTL by default | Yes |
| `procedural` | `MEMORY-004` | Repeatable patterns and recipes ("release = bump version → changelog → tag → push") | No TTL; decays in ranking if unused | Yes |

Project-scoped knowledge (`MEMORY-007`) uses `memories.workspace_id` referencing `dev_workspaces`; retrieval inside a workspace boosts matching rows and excludes other workspaces' project memories unless explicitly requested.

### 4.2 Modules

| Component | Responsibility |
| :--- | :--- |
| **`MemoryService`** | CRUD, pin, tier transitions, retrieval API used by tools and `ContextManager`; single entry point for writes (single-writer queue). |
| **`MemoryExtractor`** | Post-turn async job (`AI-ENGINE.md` §4.1) that proposes candidate memories from the completed turn using a structured-output call on the warm local model. |
| **`SensitiveDataFilter`** | Rejects or redacts content matching exclusion patterns before embedding or storage (`MEMORY-012`). |
| **`MemoryRetriever`** | Hybrid retrieval over `memories_fts` + `memory_embeddings`, fused with RRF and re-scored (§4.4). |
| **`RetentionSweeper`** | Hourly job deleting expired rows (`expires_at < now`) and their vectors in one transaction. |
| **`EpisodicSummarizer`** | Daily job that rolls a day's conversations into ≤ 5 episodic entries per conversation cluster. |

### 4.3 Write Paths & Candidate Scoring (`MEMORY-010`)

`MemoryExtractor` emits `MemoryCandidate {memory_type, content, summary, confidence, importance, evidence_message_ids[], workspace_id?}`. Confidence is the model-reported score multiplied by deterministic modifiers:

| Modifier | Effect |
| :--- | :--- |
| User stated it explicitly in first person ("I prefer…", "remember that…") | `× 1.0`, floor `0.9` |
| Inferred from behavior / tool usage | `× 0.7` |
| Derived from untrusted content (web, email, OCR, MCP) | Capped at `0.4` — never auto-stored |
| Contradicts an existing pinned memory | Capped at `0.5`; surfaced as conflict |

| Final Confidence | Action | Visibility |
| :--- | :--- | :--- |
| `≥ 0.85` | Auto-store (`confidence` recorded) | Toast "Remembered: …" with Undo; listed in `SCR-059` |
| `0.50 – 0.85` | Stored as **pending candidate**: `confidence < 1.0`, `expires_at = now + 7 days` | Review queue in `SCR-062`; approve sets `confidence = 1.0`, clears `expires_at` |
| `< 0.50` | Discarded | Counted in debug metrics only |

User-authored memories (`SCR-062`, "remember …" commands) always store with `confidence = 1.0`. Writes require the `memory.store_candidate` / `memory.update_or_pin` tools (`Medium`) or the REST API.

**Deduplication:** before insert, cosine similarity `≥ 0.92` against an existing memory of the same type merges (updates `updated_at`, keeps the higher confidence, appends evidence) instead of inserting.

### 4.4 Retrieval & Ranking

1. Query embedding via `nomic-embed-text` (768-dim) and FTS5 BM25 query (`memories_fts`).
2. KNN top-20 + FTS top-20 fused with RRF (`k = 60`) per [VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md).
3. Re-score: `score = rrf × (1 + 0.5·is_pinned) × (0.6 + 0.04·importance) × recency_decay × confidence`, where `recency_decay = 0.5^(age_days / half_life)` with `half_life = 30` (episodic), `365` (semantic/procedural).
4. Filter: workspace scope, `expires_at`, excluded tiers per agent, `confidence ≥ 0.5`.
5. Return top-K (default `6`) to `ContextManager` slot 5/8 with provenance (`source_conversation_id`).

### 4.5 Sensitive-Data Exclusion (`MEMORY-012`, `SEC-014`)

- **Pattern rejects:** API keys (`sk-*`, `AIza*`, `ghp_*`, `xox*`), private keys (`-----BEGIN … PRIVATE KEY-----`), JWT/bearer tokens, passwords in `key=value` form, credit-card numbers (Luhn-valid), Aadhaar/SSN-shaped IDs.
- **Source rejects:** content originating from excluded apps (`approved_applications.is_vision_excluded = 1`), user-configured private folders, and incognito/private browser contexts.
- **Topic opt-outs:** user can disable extraction categories (health, finance, relationships) in `SCR-063`.
- Rejections are logged as counts only (no content) in `audit_logs`.

### 4.6 Deletion & Export Guarantees (`MEMORY-011`, `MEMORY-013`)

- `DELETE /api/v1/memories/{memory_id}` removes the `memories` row, its `memory_embeddings` vector, and its `memories_fts` entry in **one transaction** (`AC-MEMORY-02`).
- Bulk wipe (tier, workspace, or all) is `Critical` under `POL-14` with explicit confirmation in `SCR-063`.
- Export produces JSON + Markdown per tier; backup integrates with `POST /api/v1/memory/backup` ([BACKUP-RESTORE.md](../06-database/BACKUP-RESTORE.md)).

## 5. Data Flow

```mermaid
flowchart TB
    Turn["Completed Turn"] --> Ext["MemoryExtractor\n(structured output, local model)"]
    Ext --> Filter["SensitiveDataFilter"]
    Filter -- "Rejected" --> Drop["Discard (count only)"]
    Filter --> Score{"Confidence"}
    Score -- ">= 0.85" --> Store["MemoryService.insert\n(dedupe >= 0.92 cosine)"]
    Score -- "0.50-0.85" --> Pending["Pending candidate\n(expires_at +7d) -> SCR-062"]
    Score -- "< 0.50" --> Drop
    Store --> DB[("memories + memory_embeddings + memories_fts")]
    Pending --> DB
    Query["memory.search / ContextManager"] --> Ret["MemoryRetriever\nFTS5 + KNN -> RRF -> re-score"]
    DB --> Ret
    Ret --> Ctx["Top-K with provenance"]
    Sweep["RetentionSweeper (hourly)"] --> DB
```

## 6. Error Handling

- **Embedding model unavailable:** memory is stored with FTS only and queued for embedding (`embedding_pending` tracked in an in-memory queue rebuilt at startup by scanning rows lacking vectors); retrieval degrades to BM25.
- **Dimension mismatch:** refuses mixed vector spaces; triggers re-index job (`MODEL-ROUTING.md` §6).
- **Extractor output invalid:** standard 2-attempt repair; on failure the turn simply yields no candidates.
- **Write contention:** single-writer queue serializes writes; extractor jobs are bounded (`max 2` concurrent, `PERF-009`).

## 7. Security & Performance Considerations

- **Memory is trusted only when user-authored or user-approved.** Auto-stored memories are rendered in prompts as user facts but labelled `auto`; anything derived from untrusted content is never auto-stored (`SEC-007`).
- **No cloud by default.** Embeddings and extraction run locally; cloud extraction requires `POL-11` consent.
- **Prompt cost.** Retrieved memories are capped by the context slot (≤ 8%) and summarized form (`summary`) is preferred over `content` when present.
- **Latency target.** Memory retrieval `< 50 ms` p95 for ≤ 50k memories on baseline hardware (`PERF-005`).

## 8. Edge Cases

- **Contradictory facts** ("I use npm" vs. pinned "I use pnpm"): new candidate is pending with conflict badge; the pinned memory remains authoritative until the user resolves it.
- **Memory referencing a deleted workspace:** `workspace_id` retained as historical tag; excluded from active project retrieval.
- **Restored backup with different embedding model:** restore succeeds; vectors are rebuilt by the re-index job.
- **Offline Lock + cloud-routed conversation:** extraction still runs locally.

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-MEMORY-01`, `AC-MEMORY-02`, `AC-MEMORY-03` in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Testing:** `TC-INT-07` (hybrid search), `TC-INT-08` (backup/restore) in [INTEGRATION-TEST-PLAN.md](../12-testing/INTEGRATION-TEST-PLAN.md); `TC-E2E-08` in [E2E-TEST-PLAN.md](../12-testing/E2E-TEST-PLAN.md); extraction precision and exclusion-filter suites in [AI-EVALUATION.md](AI-EVALUATION.md) (`TEST-002`, `TEST-005`).

## 10. Related Documents

- [RAG-ARCHITECTURE.md](RAG-ARCHITECTURE.md) | [CONTEXT-MANAGEMENT.md](CONTEXT-MANAGEMENT.md) | [VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md) | [DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md) | [BACKUP-RESTORE.md](../06-database/BACKUP-RESTORE.md) | [AGENT-REGISTRY.md](AGENT-REGISTRY.md)
