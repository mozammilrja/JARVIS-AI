/**
 * Contract types for the JARVIS local API (/api/v1) and event channel (/ws/v1/events).
 * Mirrors apps/backend/src/jarvis/api/routes/*. Keep in sync with docs/07-api/.
 */

export type RiskTier = "low" | "medium" | "high" | "critical";

export interface ApiError {
  code: string;
  message: string;
  correlation_id: string;
  recoverable: boolean;
  details: Record<string, unknown>;
}

export interface Conversation {
  id: string;
  title: string;
  agent_profile: string;
  personality_preset: string;
  is_archived: number;
  is_pinned: number;
  token_count: number;
  created_at: string;
  updated_at: string;
}

export type MessageRole = "system" | "user" | "assistant" | "tool";
export type MessageStatus = "streaming" | "completed" | "cancelled" | "error";

export interface ToolCall {
  function: { name: string; arguments: Record<string, unknown> | string };
}

export interface Message {
  id: string;
  conversation_id: string;
  role: MessageRole;
  content: string;
  tool_calls: ToolCall[] | null;
  tool_call_id: string | null;
  model_used: string | null;
  prompt_tokens: number;
  completion_tokens: number;
  status: MessageStatus;
  created_at: string;
}

export interface ConversationDetail extends Conversation {
  messages: Message[];
  is_generating: boolean;
}

export interface SendMessageResponse {
  user_message: Message;
  assistant_message_id: string;
  model: string;
}

export interface SystemMetrics {
  cpu_percent: number;
  cpu_count: number;
  load_avg: number[];
  ram_used_mb: number;
  ram_total_mb: number;
  ram_percent: number;
  swap_used_mb: number;
  swap_percent: number;
  disk_used_percent: number;
  net_rx_kbps: number;
  net_tx_kbps: number;
  cpu_temp_c: number | null;
  gpu_percent: number | null;
  gpu_temp_c: number | null;
  battery_percent: number | null;
  recorded_at: string;
}

export interface MetricsSnapshot {
  id: number;
  cpu_percent: number;
  ram_used_mb: number;
  ram_total_mb: number;
  recorded_at: string;
}

export interface ProcessInfo {
  pid: number;
  name: string;
  user: string | null;
  cpu_percent: number;
  rss_mb: number;
  status: string | null;
}

export interface SystemAlert {
  id: string;
  metric_name: string;
  severity: "info" | "warning" | "critical";
  threshold_value: number;
  observed_value: number;
  message: string;
  is_acknowledged: number;
  created_at: string;
}

export interface Approval {
  id: string;
  correlation_id: string;
  tool_name: string;
  risk_tier: RiskTier;
  action_summary: string;
  args: Record<string, unknown>;
  status: "pending" | "approved" | "rejected" | "expired" | "cancelled";
  decision_note: string | null;
  requested_at: string;
  resolved_at: string | null;
  expires_at: string;
}

export interface AuditEntry {
  id: string;
  seq: number;
  correlation_id: string;
  actor: string;
  event_type: string;
  risk_tier: RiskTier;
  target_resource: string | null;
  outcome: "allowed" | "approved" | "denied" | "failed" | "emergency_stopped";
  details_redacted_json: string;
  created_at: string;
  entry_hash: string;
}

export interface EmergencyStopStatus {
  engaged: boolean;
  engaged_at: string | null;
  reason: string | null;
  inflight_tasks: number;
}

export interface DesktopApp {
  desktop_id: string;
  name: string;
  icon: string | null;
  categories: string[];
  allowed: boolean;
  vision_excluded: boolean;
}

export interface ToolDescriptor {
  name: string;
  description: string;
  risk_tier: RiskTier;
  policy_id: string;
  default_policy: string;
  is_read_only: boolean;
  produces_untrusted: boolean;
  timeout_seconds: number;
  requires_capability: string | null;
  available: boolean;
  override: "disabled" | "force_approval" | null;
  input_schema: Record<string, unknown>;
}

export interface ModelInfo {
  name: string;
  provider_id: string;
  size_bytes: number | null;
  parameter_size: string | null;
  family: string | null;
  capabilities: string[];
}

export interface ModelRecommendation {
  chat_model: string | null;
  embedding_model: string | null;
  budget_mb: number;
  available_ram_mb: number;
  vram_mb: number | null;
  installed: string[];
  provider_online: boolean;
}

export interface ReadyStatus {
  ready: boolean;
  version: string;
  started_at: string;
  database: { path: string; vector_search: boolean };
  ai: {
    provider: string;
    online: boolean;
    version?: string;
    loaded_models?: { name: string; size_mb: number; vram_mb: number }[];
  };
  platform: {
    platform: string;
    session_type?: string;
    desktop?: string;
    capabilities: Record<string, boolean>;
  };
  emergency_stop: EmergencyStopStatus;
  tools_registered: number;
  keyring_available: boolean;
  approved_fs_roots: string[];
}

export interface UsageRow {
  model_name: string;
  is_local: number;
  requests: number;
  prompt_tokens: number;
  completion_tokens: number;
  avg_latency_ms: number;
  cost_usd: number;
}

