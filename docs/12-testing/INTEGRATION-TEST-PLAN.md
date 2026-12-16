# Integration Test Plan — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Verify cross-module contracts, REST API endpoints (`/api/v1/*`), WebSocket event streaming (`/ws/v1/events`), SQLite WAL + FTS5 + `sqlite-vec` persistence, schema migrations, backup/restore integrity, OS adapter fallbacks, and local/cloud LLM adapter wiring (`TEST-002`, `API-001`–`API-008`).

## 2. Scope

- **In Scope:**
  - FastAPI application lifecycle (`lifespan`), dependency container, middleware, and all 50 REST operations in `OPENAPI.yaml` tested via `pytest` + `httpx.AsyncClient`.
  - Bidirectional WebSocket handshake, topic subscription, ping/pong, backpressure dropping, and cancellation frames.
  - Real SQLite temporary databases with WAL pragmas, forward-only `MigrationRunner`, SHA-256 checksum validation, `sqlite-vec` / NumPy fallback vector queries, and `.tar.zst`/`.zip` backup + restore.
  - Mocked HTTP/CLI integration for Ollama, Cloud LLM SDKs, Docker Engine adapter, Git adapter, MCP `stdio` server lifecycle, and RSS/API aggregator rate-limiting (`429`/`Retry-After`).
- **Out of Scope:**
  - Live Tauri browser window DOM rendering (covered in [E2E-TEST-PLAN.md](E2E-TEST-PLAN.md)).
  - Adversarial exploit payloads (covered in [SECURITY-TEST-PLAN.md](SECURITY-TEST-PLAN.md)).

## 3. Dependencies

- [TESTING-STRATEGY.md](TESTING-STRATEGY.md) (`TEST-002`)
- [REST-API-SPECIFICATION.md](../07-api/REST-API-SPECIFICATION.md) & [OPENAPI.yaml](../07-api/OPENAPI.yaml)
- [WEBSOCKET-SPECIFICATION.md](../07-api/WEBSOCKET-SPECIFICATION.md)
- [API-ERROR-CATALOG.md](../07-api/API-ERROR-CATALOG.md)
- [DATABASE-ARCHITECTURE.md](../06-database/DATABASE-ARCHITECTURE.md)
- [MIGRATION-STRATEGY.md](../06-database/MIGRATION-STRATEGY.md)
- [BACKUP-RESTORE.md](../06-database/BACKUP-RESTORE.md)
- [CONCURRENCY-MODEL.md](../02-architecture/CONCURRENCY-MODEL.md)

## 4. Integration Test Matrix (`TC-INT-01` – `TC-INT-16`)

