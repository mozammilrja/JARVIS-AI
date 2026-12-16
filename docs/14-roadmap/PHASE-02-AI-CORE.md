# Phase 2 — AI Conversation Engine — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)  
**Phase ID:** `PHASE-02` | **Nominal Duration:** 4 weeks | **Task Effort:** 38 engineer-days | **Exit Gate:** `GATE-P02`

---

## 1. Objective

Deliver the hybrid local-first conversation engine: provider adapters (Ollama first, consent-gated cloud), model registry and fallback, streaming chat with cancellation, context/token management, structured outputs, and tool calling routed exclusively through `ToolRegistry` + `ApprovalEngine`, with prompt-injection isolation.

### 1.1 Goals

1. Offline-first chat over Ollama with streaming tokens on `/ws/v1/events` (`AI-001`, `AI-002`, `AI-015`, `PERF-007`).
2. Uniform provider interface with optional OpenAI/Anthropic/Gemini adapters behind `POL-11` consent (`AI-006`–`AI-008`).
3. Deterministic context and token budgeting (`AI-009`, `AI-010`) and validated structured output/tool calls (`AI-011`, `AI-012`).
4. Untrusted content isolation and end-to-end cancellation (`SEC-007`, `SEC-010`).
5. On-demand model load and idle unload (`PERF-008`).

## 2. Scope

### 2.1 In Scope

- `ai` backend domain, `AgentOrchestrator` core loop (lightweight state graph per [ADR-005](../15-decisions/ADR-005-MODULAR-MONOLITH.md)).
- Chat screens `SCR-011`–`SCR-018`.
- Prompt templates/personalities ([PROMPT-MANAGEMENT.md](../03-ai/PROMPT-MANAGEMENT.md)) and context compaction ([CONTEXT-MANAGEMENT.md](../03-ai/CONTEXT-MANAGEMENT.md)).

### 2.2 Out of Scope

- Semantic conversation search `AI-005` (needs `MEMORY-009`, delivered in Phase 5).
- Long-term memory tiers and RAG (Phase 5).
- Specialised agents beyond the general conversation agent (registered as their domains land).

## 3. Dependencies & Entry Criteria

| Dependency | Required State | Reference |
| :--- | :--- | :--- |
| **Phase 1 gate** | `ToolRegistry`, `ApprovalEngine`, WS, keyring, cancellation registry | [PHASE-01-FOUNDATION.md](PHASE-01-FOUNDATION.md) |
| **`POC-05`** | Measured Ollama latency/JSON validity per tier; default model choice | [PHASE-00-POC.md](PHASE-00-POC.md) |
| **AI specs** | Engine, providers, routing, tool calling | [AI-ENGINE.md](../03-ai/AI-ENGINE.md), [LLM-PROVIDER-ARCHITECTURE.md](../03-ai/LLM-PROVIDER-ARCHITECTURE.md), [TOOL-CALLING.md](../03-ai/TOOL-CALLING.md) |

## 4. Requirements Covered

Requirements whose target phase is **Phase 2** in the requirement catalogs (19 total). Requirements from other phases touched by a task are listed in §4.2.

### 4.1 Owned Requirements

