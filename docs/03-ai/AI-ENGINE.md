# AI Engine Specification — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the unified AI Engine (`apps/backend/src/jarvis/ai/`) powering multi-turn natural language conversations, real-time WebSocket token streaming, cancellation, structured outputs, multilingual reasoning, and local-first execution across JARVIS AI (`AI-001`–`AI-016`).

## 2. Scope

- **In Scope:** Chat turn lifecycle, streaming token delivery over `/ws/v1/events`, SQLite persistence (`conversations`, `messages`, `message_attachments`, `ai_usage_logs`), personality preset application, structured JSON response mode, cancellation/Emergency Stop preemption, and integration with Model Routing, Agent Orchestration, Context Management, Memory, and Tool Calling.
- **Out of Scope:** Provider-specific HTTP SDK internals ([LLM-PROVIDER-ARCHITECTURE.md](LLM-PROVIDER-ARCHITECTURE.md)), low-level audio DSP ([VOICE-ENGINE.md](VOICE-ENGINE.md)), and UI rendering ([SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md)).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Functional Requirements** | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `AI-001`–`AI-016`, `MEMORY-001`, `DEV-002` |
| **Non-Functional Requirements** | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | `SEC-005`–`SEC-012`, `PERF-007`–`PERF-009`, `TEST-005` |
| **Backend & Concurrency** | [BACKEND-ARCHITECTURE.md](../02-architecture/BACKEND-ARCHITECTURE.md), [CONCURRENCY-MODEL.md](../02-architecture/CONCURRENCY-MODEL.md) | Single-process AsyncIO loop, single-writer SQLite queue, `CancellationToken` |
| **Database Schema** | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) | `conversations`, `messages`, `message_attachments`, `ai_usage_logs` |
| **API & Events** | [REST-API-SPECIFICATION.md](../07-api/REST-API-SPECIFICATION.md), [EVENT-CATALOG.md](../07-api/EVENT-CATALOG.md) | `/api/v1/conversations/*`, `chat.stream.*`, `chat.tool.*` |

## 4. Component Responsibilities

### 4.1 Core Modules (`apps/backend/src/jarvis/ai/`)
- **`ConversationService`:** Creates, lists, searches, renames, pins, archives, and deletes threads in SQLite WAL (`AI-003`, `AI-004`). Enforces single active turn lock per conversation to prevent interleaved assistant streams.
- **`TurnExecutionPipeline`:** Coordinates a single user turn from `POST /api/v1/conversations/{conversation_id}/messages` through context assembly, agent orchestration, streaming, tool execution, usage logging, and post-turn memory candidate extraction.
- **`StreamDispatcher`:** Emits ordered `chat.stream.started`, `chat.stream.delta`, `chat.stream.completed`, and `chat.stream.error` payloads onto the internal `EventBus` for authenticated WebSocket delivery (`AI-002`, `API-003`).
- **`StructuredOutputValidator`:** Enforces JSON-Schema / Pydantic v2 validation for structured card outputs (`AI-011`, `SCR-016`) and internal agent handoffs with bounded repair retries (`max_retries=2`).
- **`UsageTracker`:** Records `prompt_tokens`, `completion_tokens`, `latency_ms`, `is_local`, and `estimated_cost_usd` in `ai_usage_logs` (`AI-016`, `SCR-017`).

### 4.2 Turn Lifecycle & Persistence Rules
1. User message and validated attachment metadata (`message_attachments` with `sha256` and `PathGuard` check) are committed in SQLite before inference starts.
2. Assistant message row is initialized with `status='streaming'` and updated atomically on completion (`completed`), user abort (`cancelled`), or failure (`error`).
3. Every active turn registers an `asyncio.Task` and `CancellationToken` keyed by `conversation_id` so `POST /api/v1/conversations/{conversation_id}/cancel`, voice barge-in (`VOICE-008`), or Emergency Stop (`SEC-011`) cancels upstream HTTP streams and active tool subprocesses immediately (`SEC-010`).
4. Personality presets (`conversations.personality_preset`, e.g., `jarvis_balanced`) customize tone and verbosity (`AI-014`, `SCR-014`) without weakening immutable system security rules.
5. Multilingual input/output supports English, Hindi, and Hinglish seamlessly via capability-aware prompts and UTF-8 preservation (`AI-013`).

## 5. Data Flow

