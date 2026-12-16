# REST API Specification — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Summarize all **50 REST API operations** (`/api/v1/*`) defined formally in [`OPENAPI.yaml`](OPENAPI.yaml), including mapped database entities, permission tiers, and requirement IDs.

## 2. Endpoint Catalog

| Group | Method & Path | Purpose | Primary DB Entities | Requirement IDs |
| :--- | :--- | :--- | :--- | :--- |
| **Health** | `GET /api/v1/health` | Liveness check (unauthenticated minimal status) | — | `API-006` |
| **Health** | `GET /api/v1/ready` | Subsystem readiness (SQLite, Ollama, Voice, Portals) | `schema_migrations` | `API-006` |
| **Settings** | `GET /api/v1/settings` | Fetch grouped application settings | `app_settings` | `UI-010`, `SEC-014` |
| **Settings** | `PATCH /api/v1/settings` | Update settings with schema validation | `app_settings`, `audit_logs` | `UI-010`, `SEC-014` |
| **AI Chat** | `GET /api/v1/conversations` | List/search conversations | `conversations` | `AI-004`, `AI-005` |
| **AI Chat** | `POST /api/v1/conversations` | Create conversation with model/personality | `conversations` | `AI-004`, `AI-014` |
| **AI Chat** | `GET /api/v1/conversations/{conversation_id}` | Get conversation metadata & message history | `conversations`, `messages` | `AI-003` |
| **AI Chat** | `PATCH /api/v1/conversations/{conversation_id}` | Rename, pin, archive, or switch model | `conversations` | `AI-004`, `AI-007` |
| **AI Chat** | `DELETE /api/v1/conversations/{conversation_id}` | Delete conversation & cascaded messages | `conversations`, `messages` | `AI-004` |
| **AI Chat** | `POST /api/v1/conversations/{conversation_id}/messages` | Submit user prompt & start agent/WS stream | `messages`, `message_attachments` | `AI-001`, `AI-002` |
| **AI Chat** | `POST /api/v1/conversations/{conversation_id}/cancel` | Cancel active generation/tool loop | `messages` | `AI-002`, `SEC-010` |
| **Providers** | `GET /api/v1/ai/providers` | List local/cloud providers & keyring key status | `ai_providers`, `model_configs` | `AI-006` |
| **Providers** | `PUT /api/v1/ai/providers/{provider_id}` | Configure provider endpoint/consent/key ref | `ai_providers`, `audit_logs` | `AI-006`, `SEC-006` |
| **Providers** | `GET /api/v1/ai/models` | List configured & Ollama-discovered models | `model_configs` | `AI-007`, `AI-008` |
| **Providers** | `GET /api/v1/ai/usage` | Aggregate token/latency/cost analytics | `ai_usage_logs` | `AI-016` |
| **Voice** | `GET /api/v1/voice/status` | Active audio devices, wake word & model state | `voice_profiles` | `VOICE-001`, `VOICE-011` |
| **Voice** | `POST /api/v1/voice/control` | Start/stop listening, PTT toggle, barge-in stop | — | `VOICE-003`, `VOICE-004`, `VOICE-008` |
| **Voice** | `GET /api/v1/voice/profiles` | List Piper/Kokoro voice profiles | `voice_profiles` | `VOICE-012` |
| **Voice** | `POST /api/v1/voice/profiles` | Create/update TTS voice profile & speed | `voice_profiles` | `VOICE-012`, `VOICE-013` |
| **Vision** | `POST /api/v1/vision/capture` | Request portal screenshot + OCR/vision analysis | `screen_captures` | `VISION-001`, `VISION-002` |
| **Vision** | `GET /api/v1/vision/captures` | List opt-in screen capture history | `screen_captures` | `VISION-011` |
| **Vision** | `DELETE /api/v1/vision/captures/{capture_id}` | Delete capture image & metadata | `screen_captures` | `VISION-011` |
| **Desktop** | `GET /api/v1/desktop/apps` | List discovered & approved `.desktop` apps | `approved_applications` | `DESKTOP-001`, `DESKTOP-009` |
| **Desktop** | `PATCH /api/v1/desktop/apps/{app_id}` | Toggle app allowlist or vision exclusion | `approved_applications`, `audit_logs` | `DESKTOP-001`, `VISION-010` |
| **Memory** | `GET /api/v1/memories` | List/filter memories across 4 tiers | `memories` | `MEMORY-001`–`MEMORY-004` |
| **Memory** | `POST /api/v1/memories/search` | Hybrid `sqlite-vec` + FTS5 semantic search | `memories`, `memory_embeddings`, `document_chunks`, `document_chunk_embeddings` | `MEMORY-009` |
| **Memory** | `PATCH /api/v1/memories/{memory_id}` | Edit or pin a stored memory | `memories`, `memory_embeddings` | `MEMORY-011` |
| **Memory** | `DELETE /api/v1/memories/{memory_id}` | Permanently delete memory & vector row | `memories`, `memory_embeddings` | `MEMORY-011` |
| **Memory** | `POST /api/v1/knowledge/index` | Queue incremental document/folder indexing | `knowledge_documents`, `document_chunks` | `MEMORY-008` |
| **Memory** | `POST /api/v1/memory/backup` | Create checksummed/encrypted backup archive | `memories`, `conversations` | `MEMORY-013` |
| **Developer** | `GET /api/v1/developer/workspaces` | List approved Git/code workspaces | `dev_workspaces` | `DEV-001`, `SEC-004` |
| **Developer** | `POST /api/v1/developer/workspaces` | Register & scan approved local workspace | `dev_workspaces`, `audit_logs` | `DEV-001` |
| **Developer** | `GET /api/v1/developer/adapters` | Probe installed dev tool adapters & capabilities | `dev_tool_adapters` | `DEV-012`, `DEV-013` |
| **Developer** | `GET /api/v1/developer/docker/containers` | List Docker containers & health state | — | `DEV-009`, `SYSTEM-004` |
| **System** | `GET /api/v1/system/metrics` | Latest + historical CPU/RAM/GPU/thermal telemetry | `system_metrics_snapshots` | `SYSTEM-001`–`SYSTEM-005` |
| **System** | `GET /api/v1/system/alerts` | List active/acknowledged performance alerts | `system_alerts` | `SYSTEM-006` |
| **Automation** | `GET /api/v1/workflows` | List workflows & templates | `workflows`, `workflow_versions` | `AUTO-011` |
| **Automation** | `POST /api/v1/workflows` | Create/validate workflow DAG (or NL draft) | `workflows`, `workflow_versions`, `scheduled_jobs` | `AUTO-001`, `AUTO-002` |
| **Automation** | `POST /api/v1/workflows/{workflow_id}/run` | Trigger workflow run with idempotency key | `workflow_runs` | `AUTO-005`, `AUTO-010`, `API-007` |
| **Automation** | `GET /api/v1/workflows/runs/{run_id}` | Inspect workflow run & step execution trace | `workflow_runs`, `workflow_step_runs` | `AUTO-009` |
| **Intelligence** | `GET /api/v1/intel/items` | Filter deduplicated tech news/repos/CVEs | `intel_items`, `intel_sources` | `NEWS-001`, `NEWS-009` |
| **Intelligence** | `POST /api/v1/intel/sync` | Trigger rate-limited source refresh & briefing | `intel_sources`, `intel_items`, `intel_briefings` | `NEWS-002`, `NEWS-007` |
| **Productivity** | `GET /api/v1/productivity/tasks` | List tasks & reminders | `tasks_reminders` | `PROD-003` |
| **Productivity** | `POST /api/v1/productivity/tasks` | Create task/reminder | `tasks_reminders` | `PROD-003` |
| **Productivity** | `GET /api/v1/productivity/notes` | List/search Markdown notes | `notes` | `PROD-004` |
| **Security** | `GET /api/v1/approvals` | List pending & recent approval requests | `approval_requests` | `SEC-005` |
| **Security** | `POST /api/v1/approvals/{approval_id}/decision` | Approve or reject pending action | `approval_requests`, `audit_logs` | `SEC-005` |
| **Security** | `GET /api/v1/audit` | Query secret-redacted security audit trail | `audit_logs` | `SEC-012` |
| **Security** | `POST /api/v1/security/emergency-stop` | Immediately halt all active runs, tools & mic | `workflow_runs`, `approval_requests`, `audit_logs` | `SEC-011` |
| **Plugins/MCP** | `GET /api/v1/plugins` | List installed plugins & configured MCP servers | `plugins`, `mcp_servers` | `PLUG-001`, `PLUG-004` |

*(Count check: let's keep `OPENAPI.yaml` synchronized with these exact 50 path+method operations! Let's verify exact count = 50 operations across 39 paths so `REST-API-SPECIFICATION.md` and `OPENAPI.yaml` match 100%! Wait—let's count the rows in the table above: 2 + 2 + 7 + 4 + 4 + 3 + 2 + 6 + 4 + 2 + 4 + 2 + 3 + 4 + 1 = 50! Let's update the header text to say "50 REST API operations" so it is exact!)*

## 3. Related Documents

- [OPENAPI.yaml](OPENAPI.yaml) | [API-ARCHITECTURE.md](API-ARCHITECTURE.md) | [API-ERROR-CATALOG.md](API-ERROR-CATALOG.md) | [API-SECURITY.md](API-SECURITY.md)

### Local setup
The Settings API accepts the boolean `ui.onboarding_complete` after the final privacy step. Skipping setup grants no access. The setup flow probes desktop capabilities and available models without starting microphone capture.
