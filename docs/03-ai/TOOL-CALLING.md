# Tool Calling Specification — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the end-to-end runtime protocol by which an LLM-driven agent requests, and JARVIS AI validates, authorizes, executes, audits, and returns the result of, a structured tool call. Every OS, file, Git, Docker, browser, productivity, memory, and MCP action flows exclusively through this pipeline (`AI-012`, `SEC-002`, `SEC-005`, `SEC-015`). There is no other execution path: no raw shell, no free-form command strings, and no model-controlled policy decisions (`POL-04`, `ADR-006`).

## 2. Scope

- **In Scope:** Native and prompt-engineered tool-call modes, the `ToolCallRequest` / `ToolResult` contracts, schema validation and bounded repair, the `ToolRegistry.invoke()` gate sequence (scope → schema → guards → policy → approval → execution → sanitization → audit), parallel/sequential call scheduling, per-turn budgets, cancellation, result re-injection into the model context, and WebSocket telemetry (`chat.tool.started`, `chat.tool.finished`).
- **Out of Scope:** The catalog of concrete tools, their schemas, and their risk tiers ([TOOL-REGISTRY.md](TOOL-REGISTRY.md)); approval UX ([APPROVAL-ENGINE.md](../09-security/APPROVAL-ENGINE.md)); subprocess jail internals ([TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md)); MCP transport details ([MCP-ARCHITECTURE.md](MCP-ARCHITECTURE.md)).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Functional Requirements** | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `AI-011`, `AI-012`, `AI-015`, `PLUG-005` |
| **Non-Functional Requirements** | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | `SEC-002`–`SEC-005`, `SEC-007`, `SEC-009`–`SEC-012`, `SEC-015`, `TEST-004`, `TEST-005` |
| **Low-Level Design** | [LOW-LEVEL-DESIGN.md](../02-architecture/LOW-LEVEL-DESIGN.md) | `BaseTool` contract and tool invocation sequence (§3.1, §3.2) |
| **Agent Orchestration** | [AGENT-ARCHITECTURE.md](AGENT-ARCHITECTURE.md), [AGENT-REGISTRY.md](AGENT-REGISTRY.md) | `AgentProfile.allowed_tools`, `max_risk_tier`, loop guards |
| **Security** | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md), [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md), [EMERGENCY-STOP.md](../09-security/EMERGENCY-STOP.md) | `POL-01`–`POL-14`, untrusted taint, lockdown |
| **Database Schema** | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) | `messages.tool_calls_json`, `messages.tool_call_id`, `approval_requests`, `audit_logs` |
| **Events & Errors** | [EVENT-CATALOG.md](../07-api/EVENT-CATALOG.md), [API-ERROR-CATALOG.md](../07-api/API-ERROR-CATALOG.md) | `chat.tool.*`, `approval.*`, `ERR_VAL_*`, `ERR_SEC_*` |

## 4. Component Responsibilities

### 4.1 Core Modules (`apps/backend/src/jarvis/ai/tools/`)

| Component | Responsibility |
| :--- | :--- |
| **`ToolSchemaExporter`** | Converts the active `AgentProfile`'s scoped `BaseTool.args_schema` models into provider-native tool definitions (Ollama/OpenAI `function` objects, Anthropic `tool` blocks, Gemini `functionDeclarations`) or a compact JSON tool manifest for prompt-engineered mode. Exports only the 3–10 tools in scope (`AGENT-REGISTRY.md` §7). |
| **`ToolCallParser`** | Normalizes provider-specific tool-call deltas (streamed partial JSON, Anthropic `tool_use`, Gemini `functionCall`) into a canonical `ToolCallRequest`. Buffers partial argument JSON until the call is complete. |
| **`ToolArgumentRepairer`** | On `ValidationError`, feeds the exact Pydantic error diff back to the same model for at most `max_retries=2` repair attempts (`ADR-004`, `LOW-LEVEL-DESIGN.md` §4). |
| **`ToolRegistry.invoke()`** | The single authorization and execution gate (see §4.3). Never bypassable by agents, workflows, MCP, or voice. |
| **`ToolCallScheduler`** | Decides sequential vs. parallel execution for multi-call assistant turns (see §4.5). |
| **`ToolResultSanitizer`** | Redacts secrets (`SecretRedactor`), truncates to `64 KB` for the LLM context, and wraps untrusted output in `<untrusted_context source="tool:<name>">` delimiters (`SEC-007`). |

