# Phase 5 — Personal Memory & RAG — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)  
**Phase ID:** `PHASE-05` | **Nominal Duration:** 4 weeks | **Task Effort:** 34.5 engineer-days | **Exit Gate:** `GATE-P05`

---

## 1. Objective

Deliver the four-tier personal memory (working, episodic, semantic, procedural), incremental document indexing, hybrid `sqlite-vec` + FTS5 retrieval with citations, privacy controls, and backup/restore — plus the RAG evaluation harness.

### 1.1 Goals

1. Memory tiers and preferences (`MEMORY-001`–`MEMORY-007`).
2. Incremental indexing and hybrid retrieval with citations (`MEMORY-008`, `MEMORY-009`, `PERF-010`, `AI-005`).
3. User control, retention, privacy and backup (`MEMORY-010`–`MEMORY-013`, `SEC-014`).
4. Deterministic AI/RAG evaluation harness (`TEST-005`).

## 2. Scope

### 2.1 In Scope

- `memory` backend domain, `VectorStoreAdapter` (sqlite-vec primary, NumPy fallback per `POC-02`).
- Memory screens `SCR-059`–`SCR-064`; conversation search `SCR-012`.

### 2.2 Out of Scope

- Cloud embedding providers by default (optional, consent-gated only).
- Repository code indexing (Phase 7, `DEV-001`) beyond generic document chunking.

## 3. Dependencies & Entry Criteria

| Dependency | Required State | Reference |
| :--- | :--- | :--- |
| **Phase 2 gate** | Conversations (`AI-003`), context manager (`AI-009`), embeddings via Ollama | [PHASE-02-AI-CORE.md](PHASE-02-AI-CORE.md) |
| **`POC-02`** | `sqlite-vec` loading strategy | [PHASE-00-POC.md](PHASE-00-POC.md) |
| **Memory/RAG spec** | Tiers, chunking, ranking | [MEMORY-ENGINE.md](../03-ai/MEMORY-ENGINE.md), [RAG-ARCHITECTURE.md](../03-ai/RAG-ARCHITECTURE.md), [VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md) |

## 4. Requirements Covered

Requirements whose target phase is **Phase 5** in the requirement catalogs (17 total). Requirements from other phases touched by a task are listed in §4.2.

### 4.1 Owned Requirements

| Requirement | Description | Priority | Tasks |
| :--- | :--- | :---: | :--- |
| `AI-005` | Provide full-text and semantic search across past conversations and messages. | P1 | `P05-T008`, `P05-T014` |
| `MEMORY-001` | Maintain session-scoped working memory (active task state, scratch variables, recent tool outputs). | P0 | `P05-T002` |
| `MEMORY-002` | Store episodic memory summarizing past interactions, decisions, and task outcomes with timestamps. | P1 | `P05-T003` |
| `MEMORY-003` | Store semantic memory for long-term user facts, preferences, and domain knowledge. | P0 | `P05-T004` |
| `MEMORY-004` | Store procedural memory capturing repeatable user patterns, preferred tool chains, and workflow recipes. | P2 | `P05-T005` |
| `MEMORY-005` | Index persistent conversation history for cross-session retrieval and continuity. | P0 | `P05-T008` |
| `MEMORY-006` | Persist structured personal preferences (coding style, response format, units, locale). | P0 | `P05-T004` |
| `MEMORY-007` | Maintain project-scoped knowledge profiles linked to local repository workspaces. | P0 | `P05-T009` |
| `MEMORY-008` | Incrementally index local documents (Markdown, code, PDF, TXT) into chunked embeddings. | P0 | `P05-T006` |
| `MEMORY-009` | Perform hybrid semantic (`sqlite-vec`) + keyword (FTS5) RAG search with source citations. | P0 | `P05-T007` |
| `MEMORY-010` | Automatically propose or extract candidate memories post-turn with confidence scoring and user visibility. | P1 | `P05-T010` |
| `MEMORY-011` | Allow users to inspect, edit, pin, and permanently delete any stored memory or indexed document. | P0 | `P05-T011`, `P05-T014` |
| `MEMORY-012` | Enforce configurable TTL retention policies and sensitive-data exclusion patterns (keys, SSNs, private folders). | P0 | `P05-T012` |
| `MEMORY-013` | Support full local JSON/Markdown export and encrypted or checksummed SQLite backup and restore. | P0 | `P05-T013` |
| `SEC-014` | Provide explicit privacy controls (sensitive app exclusions, offline-only lock, instant memory/history purge, PII scrubbing). | P0 | `P05-T012` |
| `PERF-010` | Configure SQLite WAL mode, targeted B-tree/FTS5/vec0 indexes, and incremental file-hash document indexing. | P0 | `P05-T001`, `P05-T006` |
| `TEST-005` | Maintain deterministic AI evaluation harnesses for tool-calling accuracy, structured output validity, and RAG recall/faithfulness. | P1 | `P05-T015` |

