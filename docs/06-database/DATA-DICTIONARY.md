# Data Dictionary — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Provide the canonical reference catalog for all **34 database entities** in `jarvis.db` so backend repositories, OpenAPI schemas, and validation checks share exact entity definitions.

## 2. Canonical Entity Registry (34 Entities)

| # | Entity Name | Kind | Purpose | Key Identifiers / FKs | Retention / Privacy Policy |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | `schema_migrations` | Table | Tracks applied forward SQL migrations | `version` (PK) | Permanent |
| 2 | `app_settings` | Table | Key-value non-secret JSON preferences | `key` (PK) | Permanent |
| 3 | `ai_providers` | Table | Registered local/cloud LLM providers | `id` (PK), `keyring_ref` | Never stores raw API keys |
| 4 | `model_configs` | Table | Model capabilities, context budgets, fallbacks | `id` (PK), `provider_id` (FK) | Permanent |
| 5 | `conversations` | Table | Multi-turn chat threads & active persona | `id` (PK), `model_config_id` (FK) | User-managed delete/archive |
| 6 | `messages` | Table | Chat messages, tool calls, token counts | `id` (PK), `conversation_id` (FK) | Cascade on conversation delete |
| 7 | `message_attachments` | Table | Attached images, screenshots, files, diffs | `id` (PK), `message_id` (FK) | Cascade + file cleanup |
| 8 | `ai_usage_logs` | Table | Token usage, latency, local/cloud cost metrics | `id` (PK), `provider_id` (FK) | Configurable retention (default 365d) |
| 9 | `voice_profiles` | Table | Piper/Kokoro voice presets & speed settings | `id` (PK) | Permanent |
| 10 | `memories` | Table | 4-tier memory (`working`/`episodic`/`semantic`/`procedural`) | `id` (PK), `source_conversation_id` | TTL (`expires_at`) & user delete |
| 11 | `memory_embeddings` | `vec0` | 768-dim float vectors for `memories` | `memory_id` (PK) | Synced transactionally with `memories` |
| 12 | `knowledge_documents` | Table | Indexed local files/PDFs/notes metadata | `id` (PK), `source_path` | Incremental SHA-256 re-index |
| 13 | `document_chunks` | Table | Text chunks extracted from documents | `id` (PK), `document_id` (FK) | Cascade on doc delete |
| 14 | `document_chunk_embeddings` | `vec0` | 768-dim float vectors for `document_chunks` | `chunk_id` (PK) | Synced transactionally with chunks |
| 15 | `screen_captures` | Table | Opt-in screenshot history & OCR text | `id` (PK) | Auto-purge TTL (`VISION-011`) |
| 16 | `approved_applications` | Table | Allowlisted `.desktop` apps & vision exclusions | `id` (PK), `desktop_id` | User-curated |
| 17 | `dev_workspaces` | Table | Approved local code repositories | `id` (PK), `root_path` | Path boundary root (`SEC-004`) |
| 18 | `dev_tool_adapters` | Table | Detected developer tools & capability matrix | `id` (PK), `adapter_key` | Re-probed on demand |
| 19 | `workflows` | Table | Automation DAG definitions metadata | `id` (PK) | Versioned |
| 20 | `workflow_versions` | Table | Immutable workflow DAG & trigger snapshots | `id` (PK), `workflow_id` (FK) | Version history preserved |
| 21 | `workflow_runs` | Table | Workflow execution instances & status | `id` (PK), `workflow_id` (FK) | Prunable >90d |
| 22 | `workflow_step_runs` | Table | Per-node attempt logs, retries, outputs | `id` (PK), `workflow_run_id` (FK) | Cascade with `workflow_runs` |
| 23 | `scheduled_jobs` | Table | Cron schedules for workflows/intel/backups | `id` (PK), `workflow_id` (FK) | Synced with APScheduler |
| 24 | `approval_requests` | Table | Pending/resolved `High`/`Critical` confirmations | `id` (PK), `correlation_id` | Redacted args only |
| 25 | `audit_logs` | Table | Append-only security & tool execution trail | `id` (PK), `correlation_id` | Secret-scrubbed; 365d+ |
| 26 | `system_metrics_snapshots` | Table | Historical CPU/RAM/GPU/disk/net/battery telemetry | `id` (PK) | Downsampled / 30d rolling purge |
| 27 | `system_alerts` | Table | Threshold alerts & AI diagnostic notes | `id` (PK) | 90d retention |
| 28 | `intel_sources` | Table | RSS/Atom/GitHub/CVE feed registry & ETags | `id` (PK), `url` | Permanent |
| 29 | `intel_items` | Table | Deduplicated tech news, repos, CVE advisories | `id` (PK), `source_id` (FK) | Auto-prune unread >60d (keep bookmarks) |
| 30 | `intel_briefings` | Table | Compiled daily tech & personal briefings | `id` (PK) | 180d retention |
| 31 | `tasks_reminders` | Table | Local tasks, due dates, reminder schedules | `id` (PK), `workspace_id` (FK) | User-managed |
| 32 | `notes` | Table | Markdown personal notes linked to RAG | `id` (PK) | User-managed |
| 33 | `plugins` | Table | Installed local plugins & granted scopes | `id` (PK), `plugin_key` | Permanent until uninstalled |
| 34 | `mcp_servers` | Table | Configured MCP servers & keyring env refs | `id` (PK), `name` | Never stores raw secret env vars |

## 3. Data Formats & Standards

- **Timestamps:** ISO-8601 UTC strings (`YYYY-MM-DDTHH:MM:SS.sssZ`) for unambiguous sorting and timezone conversion in UI.
- **Primary Keys:** UUIDv7 strings (`TEXT`) for monotonic B-tree locality without sequential integer leakage (except high-volume `system_metrics_snapshots` using `INTEGER PRIMARY KEY AUTOINCREMENT`).
- **JSON Columns:** Validated in Python via Pydantic v2 before persistence.

## 4. Related Documents

- [DATABASE-SCHEMA.md](DATABASE-SCHEMA.md) | [INDEXING-STRATEGY.md](INDEXING-STRATEGY.md) | [DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md)