### 4.2 Canonical Contracts

```python
class ToolCallRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    call_id: str                 # provider call id or generated ULID
    tool_name: str               # dotted registry name, e.g. "file.move_rename"
    raw_args: dict[str, Any]     # unvalidated JSON object from the model
    agent_id: str                # active AgentProfile id
    correlation_id: str          # binds messages, approvals, audit_logs

class ToolResult(BaseModel):
    call_id: str
    tool_name: str
    outcome: Literal["success", "error", "denied", "rejected", "expired", "cancelled", "timeout"]
    content: str                 # sanitized, bounded text returned to the LLM
    structured: dict[str, Any] | None = None   # optional typed payload for UI cards (AI-011)
    is_untrusted: bool = False   # True for web, email, OCR, RSS, MCP output
    truncated: bool = False
    duration_ms: int
    error_code: str | None = None   # canonical ERR_* code when outcome != success
```

`ToolExecutionContext` (passed to `BaseTool.execute()`) carries `conversation_id`, `agent_id`, `correlation_id`, `cancel_token`, `untrusted_taint`, approved roots resolved by `PathGuard`, and the selected `workspace_id` when applicable.

### 4.3 `ToolRegistry.invoke()` Gate Sequence

Each gate is fail-closed. A failure at any gate returns a `ToolResult` with `outcome != "success"` to the orchestrator; no later gate runs and no side effect occurs.

| # | Gate | Check | Failure Outcome / Code |
| :-: | :--- | :--- | :--- |
| 1 | **Lockdown** | Emergency Stop lockdown flag inactive for `Medium`+ tools | `denied` / `ERR_SEC_EMERGENCY_STOP_ACTIVE` |
| 2 | **Existence & Scope** | `tool_name` registered **and** in `AgentProfile.allowed_tools` | `denied` / `ERR_SEC_POLICY_DENIED` (+ audit warning) |
| 3 | **Risk Ceiling** | `tool.risk_tier <= AgentProfile.max_risk_tier` | `denied` / `ERR_SEC_POLICY_DENIED` (orchestrator may hand off) |
| 4 | **Schema** | `args_schema.model_validate(raw_args, strict=True)`, `extra="forbid"` | `error` / `ERR_VAL_INVALID_INPUT` → repair loop |
| 5 | **Guards** | `PathGuard`, executable allowlist, `AppExclusionGuard`, URL scheme filter | `denied` / `ERR_SEC_PATH_OUTSIDE_ROOT`, `ERR_SEC_APP_EXCLUDED` |
| 6 | **Policy** | `PolicyEngine.evaluate(tool, args, ctx)` → `ALLOW`, `ALLOW_IN_SCOPE`, `REQUIRE_APPROVAL`, `DENY` | `denied` / `ERR_SEC_POLICY_DENIED` |
| 7 | **Approval** | If `REQUIRE_APPROVAL`: `ApprovalEngine.request_approval()` awaits user (`120s` interactive TTL) | `rejected` / `expired` / `cancelled` |
| 8 | **Execution** | `asyncio.wait_for(tool.execute(args, ctx), tool.timeout_seconds)` with `cancel_token` | `timeout` / `ERR_RES_TIMEOUT`; `cancelled` |
| 9 | **Sanitize** | `ToolResultSanitizer` redaction, `64 KB` truncation, untrusted wrapping | — |
| 10 | **Audit** | `AuditLogger.record()` writes `audit_logs` (actor, tool, risk, outcome, duration) | Audit write failure → tool result returned, `ERR_SYS_INTERNAL` logged |

**Untrusted taint escalation (`SEC-007`):** When `OrchestratorState.untrusted_taint = True`, gate 6 forces `REQUIRE_APPROVAL` for every `High` tool and `DENY` for `Critical` tools that are not explicitly user-initiated in the current turn. `High`/`Critical` tool schemas are also stripped from the exported tool list (gate applied at export time by `ToolSchemaExporter`).