| Requirement | Description | Priority | Tasks |
| :--- | :--- | :---: | :--- |
| `AI-001` | Support multi-turn natural language conversation via shared orchestrator. | P0 | `P02-T004`, `P02-T014` |
| `AI-002` | Stream assistant tokens over WebSocket in real time with cancellation support. | P0 | `P02-T005` |
| `AI-003` | Persist full conversation history in SQLite WAL storage across restarts. | P0 | `P02-T006` |
| `AI-004` | Support creating, renaming, archiving, and switching multiple conversations. | P0 | `P02-T006`, `P02-T014` |
| `AI-006` | Support local providers (Ollama: Qwen, Llama, embeddings, vision) and optional cloud providers (OpenAI, Anthropic, Gemini) behind a uniform adapter interface. | P0 | `P02-T001`, `P02-T002` |
| `AI-007` | Allow per-conversation and per-agent model selection via Model Registry. | P0 | `P02-T003`, `P02-T014` |
| `AI-008` | Support configurable model fallback chains when a primary provider errors, times out, or is offline. | P0 | `P02-T003` |
| `AI-009` | Manage rolling context windows with summary compaction and pinned system context. | P0 | `P02-T007` |
| `AI-010` | Track and enforce per-model token budgets, warning thresholds, and context truncation rules. | P0 | `P02-T007` |
| `AI-011` | Support JSON-schema-validated structured responses for internal agents and UI cards. | P0 | `P02-T008`, `P02-T015` |
| `AI-012` | Execute structured tool calling strictly through the typed `ToolRegistry` and `ApprovalEngine`. | P0 | `P02-T009`, `P02-T015` |
| `AI-013` | Support multilingual conversations (primarily English, Hindi, and Hinglish; extensible via model capabilities). | P1 | `P02-T011` |
| `AI-014` | Support customizable AI personality presets (tone, verbosity, proactivity, JARVIS persona). | P1 | `P02-T011`, `P02-T014` |
| `AI-015` | Operate core chat, tool calling, and memory workflows completely offline using local Ollama models. | P0 | `P02-T001` |
| `AI-016` | Log and display token counts, latency, local/cloud breakdown, and estimated cloud spend per session/day. | P1 | `P02-T012`, `P02-T014` |
| `SEC-007` | Isolate untrusted external content (web pages, RSS, PDFs, emails, MCP outputs) from system prompts so prompt injection cannot escalate permissions. | P0 | `P02-T010` |
| `SEC-010` | Support immediate cancellation of active streaming LLM generations, tool executions, and workflow runs. | P0 | `P02-T005` |
| `PERF-007` | Lazy-load non-active frontend routes/modules and stream AI responses for immediate first-token feedback. | P0 | `P02-T005` |
| `PERF-008` | Load LLM, vision, STT, and TTS models on demand and automatically unload them after configurable idle TTL. | P0 | `P02-T013` |

### 4.2 Cross-Phase Requirements Touched

| Requirement | Owning Phase | Contribution in This Phase | Tasks |
| :--- | :---: | :--- | :--- |
| `SEC-005` | [Phase 1](PHASE-01-FOUNDATION.md) | Re-verification / extension | `P02-T002` |
| `SEC-006` | [Phase 1](PHASE-01-FOUNDATION.md) | Re-verification / extension | `P02-T002` |

## 5. Task Breakdown

Estimates are ideal engineer-days (`d`) for one engineer and exclude review latency. All statuses start at `NOT_STARTED`; live status is maintained only in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md).