```mermaid
sequenceDiagram
    participant UI as Desktop UI (SCR-011)
    participant API as FastAPI /conversations/{id}/messages
    participant Eng as TurnExecutionPipeline
    participant Ctx as ContextManager & RAG
    participant Orch as Shared Orchestrator
    participant LLM as ModelRouter / Provider
    participant DB as SQLite WAL
    participant WS as EventBus / WS Hub

    UI->>API: Submit user prompt (+ optional attachments)
    API->>DB: Insert user message + streaming assistant stub
    API-->>UI: 202 Accepted (message_id, correlation_id)
    API->>Eng: Spawn cancellable turn task
    Eng->>Ctx: Assemble system prompt, memories, RAG, rolling history
    Eng->>Orch: Run state graph (Supervisor -> Specialist)
    Orch->>LLM: chat_stream() / tool schemas
    LLM-->>WS: chat.stream.started
    loop Token Stream
        LLM-->>WS: chat.stream.delta (token_delta)
    end
    opt Tool Call Requested
        Orch->>WS: chat.tool.started -> ToolRegistry -> chat.tool.finished
    end
    Eng->>DB: Finalize assistant message + ai_usage_logs
    Eng-->>WS: chat.stream.completed (tokens, latency_ms)
    Eng->>Eng: Queue async post-turn memory extraction
```

## 6. Error Handling

- **Provider Offline / Timeout (`ERR_AI_PROVIDER_OFFLINE`, `ERR_RES_TIMEOUT`):** Automatically delegates to `ModelRouter` fallback chain (`AI-008`). If all providers fail (e.g., Ollama stopped), updates message `status='error'`, emits `chat.stream.error`, and surfaces one-click local recovery guidance (`SCR-018`).
- **Context Overflow (`ERR_AI_CONTEXT_OVERFLOW`):** Invokes emergency compaction in `ContextManagement` before returning an error if the single user turn still exceeds the model budget.
- **Structured Output Mismatch (`ERR_VAL_INVALID_INPUT`):** Feeds the exact Pydantic validation diff back to the LLM for up to 2 repair attempts; if still invalid, returns partial safe text plus a recoverable error card.
- **Turn Cancellation (`SEC-010`):** Closes provider stream cleanly, marks message `status='cancelled'`, preserves partial generated tokens already flushed to the user, and logs cancellation outcome.

## 7. Security & Performance Considerations

- **Offline-First Guarantee (`AI-015`):** All chat, streaming, structured outputs, and tool calling operate identically with zero network access when using local Ollama models. When Offline Lock is enabled (`SCR-018`), cloud egress is hard-blocked before routing.
- **No Untrusted Instruction Escalation (`SEC-007`):** Attachments, web/RSS snippets, and tool outputs are wrapped in `<untrusted_context>` delimiters and cannot alter tool risk tiers or system constraints.
- **Streaming Responsiveness (`PERF-007`):** Prompt assembly runs asynchronously; first-token emission begins immediately upon provider response without buffering the complete completion.
- **Secret Scrubbing (`SEC-006`):** `UsageTracker`, `messages`, and `chat.stream.error` never emit API keys or bearer tokens; `SecretRedactor` filters all error details.

## 8. Edge Cases

- **Concurrent Prompt on Same Thread:** Submitting a second message while a turn is `streaming` either rejects with `409` or cancels-and-replaces only if the client explicitly requests cancellation first, preventing corrupt conversation ordering.
- **Backend Restart Mid-Stream:** Startup reconciliation marks any leftover `messages.status = 'streaming'` rows as `cancelled` so orphaned UI spinners never persist across restarts (`AI-003`).
- **Large File Attachment:** Attachments exceeding configured byte/token thresholds are routed through `RAG-ARCHITECTURE` chunking/OCR rather than dumped raw into the prompt window.

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-AI-01` (streaming + SQLite persistence across restart), `AC-AI-02` (offline local chat & fallback), `AC-AI-03` (malformed tool JSON recovery), `AC-AI-04` (`ai_usage_logs` parity with `SCR-017`) in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Test Requirements:** `TEST-001` (unit), `TEST-002` (HTTPX + WS integration), `TEST-005` (deterministic AI eval) in [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md).

## 10. Related Documents

- [LLM-PROVIDER-ARCHITECTURE.md](LLM-PROVIDER-ARCHITECTURE.md) | [MODEL-ROUTING.md](MODEL-ROUTING.md) | [AGENT-ARCHITECTURE.md](AGENT-ARCHITECTURE.md) | [CONTEXT-MANAGEMENT.md](CONTEXT-MANAGEMENT.md) | [TOOL-CALLING.md](TOOL-CALLING.md) | [REST-API-SPECIFICATION.md](../07-api/REST-API-SPECIFICATION.md)