export type MemoryType = "working" | "episodic" | "semantic" | "procedural";
export type MemoryStatus = "active" | "proposed";
export type MatchSource = "fts" | "vector";

export interface Memory {
  id: string;
  memory_type: MemoryType;
  content: string;
  summary: string | null;
  source_conversation_id: string | null;
  workspace_id: string | null;
  confidence: number;
  /** 1–10 */
  importance: number;
  is_pinned: boolean;
  expires_at: string | null;
  created_at: string;
  updated_at: string;
  status: MemoryStatus;
}

export interface MemoryCreate {
  content: string;
  memory_type?: MemoryType;
  summary?: string | null;
  importance?: number;
  is_pinned?: boolean;
  expires_at?: string | null;
}

export interface MemoryPatch {
  content?: string;
  summary?: string;
  importance?: number;
  is_pinned?: boolean;
  memory_type?: MemoryType;
  expires_at?: string;
  /** "active" accepts a proposal. */
  status?: "active";
}

export interface MemorySearchResult extends Memory {
  score: number;
  matched_by: MatchSource[];
}

export interface MemoryBackup {
  path: string;
  sha256: string;
  created_at: string;
}

export type IndexJobStatus = "queued" | "running" | "completed" | "failed" | "cancelled";

export interface IndexJob {
  id: string;
  root: string;
  workspace_id: string | null;
  status: IndexJobStatus;
  scanned: number;
  indexed: number;
  skipped: number;
  removed: number;
  failed: number;
  errors: string[];
  started_at: string;
  finished_at: string | null;
}

export interface KnowledgeDocument {
  id: string;
  title: string;
  source_path: string;
  doc_type: string;
  workspace_id: string | null;
  sha256: string;
  chunk_count: number;
  last_indexed_at: string;
}

export interface KnowledgeSearchResult {
  chunk_id: string;
  chunk_index: number;
  /** Untrusted indexed text — render as plain text only (SEC-007). */
  content: string;
  document_id: string;
  title: string;
  source_path: string;
  doc_type: string;
  score: number;
  matched_by: MatchSource[];
  citation: string;
}

// ---------------------------------------------------------------- productivity

export type TaskStatus = "todo" | "in_progress" | "done" | "snoozed";