| Test Case ID | Subsystem Boundary | Scenario & Verification Assertions | Mapped IDs |
| :--- | :--- | :--- | :--- |
| `TC-INT-01` | FastAPI Health & Auth Middleware | `GET /api/v1/health` succeeds unauthenticated; `GET /api/v1/ready` & all `/api/v1/*` routes reject missing/invalid bearer token with `401 ERR_AUTH_UNAUTHORIZED` and bad `Host`/Origin with `403`. | `TEST-002`, `API-006`, `API-008`, `SEC-008` |
| `TC-INT-02` | OpenAPI Contract & Error Envelope | Validates all 50 REST routes against `OPENAPI.yaml` response schemas, pagination envelopes, and canonical `ERR_*` JSON structures (`code`, `message`, `correlation_id`, `recoverable`). | `TEST-002`, `API-001`, `API-002`, `API-004` |
| `TC-INT-03` | WebSocket Auth, Streaming & Cancel | Connects to `/ws/v1/events`, authenticates within `2.0s` (`auth.ok`), subscribes to `chat.*`, streams mock LLM tokens from `POST /conversations/{id}/messages`, and verifies `chat.cancel` halts stream cleanly. | `TEST-002`, `API-003`, `AI-001`, `AI-002`, `SEC-010` |
| `TC-INT-04` | WS Heartbeat & Backpressure Queue | Simulates slow WS consumer exceeding `256`-item outbound queue; verifies ephemeral `voice.audio.level` / `system.metrics.updated` drop oldest while `approval.requested` & `security.emergency_stop` are retained. | `TEST-002`, `API-005`, `PERF-009` |
| `TC-INT-05` | SQLite WAL & Concurrent Read/Write | Verifies WAL pragmas (`journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=5000`), concurrent async readers alongside serialized writer queue without `SQLITE_BUSY` failures. | `TEST-002`, `PERF-010` |
| `TC-INT-06` | `MigrationRunner` & Checksum Guard | Runs `0001_initial_schema.sql`..`N` on fresh DB, verifies pre-migration snapshot creation, confirms tampered migration SQL fails startup loudly, and tests mid-migration rollback recovery. | `TEST-002`, `API-006` |
| `TC-INT-07` | Hybrid Search (`sqlite-vec` + FTS5) | Indexes test Markdown/PDF chunks (`POST /knowledge/index`), updates file hashes incrementally, queries `POST /memories/search`, and verifies `DELETE /memories/{id}` removes both relational row and vector row. | `TEST-002`, `MEMORY-008`, `MEMORY-009`, `PERF-010` |
| `TC-INT-08` | Backup & Restore Round-Trip | Calls `POST /memory/backup` during active writes, verifies `manifest.json` SHA-256 checksums, restores into fresh DB, confirms conversations/memories intact and zero plaintext keyring secrets exported. | `TEST-002`, `MEMORY-013`, `SEC-006` |
| `TC-INT-09` | Conversation Persistence & Search | Creates, renames, archives, and deletes conversations (`AI-004`); posts multi-turn messages, restarts FastAPI test app on same SQLite file, and verifies full history + FTS search survive restart. | `TEST-002`, `AI-003`, `AI-004`, `AI-005` |
| `TC-INT-10` | LLM Provider Adapters & Fallback | Tests Ollama HTTP mock + Cloud adapter mocks (OpenAI/Anthropic/Gemini); verifies primary timeout/503 triggers configured fallback chain (`AI-008`), records `ai_usage_logs` (`AI-016`), and offline lock blocks cloud egress. | `TEST-002`, `AI-006`, `AI-008`, `AI-015`, `AI-016` |
| `TC-INT-11` | Approval Flow & Idempotency | Triggers `High`-risk tool/workflow step -> verifies `approval_requests` row + `approval.requested` WS event -> submits `POST /approvals/{id}/decision` -> verifies execution resumes; tests duplicate `Idempotency-Key` on `POST /workflows/{id}/run` prevents double execution. | `TEST-002`, `SEC-005`, `API-007`, `AUTO-006`, `AUTO-010` |
| `TC-INT-12` | Emergency Stop Coordination | Triggers `POST /api/v1/security/emergency-stop` during active agent stream, subprocess tool, and pending approval; verifies tasks cancel, pending approvals become `cancelled`, lockdown blocks mutating endpoints (`409 ERR_SEC_EMERGENCY_STOP_ACTIVE`), and `audit_logs` records event. | `TEST-002`, `SEC-011`, `SEC-012` |
| `TC-INT-13` | Workflow DAG Execution & Checkpoint | Runs multi-step workflow with transient failure -> verifies retry policy, state persistence in `workflow_runs` / `workflow_step_runs`, and resume from checkpoint after simulated restart. | `TEST-002`, `AUTO-005`, `AUTO-008` |
| `TC-INT-14` | News/Intel Rate Limit & Dedup | Feeds mock RSS/GitHub responses with duplicate URLs and `429 Retry-After` headers to `POST /intel/sync`; verifies deduplication, source attribution preservation, and backoff compliance. | `TEST-002`, `NEWS-001`, `NEWS-002`, `NEWS-010` |
| `TC-INT-15` | DevTool & Desktop Adapter Probing | Probes installed vs. missing tools (`git`, `docker`, `code`, `cursor`, `claude`, `codex`, `antigravity`) in sandboxed `PATH`; verifies Wayland/X11 capability adapter selection and graceful `ERR_OS_CAPABILITY_UNSUPPORTED` fallback. | `TEST-002`, `DEV-001`, `DEV-012`, `DESKTOP-002` |
| `TC-INT-16` | Parent-PID Sidecar Watchdog | Spawns backend process with ephemeral port & `stdin` token pipe; terminates mock parent PID and verifies backend unloads resources and exits cleanly within `5s` without leaving orphaned processes. | `TEST-002`, `SEC-008`, `PERF-008` |

## 5. Tooling & Execution Commands

```bash
# Run full backend integration suite using Pytest + HTTPX + temporary SQLite DBs
pytest apps/backend/tests/integration -v --tb=short

# Run contract validation against OPENAPI.yaml
pytest apps/backend/tests/integration/test_openapi_contract.py -v

# Run SQLite WAL, FTS5, and sqlite-vec integration tests specifically
pytest apps/backend/tests/integration/test_database_and_rag.py -v

# Run WebSocket streaming and backpressure integration tests
pytest apps/backend/tests/integration/test_websocket_events.py -v
```

## 6. Exit Criteria

1. `TC-INT-01` through `TC-INT-16` pass `100%` using isolated temporary SQLite databases without requiring a running Tauri shell or internet access (`TEST-002`).
2. Zero contract mismatches between FastAPI routes/models and `docs/07-api/OPENAPI.yaml` (`API-001`, `API-002`).
3. Every REST error response conforms to `API-ERROR-CATALOG.md` with secret redaction verified.
4. `sqlite-vec` extension load (or validated NumPy fallback when explicitly configured) and WAL concurrency tests pass cleanly on Ubuntu 24.04.

## 7. Related Documents

- [TESTING-STRATEGY.md](TESTING-STRATEGY.md) | [UNIT-TEST-PLAN.md](UNIT-TEST-PLAN.md) | [E2E-TEST-PLAN.md](E2E-TEST-PLAN.md)
- [API-ARCHITECTURE.md](../07-api/API-ARCHITECTURE.md) | [REST-API-SPECIFICATION.md](../07-api/REST-API-SPECIFICATION.md) | [WEBSOCKET-SPECIFICATION.md](../07-api/WEBSOCKET-SPECIFICATION.md)
- [DATABASE-ARCHITECTURE.md](../06-database/DATABASE-ARCHITECTURE.md) | [MIGRATION-STRATEGY.md](../06-database/MIGRATION-STRATEGY.md) | [BACKUP-RESTORE.md](../06-database/BACKUP-RESTORE.md)