### 4.4 Tool-Call Modes

| Mode | When Used | Mechanism |
| :--- | :--- | :--- |
| **Native** | `model_configs.supports_tools = 1` (Qwen 2.5, Llama 3.1, cloud models) | Provider-native tool definitions; tool-call deltas parsed by `ToolCallParser`. |
| **Prompt-Engineered JSON** | Small local models with `supports_tools = 0` (`MODEL-ROUTING.md` §6) | Model instructed to emit a single fenced JSON object `{"tool": "...", "args": {...}}` per step; Ollama `format` JSON schema constrains output where available. |
| **Structured Output (no tool)** | `chat_structured()` for plans, routing decisions, verification (`AI-011`) | Pydantic schema; same repair loop; never executes side effects. |

### 4.5 Scheduling, Budgets & Loop Guards

- **Sequential by default.** Calls from one assistant message execute in model-emitted order.
- **Parallel only when all calls are `Low` and read-only** (`is_read_only = True` in registry metadata), bounded by `asyncio.Semaphore(4)`; results are re-ordered by `call_id` before re-injection.
- **Any `Medium`+ call in a batch forces the whole batch sequential**, so an approval rejection on call *n* cancels calls *n+1…* (`outcome="cancelled"`).
- **Per-turn budgets:** `max_tool_calls_per_turn = 12`, `max_handoffs = 6` (`AGENT-ARCHITECTURE.md` §6); duplicate call detection rejects an identical `(tool_name, canonical_args_hash)` executed three times in one turn.
- **Per-tool timeouts:** default `30s`, overridable per tool (e.g. `dev.run_tests` `300s`) (`SEC-009`).

### 4.6 Result Re-Injection & Persistence

1. The assistant message containing tool calls is persisted with `messages.tool_calls_json` (args stored **redacted**).
2. Each `ToolResult` is persisted as a `messages` row with `role='tool'`, `tool_call_id = call_id`, and `content` = sanitized text.
3. The `ContextManager` re-injects results into the next model call; untrusted results remain delimited ([CONTEXT-MANAGEMENT.md](CONTEXT-MANAGEMENT.md)).
4. Structured results (`ToolResult.structured`) render as tool cards in `SCR-011` and in the inspector `SCR-015`.

## 5. Data Flow

```mermaid
sequenceDiagram
    participant LLM as LLMProviderAdapter
    participant Orch as AgentOrchestrator
    participant Reg as ToolRegistry
    participant Pol as PolicyEngine
    participant App as ApprovalEngine
    participant Tool as BaseTool
    participant WS as EventBus / WS Hub
    participant DB as SQLite (messages, audit_logs)

    LLM-->>Orch: tool_call delta(s) (streamed)
    Orch->>Orch: ToolCallParser -> ToolCallRequest
    Orch->>Reg: invoke(request, ctx)
    Reg->>Reg: Lockdown, scope, ceiling, schema (strict)
    alt Schema invalid
        Reg-->>Orch: ToolResult(error, ERR_VAL_INVALID_INPUT, diff)
        Orch->>LLM: Repair prompt (<= 2 attempts)
    end
    Reg->>Pol: evaluate(tool, args, ctx)
    Reg-->>WS: chat.tool.started (tool_name, risk_tier, args_redacted)
    opt REQUIRE_APPROVAL
        Pol->>App: request_approval(summary, diff/preview)
        App-->>WS: approval.requested
        App-->>Pol: approved / rejected / expired
    end
    Reg->>Tool: wait_for(execute(), timeout)
    Tool-->>Reg: raw result
    Reg->>Reg: Sanitize, redact, truncate, wrap untrusted
    Reg->>DB: audit_logs + messages(role='tool')
    Reg-->>WS: chat.tool.finished (outcome, duration_ms)
    Reg-->>Orch: ToolResult
    Orch->>LLM: Continue generation with tool result
```

## 6. Error Handling

