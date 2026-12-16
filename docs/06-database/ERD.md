# Entity-Relationship Diagram (ERD) — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Visualize primary relationships across AI conversations, personal memory & RAG vectors, workflows, security approvals/audit logs, developer workspaces, and technology intelligence.

## 2. Core Entity-Relationship Diagram

```mermaid
erDiagram
    ai_providers ||--o{ model_configs : provides
    model_configs ||--o{ model_configs : fallback_to
    model_configs ||--o{ conversations : defaults_to
    conversations ||--o{ messages : contains
    messages ||--o{ message_attachments : attaches
    conversations ||--o{ ai_usage_logs : records
    ai_providers ||--o{ ai_usage_logs : bills_or_runs
    conversations ||--o{ memories : extracts
    memories ||--|| memory_embeddings : embeds
    knowledge_documents ||--o{ document_chunks : splits
    document_chunks ||--|| document_chunk_embeddings : embeds
    workflows ||--o{ workflow_versions : versions
    workflows ||--o{ workflow_runs : executes
    workflows ||--o{ scheduled_jobs : schedules
    workflow_runs ||--o{ workflow_step_runs : steps
    intel_sources ||--o{ intel_items : feeds
    dev_workspaces ||--o{ tasks_reminders : links
```

## 3. Standalone Operational Entities

The following tables intentionally avoid tight foreign-key coupling to preserve immutable history or independent lifecycle management:
- `schema_migrations`, `app_settings`, `voice_profiles`, `screen_captures`, `approved_applications`, `dev_tool_adapters`, `approval_requests`, `audit_logs`, `system_metrics_snapshots`, `system_alerts`, `intel_briefings`, `notes`, `plugins`, `mcp_servers`.

## 4. Related Documents

- [DATABASE-SCHEMA.md](DATABASE-SCHEMA.md) | [DATA-DICTIONARY.md](DATA-DICTIONARY.md) | [INDEXING-STRATEGY.md](INDEXING-STRATEGY.md)
