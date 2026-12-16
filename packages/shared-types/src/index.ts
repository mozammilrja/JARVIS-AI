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