| Task ID | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `P02-T001` | `LLMProvider` adapter interface + Ollama adapter (chat, stream, embeddings, health) | `ai` | `AI-006`, `AI-015` | P0 | 3 d |
| `P02-T002` | Cloud adapters (OpenAI, Anthropic, Gemini) with keyring-held keys and `POL-11` redacted-payload approval | `ai` | `AI-006`, `SEC-005`, `SEC-006` | P0 | 3 d |
| `P02-T003` | Model Registry, per-conversation/per-agent selection and configurable fallback chains | `ai` | `AI-007`, `AI-008` | P0 | 2 d |
| `P02-T004` | `AgentOrchestrator` multi-turn conversation loop (state graph, checkpointing hooks) | `ai` | `AI-001` | P0 | 3 d |
| `P02-T005` | Token streaming over WS with user/E-Stop cancellation propagated to provider requests | `ai` | `AI-002`, `SEC-010`, `PERF-007` | P0 | 2 d |
| `P02-T006` | Conversation persistence and CRUD (create, rename, archive, switch) in SQLite | `ai` | `AI-003`, `AI-004` | P0 | 2 d |
| `P02-T007` | Context manager: rolling window, summary compaction, pinned system context, per-model token budgets/warnings | `ai` | `AI-009`, `AI-010` | P0 | 3 d |
| `P02-T008` | Structured response validation against JSON Schema with repair/retry policy | `ai` | `AI-011` | P0 | 2 d |
| `P02-T009` | Tool-calling loop strictly via `ToolRegistry` + `ApprovalEngine` (malformed calls → recoverable error) | `ai` | `AI-012` | P0 | 3 d |
| `P02-T010` | Prompt-injection defense: untrusted-content envelopes, tool-output quarantine, privilege non-escalation tests | `security` | `SEC-007` | P0 | 3 d |
| `P02-T011` | Prompt management, multilingual (EN/HI/Hinglish) system prompts and personality presets | `ai` | `AI-013`, `AI-014` | P1 | 2 d |
| `P02-T012` | Usage accounting (`ai_usage_logs`): tokens, latency, local/cloud split, cloud spend estimate | `ai` | `AI-016` | P1 | 2 d |
| `P02-T013` | `ModelLifecycleManager`: on-demand load, idle TTL unload (`keep_alive`), memory safety floor | `ai` | `PERF-008` | P0 | 2 d |
| `P02-T014` | Chat UI `SCR-011`–`SCR-018` (workspace, model drawer, personality studio, tool inspector, structured viewer, usage, offline view) | `frontend` | `AI-001`, `AI-004`, `AI-007`, `AI-014`, `AI-016` | P0 | 4 d |
| `P02-T015` | Deterministic LLM replay fixtures for tool-call accuracy and structured-output validity in CI | `testing` | `AI-011`, `AI-012` | P0 | 2 d |

## 6. Deliverables

1. Fully offline streaming chat with persistence, model switching and fallback.
2. Tool-calling path exercised end-to-end with approval prompts on the desktop UI.
3. Prompt-injection test fixtures added to the security suite.

## 7. Acceptance & Exit Gate (`GATE-P02`)

The phase exits only when **every** check below is satisfied and evidenced (CI run link, benchmark log, or signed checklist). Statuses follow the Definition of Done in [CLAUDE.md](../../CLAUDE.md) §8.

| Check | Criterion |
| :--- | :--- |
| `G02-01` | `AC-AI-01` – `AC-AI-04` pass ([ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md)). |
| `G02-02` | Network-disabled run completes chat, model fallback and a Low-tier tool call (`AI-015`). |
| `G02-03` | Prompt-injection fixtures cannot trigger unapproved tools (`SEC-007`, [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md)). |
| `G02-04` | Cancellation stops token emission and provider request within the latency recorded in [AI-EVALUATION-PLAN.md](../12-testing/AI-EVALUATION-PLAN.md). |
| `G02-05` | All Phase 2 tasks `VERIFIED` in the tracker. |

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| Small local models produce invalid tool JSON | Tool calling unreliable on Tier 1 | Schema-constrained decoding where supported, repair-once policy, route tool turns to larger local model if available |
| Cloud SDK drift | Adapter breakage | Thin HTTP adapters behind contract tests; mocks in CI |
| Context compaction loses facts | Answer quality regressions | Pinned context + eval fixtures for multi-turn recall |

## 9. Related Documents

- [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) | [TASK-BACKLOG.md](TASK-BACKLOG.md) | [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) | Previous: [PHASE-01-FOUNDATION.md](PHASE-01-FOUNDATION.md) | Next: [PHASE-03-VOICE.md](PHASE-03-VOICE.md)
- [AI-ENGINE.md](../03-ai/AI-ENGINE.md) | [MODEL-ROUTING.md](../03-ai/MODEL-ROUTING.md) | [AGENT-ARCHITECTURE.md](../03-ai/AGENT-ARCHITECTURE.md) | [TOOL-REGISTRY.md](../03-ai/TOOL-REGISTRY.md) | [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md) | [AI-EVALUATION-PLAN.md](../12-testing/AI-EVALUATION-PLAN.md)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