| Condition | Behavior | Code |
| :--- | :--- | :--- |
| Malformed JSON / schema mismatch | Repair loop (`max_retries=2`); then recoverable error card, no side effects (`AC-AI-03`) | `ERR_VAL_INVALID_INPUT` |
| Hallucinated or out-of-scope tool | Rejected without execution, audit warning; orchestrator returns to `supervisor_agent` | `ERR_SEC_POLICY_DENIED` |
| Path escape / excluded app | Rejected at guard gate; blocked path reported without leaking directory contents | `ERR_SEC_PATH_OUTSIDE_ROOT`, `ERR_SEC_APP_EXCLUDED` |
| Approval rejected / expired | `ToolResult(outcome="rejected"/"expired")` returned to the model, which must explain that the action was **not** performed | `ERR_SEC_APPROVAL_REQUIRED` |
| Tool timeout | Subprocess group `SIGTERM` → `SIGKILL` after `2s` grace; partial output discarded | `ERR_RES_TIMEOUT` |
| OS capability gap (e.g. Wayland) | Honest capability error; no fallback to unsafe mechanisms | `ERR_OS_CAPABILITY_UNSUPPORTED` |
| Unexpected exception | Caught at registry boundary, mapped to `JarvisError`, redacted | `ERR_SYS_INTERNAL` |

## 7. Security & Performance Considerations

- **Policy is computed from static metadata only.** Risk tier, default policy, and scope come from the registered `BaseTool` class and user configuration, never from LLM output, memory, or retrieved content (`PROMPT-INJECTION-DEFENSE.md` §2).
- **No `auto_approve` from prompts.** Arguments named `auto_approve`, `force`, or `skip_confirmation` are not part of any `High`/`Critical` schema; `extra="forbid"` rejects them (`APPROVAL-ENGINE.md` §4).
- **Args redaction before broadcast.** `chat.tool.started.args_redacted` and `approval_requests.args_redacted_json` pass through `SecretRedactor` (`SEC-006`).
- **Token efficiency.** Exporting only scoped tools keeps tool schemas under ~1.5k prompt tokens for local 7B–14B models, which materially improves selection accuracy (`ADR-004`).
- **Latency.** Gates 1–6 are pure in-process checks targeting `< 5 ms` p95 excluding approval wait and tool runtime.

## 8. Edge Cases

- **Streaming tool call cut off by cancellation:** Partial argument JSON is discarded; no `ToolCallRequest` is created and no audit entry beyond the cancellation event is written (`SEC-010`).
- **Model emits text and a tool call in the same message:** Text is streamed to the user; the tool call executes after the text delta flush; the final answer comes from the follow-up generation.
- **Approval resolved after turn cancelled:** `ApprovalEngine` resolves the future as `cancelled`; late UI clicks receive `409` and never execute the action.
- **Same tool requested by two agents in one plan:** Each invocation is gated independently with its own `AgentProfile` scope; approval of one does not authorize the other.
- **Voice-originated `High`/`Critical` action:** `voice_agent` cannot approve by speech; the request surfaces in `SCR-090` (`AGENT-REGISTRY.md` §8).

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-AI-03` (malformed tool JSON recovery), `AC-SEC-02` (path traversal rejected in `ToolRegistry`), `AC-PLUG-01` (MCP injection cannot trigger unapproved tools) in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Unit:** `TC-UNIT-01` (schema strictness), `TC-UNIT-03` (policy mapping), `TC-UNIT-04` (approval state machine), `TC-UNIT-06` (untrusted isolation) in [UNIT-TEST-PLAN.md](../12-testing/UNIT-TEST-PLAN.md).
- **Integration / Security / Eval:** `TC-INT-11` in [INTEGRATION-TEST-PLAN.md](../12-testing/INTEGRATION-TEST-PLAN.md); adversarial suites in [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md); tool-selection accuracy in [AI-EVALUATION.md](AI-EVALUATION.md) (`TEST-004`, `TEST-005`).

## 10. Related Documents

- [TOOL-REGISTRY.md](TOOL-REGISTRY.md) | [AGENT-ARCHITECTURE.md](AGENT-ARCHITECTURE.md) | [LOW-LEVEL-DESIGN.md](../02-architecture/LOW-LEVEL-DESIGN.md) | [APPROVAL-ENGINE.md](../09-security/APPROVAL-ENGINE.md) | [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md) | [MCP-ARCHITECTURE.md](MCP-ARCHITECTURE.md)