### 4.2 Cross-Phase Requirements Touched

None.

## 5. Task Breakdown

Estimates are ideal engineer-days (`d`) for one engineer and exclude review latency. All statuses start at `NOT_STARTED`; live status is maintained only in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md).

| Task ID | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `P05-T001` | Memory/document schema migrations: memory tables, `memory_embeddings` `vec0`, FTS5 virtual tables, indexes | `database` | `PERF-010` | P0 | 2 d |
| `P05-T002` | Working memory (session task state, scratch variables, recent tool outputs) | `memory` | `MEMORY-001` | P0 | 1.5 d |
| `P05-T003` | Episodic memory summaries with timestamps and outcomes | `memory` | `MEMORY-002` | P1 | 2 d |
| `P05-T004` | Semantic memory facts + structured preferences (style, format, units, locale) | `memory` | `MEMORY-003`, `MEMORY-006` | P0 | 2 d |
| `P05-T005` | Procedural memory (patterns, tool chains, recipes) | `memory` | `MEMORY-004` | P2 | 2 d |
| `P05-T006` | Incremental document indexer (Markdown, code, PDF, TXT) with file-hash change detection and bounded workers | `memory` | `MEMORY-008`, `PERF-010` | P0 | 3 d |
| `P05-T007` | Hybrid retrieval (`sqlite-vec` + FTS5) with re-ranking and source citations | `memory` | `MEMORY-009` | P0 | 3 d |
| `P05-T008` | Cross-session conversation index and full-text + semantic conversation search | `memory` | `MEMORY-005`, `AI-005` | P0 | 2 d |
| `P05-T009` | Project-scoped knowledge profiles linked to workspaces | `memory` | `MEMORY-007` | P0 | 2 d |
| `P05-T010` | Post-turn memory extraction proposals with confidence and user visibility | `memory` | `MEMORY-010` | P1 | 2 d |
| `P05-T011` | Inspect/edit/pin/delete with atomic row + vector removal | `memory` | `MEMORY-011` | P0 | 2 d |
| `P05-T012` | Retention TTLs, sensitive-pattern exclusions, offline-only lock, instant purge, PII scrubbing | `security` | `MEMORY-012`, `SEC-014` | P0 | 3 d |
| `P05-T013` | JSON/Markdown export and checksummed/encrypted backup + restore | `memory` | `MEMORY-013` | P0 | 2 d |
| `P05-T014` | Memory UI `SCR-059`–`SCR-064` and conversation search `SCR-012` | `frontend` | `MEMORY-011`, `AI-005` | P0 | 3 d |
| `P05-T015` | AI/RAG evaluation harness: recall@k, faithfulness, citation accuracy, tool-call accuracy (deterministic replay) | `testing` | `TEST-005` | P1 | 3 d |

## 6. Deliverables

1. Working memory/RAG pipeline used by the conversation engine.
2. Privacy and backup controls in UI.
3. Baseline RAG evaluation report in [AI-EVALUATION-PLAN.md](../12-testing/AI-EVALUATION-PLAN.md) format.

## 7. Acceptance & Exit Gate (`GATE-P05`)

The phase exits only when **every** check below is satisfied and evidenced (CI run link, benchmark log, or signed checklist). Statuses follow the Definition of Done in [CLAUDE.md](../../CLAUDE.md) §8.

| Check | Criterion |
| :--- | :--- |
| `G05-01` | `AC-MEMORY-01` – `AC-MEMORY-03` pass. |
| `G05-02` | `TEST-005` harness green in CI with deterministic fixtures ([TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md) Phase 5 gate). |
| `G05-03` | Purge and delete verified to remove rows, vectors and FTS entries (no orphan embeddings). |
| `G05-04` | All Phase 5 tasks `VERIFIED` in the tracker. |

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| Embedding model change invalidates vectors | Retrieval quality collapse | Store model id per vector; background re-embed migration |
| Indexing large corpora on battery | Thermal/CPU spikes | Battery-aware throttling ([HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md)) |
| Sensitive data captured into memory | Privacy breach | Exclusion patterns, extraction proposals require visibility, purge controls |

## 9. Related Documents

- [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) | [TASK-BACKLOG.md](TASK-BACKLOG.md) | [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) | Previous: [PHASE-04-DESKTOP-SYSTEM.md](PHASE-04-DESKTOP-SYSTEM.md) | Next: [PHASE-06-VISION.md](PHASE-06-VISION.md)
- [MEMORY-ENGINE.md](../03-ai/MEMORY-ENGINE.md) | [RAG-ARCHITECTURE.md](../03-ai/RAG-ARCHITECTURE.md) | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) | [BACKUP-RESTORE.md](../06-database/BACKUP-RESTORE.md) | [INDEXING-STRATEGY.md](../06-database/INDEXING-STRATEGY.md) | [DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