export interface Task {
  id: string;
  title: string;
  description: string;
  status: TaskStatus;
  /** 1 (urgent) – 4 (low) */
  priority: number;
  due_at: string | null;
  remind_at: string | null;
  reminded_at: string | null;
  workspace_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface TaskCreate {
  title: string;
  description?: string;
  status?: TaskStatus;
  priority?: number;
  due_at?: string | null;
  remind_at?: string | null;
}

export type TaskPatch = Partial<TaskCreate>;

export interface Note {
  id: string;
  title: string;
  markdown_body: string;
  tags: string[];
  is_pinned: boolean;
  created_at: string;
  updated_at: string;
}

export interface NoteCreate {
  title: string;
  markdown_body?: string;
  tags?: string[];
  is_pinned?: boolean;
}

export interface CalendarEvent {
  id: string;
  title: string;
  starts_at: string;
  ends_at: string | null;
  all_day: boolean;
  location: string | null;
  description: string;
  source: "local" | "ics";
  external_uid: string | null;
}

export interface CalendarEventCreate {
  title: string;
  starts_at: string;
  ends_at?: string | null;
  all_day?: boolean;
  location?: string | null;
  description?: string;
}

export interface IcsImportResult {
  parsed: number;
  inserted: number;
  updated: number;
}

export type FocusStatus =
  | { active: false }
  | {
      active: true;
      remaining_s: number;
      label: string;
      minutes: number;
      started_at: string;
      ends_at: string;
      mute_notifications: boolean;
      system_dnd: boolean;
    };

export interface PersonalBriefing {
  id: string;
  markdown: string;
  events: CalendarEvent[];
  tasks: Task[];
  overdue_count: number;
  alerts: { title: string; severity: string }[];
  intel: { title: string; canonical_url: string; relevance_score: number }[];
}

// ---------------------------------------------------------------- tech intelligence

export type IntelSourceType = "rss" | "atom" | "github_api" | "cve_nvd";

export interface IntelSource {
  id: string;
  name: string;
  category: string;
  source_type: IntelSourceType;
  url: string;
  poll_interval_minutes: number;
  etag: string | null;
  last_modified: string | null;
  is_enabled: boolean;
  last_fetched_at: string | null;
}

export interface IntelSourceCreate {
  name: string;
  category: string;
  source_type: IntelSourceType;
  /** https:// only */
  url: string;
  poll_interval_minutes?: number;
}

/** Fetched third-party content — every text field is untrusted (SEC-007): plain text only. */
export interface IntelItem {
  id: string;
  source_id: string;
  canonical_url: string;
  title: string;
  author: string | null;
  summary_raw: string | null;
  ai_summary: string | null;
  topics: string[];
  relevance_score: number;
  is_bookmarked: boolean;
  is_read: boolean;
  published_at: string | null;
  fetched_at: string;
  source_name: string;
  category: string;
  source_type: IntelSourceType;
}

export type IntelSyncStatus = "ok" | "not_modified" | "not_due" | "deferred" | "rate_limited:429" | "error";

export interface IntelSyncReport {
  sources: Record<
    string,
    { status: IntelSyncStatus | string; fetched?: number; new?: number; error?: string }
  >;
}

export interface TechBriefing {
  id: string;
  markdown: string;
  items: IntelItem[];
}

export interface BriefingRecord {
  id: string;
  briefing_type: "tech_daily" | "personal_daily" | string;
  title: string;
  markdown_content: string;
  created_at: string;
}

// ---------------------------------------------------------------- developer workspaces

export interface DevWorkspace {
  id: string;
  name: string;
  root_path: string;
  primary_language: string | null;
  git_remote_url: string | null;
  is_approved: boolean;
  last_scanned_at: string | null;
  created_at: string;
}

export interface DevDependency {
  ecosystem: "npm" | "PyPI" | "crates.io" | string;
  name: string;
  spec: string;
  dev: boolean;
}

export interface RepoScan {
  file_count: number;
  truncated: boolean;
  languages: { language: string; bytes: number; percent: number }[];
  tree_sample: string[];
  /** relative path → top-level symbols */
  symbols: Record<string, string[]>;
  dependencies: DevDependency[];
}

export interface VulnerabilityReport {
  checked: number;
  vulnerable: { name: string; version: string; advisories: string[] }[];
}

export type DevRunner = "pytest" | "vitest" | "cargo" | "ruff" | "eslint";
export type DevBuildTarget = "npm_build" | "cargo_build";

/** POST /tools/execute success envelope. */
export interface ToolExecution<T> {
  tool: string;
  correlation_id: string;
  risk_tier: RiskTier;
  outcome: string;
  untrusted: boolean;
  result: T;
}

export interface FileRead {
  path: string;
  /** Untrusted repository content, wrapped in <untrusted_content> by the tool layer. */
  content: string;
  truncated: boolean;
}

export type GitReadOperation = "status" | "diff" | "diff_staged" | "log" | "branches";

export interface GitRead {
  operation: GitReadOperation;
  output: string;
  truncated: boolean;
  ok: boolean;
}

export interface GitCommitResult {
  committed: boolean;
  output: string;
  pushed?: boolean;
  push_output?: string;
}

export interface RunResult {
  template: DevRunner | DevBuildTarget;
  exit_code: number;
  ok: boolean;
  duration_ms: number;
  summary: Record<string, number>;
  errors: string[];
  output_tail: string;
}

export interface SecretScanResult {
  /** File and line only — secret values are never returned. */
  findings: { path: string; line: number; kinds: string[] }[];
  count: number;
}

export interface SqliteExplore {
  objects: { name: string; type: "table" | "view"; sql: string | null }[];
  columns?: string[];
  rows?: unknown[][];
}

export interface HttpTestResult {
  status: number;
  headers: Record<string, string>;
  body: string;
  elapsed_ms: number;
}

/** One `docker ps --format '{{json .}}'` row (Docker CLI field names). */
export interface DockerContainer {
  ID: string;
  Names: string;
  Image: string;
  State: string;
  Status: string;
  Ports: string;
  [field: string]: unknown;
}

export interface DockerLogs {
  container: string;
  logs: string;
  ok: boolean;
}

export interface DockerActionResult {
  container?: string;
  action?: string;
  ok: boolean;
  output: string;
}

export interface DevAdapter {
  adapter_key: string;
  display_name: string;
  integration_mode: "cli" | "fallback_only";
  is_detected: boolean;
  executable_path: string | null;
  capabilities: { version: string | null; open_path: boolean };
}

export interface McpServer {
  id: string;
  name: string;
  transport: "stdio" | "sse" | "streamable_http";
  command_or_url: string;
  args: string[];
  is_enabled: boolean;
  last_status: string;
  updated_at: string;
  connected: boolean;
  /** Registered tool names (mcp.<server>.<tool>). */
  tools: string[];
  /** Trusted servers' tools run at MEDIUM risk instead of HIGH. */
  trusted: boolean;
}

/** WebSocket frames (docs/07-api/WEBSOCKET-SPECIFICATION.md). */
export interface EventFrame<P = Record<string, unknown>> {
  type: "event";
  topic: string;
  id: string;
  ts: string;
  correlation_id: string | null;
  payload: P;
}

export type ServerFrame =
  | EventFrame
  | { type: "auth.ok"; session_id: string; emergency_stop: EmergencyStopStatus }
  | { type: "subscribed"; topics: string[] }
  | { type: "ping" };

export type ClientFrame =
  | { type: "auth"; token: string; client_window?: string }
  | { type: "subscribe"; topics: string[] }
  | { type: "chat.cancel"; conversation_id: string }
  | { type: "security.emergency_stop" }
  | { type: "pong" };
