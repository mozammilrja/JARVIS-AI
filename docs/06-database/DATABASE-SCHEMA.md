# Database Schema — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Provide the complete authoritative SQLite DDL across all **34 database entities** (32 relational tables + 2 `sqlite-vec` `vec0` virtual tables, plus FTS5 full-text indexes).

## 2. Complete DDL Specification

```sql
-- 1. schema_migrations
CREATE TABLE schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    checksum TEXT NOT NULL,
    applied_at TEXT NOT NULL
);

-- 2. app_settings
CREATE TABLE app_settings (
    key TEXT PRIMARY KEY,
    value_json TEXT NOT NULL,
    category TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 3. ai_providers
CREATE TABLE ai_providers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    provider_type TEXT NOT NULL CHECK (provider_type IN ('ollama','openai','anthropic','gemini','custom_openai')),
    base_url TEXT,
    is_local INTEGER NOT NULL DEFAULT 1,
    is_enabled INTEGER NOT NULL DEFAULT 1,
    keyring_ref TEXT,
    requires_cloud_consent INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

-- 4. model_configs
CREATE TABLE model_configs (
    id TEXT PRIMARY KEY,
    provider_id TEXT NOT NULL REFERENCES ai_providers(id) ON DELETE CASCADE,
    model_name TEXT NOT NULL,
    capability TEXT NOT NULL CHECK (capability IN ('chat','vision','embedding','coding','router')),
    context_window INTEGER NOT NULL,
    max_output_tokens INTEGER NOT NULL,
    supports_tools INTEGER NOT NULL DEFAULT 0,
    supports_vision INTEGER NOT NULL DEFAULT 0,
    fallback_model_id TEXT REFERENCES model_configs(id) ON DELETE SET NULL,
    idle_unload_seconds INTEGER NOT NULL DEFAULT 300,
    is_default INTEGER NOT NULL DEFAULT 0
);

-- 5. conversations
CREATE TABLE conversations (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    agent_profile TEXT NOT NULL DEFAULT 'supervisor_agent',
    model_config_id TEXT REFERENCES model_configs(id) ON DELETE SET NULL,
    personality_preset TEXT NOT NULL DEFAULT 'jarvis_balanced',
    is_archived INTEGER NOT NULL DEFAULT 0,
    is_pinned INTEGER NOT NULL DEFAULT 0,
    token_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 6. messages
CREATE TABLE messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('system','user','assistant','tool')),
    content TEXT NOT NULL,
    structured_json TEXT,
    tool_calls_json TEXT,
    tool_call_id TEXT,
    agent_id TEXT,
    model_used TEXT,
    prompt_tokens INTEGER NOT NULL DEFAULT 0,
    completion_tokens INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'completed' CHECK (status IN ('streaming','completed','cancelled','error')),
    created_at TEXT NOT NULL
);

-- 7. message_attachments
CREATE TABLE message_attachments (
    id TEXT PRIMARY KEY,
    message_id TEXT NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    attachment_type TEXT NOT NULL CHECK (attachment_type IN ('image','screenshot','file','audio','diff')),
    file_path TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    byte_size INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- 8. ai_usage_logs
CREATE TABLE ai_usage_logs (
    id TEXT PRIMARY KEY,
    conversation_id TEXT REFERENCES conversations(id) ON DELETE SET NULL,
    provider_id TEXT NOT NULL REFERENCES ai_providers(id) ON DELETE CASCADE,
    model_name TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    prompt_tokens INTEGER NOT NULL DEFAULT 0,
    completion_tokens INTEGER NOT NULL DEFAULT 0,
    latency_ms INTEGER NOT NULL DEFAULT 0,
    estimated_cost_usd REAL NOT NULL DEFAULT 0.0,
    is_local INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

-- 9. voice_profiles
CREATE TABLE voice_profiles (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    engine TEXT NOT NULL CHECK (engine IN ('piper','kokoro')),
    voice_model_id TEXT NOT NULL,
    language_code TEXT NOT NULL DEFAULT 'en-US',
    speech_speed REAL NOT NULL DEFAULT 1.0 CHECK (speech_speed BETWEEN 0.5 AND 2.0),
    is_default INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

-- 10. memories
CREATE TABLE memories (
    id TEXT PRIMARY KEY,
    memory_type TEXT NOT NULL CHECK (memory_type IN ('working','episodic','semantic','procedural')),
    content TEXT NOT NULL,
    summary TEXT,
    source_conversation_id TEXT REFERENCES conversations(id) ON DELETE SET NULL,
    workspace_id TEXT,
    confidence REAL NOT NULL DEFAULT 1.0,
    importance INTEGER NOT NULL DEFAULT 5 CHECK (importance BETWEEN 1 AND 10),
    is_pinned INTEGER NOT NULL DEFAULT 0,
    expires_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 11. memory_embeddings (sqlite-vec virtual table)
CREATE VIRTUAL TABLE memory_embeddings USING vec0(
    memory_id TEXT PRIMARY KEY,
    embedding float[768]
);

-- 12. knowledge_documents
CREATE TABLE knowledge_documents (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    source_path TEXT NOT NULL UNIQUE,
    doc_type TEXT NOT NULL CHECK (doc_type IN ('markdown','code','pdf','text','note','intel')),
    workspace_id TEXT,
    sha256 TEXT NOT NULL,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    last_indexed_at TEXT NOT NULL
);

-- 13. document_chunks
CREATE TABLE document_chunks (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES knowledge_documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    token_count INTEGER NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}'
);

-- 14. document_chunk_embeddings (sqlite-vec virtual table)
CREATE VIRTUAL TABLE document_chunk_embeddings USING vec0(
    chunk_id TEXT PRIMARY KEY,
    embedding float[768]
);

-- 15. screen_captures
CREATE TABLE screen_captures (
    id TEXT PRIMARY KEY,
    capture_mode TEXT NOT NULL CHECK (capture_mode IN ('fullscreen','window','region','upload')),
    app_id TEXT,
    window_title TEXT,
    image_path TEXT NOT NULL,
    ocr_text TEXT,
    analysis_summary TEXT,
    was_excluded INTEGER NOT NULL DEFAULT 0,
    expires_at TEXT,
    created_at TEXT NOT NULL
);

-- 16. approved_applications
CREATE TABLE approved_applications (
    id TEXT PRIMARY KEY,
    desktop_id TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    exec_path TEXT NOT NULL,
    is_allowed INTEGER NOT NULL DEFAULT 1,
    is_vision_excluded INTEGER NOT NULL DEFAULT 0,
    discovered_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 17. dev_workspaces
CREATE TABLE dev_workspaces (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    root_path TEXT NOT NULL UNIQUE,
    primary_language TEXT,
    git_remote_url TEXT,
    is_approved INTEGER NOT NULL DEFAULT 1,
    last_scanned_at TEXT,
    created_at TEXT NOT NULL
);

-- 18. dev_tool_adapters
CREATE TABLE dev_tool_adapters (
    id TEXT PRIMARY KEY,
    adapter_key TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    integration_mode TEXT NOT NULL CHECK (integration_mode IN ('cli','api','mcp','extension','fallback_only')),
    is_detected INTEGER NOT NULL DEFAULT 0,
    executable_path TEXT,
    capabilities_json TEXT NOT NULL DEFAULT '{}',
    last_probed_at TEXT NOT NULL
);

-- 19. workflows
CREATE TABLE workflows (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    current_version INTEGER NOT NULL DEFAULT 1,
    is_enabled INTEGER NOT NULL DEFAULT 1,
    is_template INTEGER NOT NULL DEFAULT 0,
    max_concurrency INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 20. workflow_versions
CREATE TABLE workflow_versions (
    id TEXT PRIMARY KEY,
    workflow_id TEXT NOT NULL REFERENCES workflows(id) ON DELETE CASCADE,
    version_number INTEGER NOT NULL,
    dag_json TEXT NOT NULL,
    trigger_config_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (workflow_id, version_number)
);

-- 21. workflow_runs
CREATE TABLE workflow_runs (
    id TEXT PRIMARY KEY,
    workflow_id TEXT NOT NULL REFERENCES workflows(id) ON DELETE CASCADE,
    version_number INTEGER NOT NULL,
    trigger_source TEXT NOT NULL,
    idempotency_key TEXT UNIQUE,
    status TEXT NOT NULL CHECK (status IN ('queued','running','awaiting_approval','completed','failed','cancelled','emergency_stopped')),
    started_at TEXT NOT NULL,
    finished_at TEXT,
    error_message TEXT
);

-- 22. workflow_step_runs
CREATE TABLE workflow_step_runs (
    id TEXT PRIMARY KEY,
    workflow_run_id TEXT NOT NULL REFERENCES workflow_runs(id) ON DELETE CASCADE,
    step_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending','running','awaiting_approval','completed','failed','skipped','cancelled')),
    attempt INTEGER NOT NULL DEFAULT 1,
    input_json TEXT,
    output_json TEXT,
    error_message TEXT,
    started_at TEXT,
    finished_at TEXT
);

-- 23. scheduled_jobs
CREATE TABLE scheduled_jobs (
    id TEXT PRIMARY KEY,
    workflow_id TEXT REFERENCES workflows(id) ON DELETE CASCADE,
    job_type TEXT NOT NULL CHECK (job_type IN ('workflow','intel_sync','briefing','retention_cleanup','backup')),
    cron_expression TEXT NOT NULL,
    timezone TEXT NOT NULL DEFAULT 'local',
    is_enabled INTEGER NOT NULL DEFAULT 1,
    next_run_at TEXT,
    last_run_at TEXT
);

-- 24. approval_requests
CREATE TABLE approval_requests (
    id TEXT PRIMARY KEY,
    correlation_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    risk_tier TEXT NOT NULL CHECK (risk_tier IN ('low','medium','high','critical')),
    action_summary TEXT NOT NULL,
    args_redacted_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected','expired','cancelled')),
    decision_note TEXT,
    requested_at TEXT NOT NULL,
    resolved_at TEXT,
    expires_at TEXT NOT NULL
);

-- 25. audit_logs
CREATE TABLE audit_logs (
    id TEXT PRIMARY KEY,
    correlation_id TEXT NOT NULL,
    actor TEXT NOT NULL,
    event_type TEXT NOT NULL,
    risk_tier TEXT NOT NULL CHECK (risk_tier IN ('low','medium','high','critical')),
    target_resource TEXT,
    outcome TEXT NOT NULL CHECK (outcome IN ('allowed','approved','denied','failed','emergency_stopped')),
    details_redacted_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

-- 26. system_metrics_snapshots
CREATE TABLE system_metrics_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cpu_percent REAL NOT NULL,
    ram_used_mb REAL NOT NULL,
    ram_total_mb REAL NOT NULL,
    swap_used_mb REAL NOT NULL,
    gpu_percent REAL,
    gpu_temp_c REAL,
    cpu_temp_c REAL,
    disk_used_percent REAL NOT NULL,
    net_rx_kbps REAL NOT NULL,
    net_tx_kbps REAL NOT NULL,
    battery_percent REAL,
    recorded_at TEXT NOT NULL
);

-- 27. system_alerts
CREATE TABLE system_alerts (
    id TEXT PRIMARY KEY,
    metric_name TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('info','warning','critical')),
    threshold_value REAL NOT NULL,
    observed_value REAL NOT NULL,
    message TEXT NOT NULL,
    ai_diagnosis TEXT,
    is_acknowledged INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

-- 28. intel_sources
CREATE TABLE intel_sources (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    source_type TEXT NOT NULL CHECK (source_type IN ('rss','atom','github_api','cve_nvd','official_api')),
    url TEXT NOT NULL UNIQUE,
    poll_interval_minutes INTEGER NOT NULL DEFAULT 60,
    etag TEXT,
    last_modified TEXT,
    is_enabled INTEGER NOT NULL DEFAULT 1,
    last_fetched_at TEXT
);

-- 29. intel_items
CREATE TABLE intel_items (
    id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES intel_sources(id) ON DELETE CASCADE,
    canonical_url TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    author TEXT,
    summary_raw TEXT,
    ai_summary TEXT,
    topics_json TEXT NOT NULL DEFAULT '[]',
    content_hash TEXT NOT NULL,
    relevance_score REAL NOT NULL DEFAULT 0.0,
    is_bookmarked INTEGER NOT NULL DEFAULT 0,
    is_read INTEGER NOT NULL DEFAULT 0,
    published_at TEXT NOT NULL,
    fetched_at TEXT NOT NULL
);

-- 30. intel_briefings
CREATE TABLE intel_briefings (
    id TEXT PRIMARY KEY,
    briefing_type TEXT NOT NULL CHECK (briefing_type IN ('tech_daily','personal_daily','security_cve')),
    title TEXT NOT NULL,
    markdown_content TEXT NOT NULL,
    item_ids_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);

-- 31. tasks_reminders
CREATE TABLE tasks_reminders (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'todo' CHECK (status IN ('todo','in_progress','done','snoozed')),
    priority INTEGER NOT NULL DEFAULT 2 CHECK (priority BETWEEN 1 AND 4),
    due_at TEXT,
    remind_at TEXT,
    workspace_id TEXT REFERENCES dev_workspaces(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 32. notes
CREATE TABLE notes (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    markdown_body TEXT NOT NULL,
    tags_json TEXT NOT NULL DEFAULT '[]',
    is_pinned INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 33. plugins
CREATE TABLE plugins (
    id TEXT PRIMARY KEY,
    plugin_key TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    version TEXT NOT NULL,
    manifest_json TEXT NOT NULL,
    granted_permissions_json TEXT NOT NULL DEFAULT '[]',
    is_enabled INTEGER NOT NULL DEFAULT 0,
    installed_at TEXT NOT NULL
);

-- 34. mcp_servers
CREATE TABLE mcp_servers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    transport TEXT NOT NULL CHECK (transport IN ('stdio','sse','streamable_http')),
    command_or_url TEXT NOT NULL,
    args_json TEXT NOT NULL DEFAULT '[]',
    env_keyring_refs_json TEXT NOT NULL DEFAULT '{}',
    is_enabled INTEGER NOT NULL DEFAULT 0,
    last_status TEXT NOT NULL DEFAULT 'disconnected',
    updated_at TEXT NOT NULL
);
```

## 3. Related Documents

- [ERD.md](ERD.md) | [DATA-DICTIONARY.md](DATA-DICTIONARY.md) | [INDEXING-STRATEGY.md](INDEXING-STRATEGY.md) | [VECTOR-SEARCH.md](VECTOR-SEARCH.md)
