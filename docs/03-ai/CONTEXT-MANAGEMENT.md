# Context Management Specification — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify how the `ContextManager` and `TokenBudgetTracker` fit every model call into the selected model's context window: slot-based budget allocation, rolling history windows, summary compaction with pinned system context, tool-result and retrieval truncation, warning thresholds, and the emergency path that precedes `ERR_AI_CONTEXT_OVERFLOW` (`AI-009`, `AI-010`, `MEMORY-001`).

## 2. Scope

- **In Scope:** Token counting per model family, budget slots, rolling window selection, compaction triggers and summary persistence, tool-result/RAG truncation, attachment handling, per-turn working memory (`OrchestratorState`), budget telemetry for `SCR-013` (`ContextBudgetMeter`), and overflow handling.
- **Out of Scope:** Prompt content and layer order ([PROMPT-MANAGEMENT.md](PROMPT-MANAGEMENT.md)); long-term memory storage ([MEMORY-ENGINE.md](MEMORY-ENGINE.md)); retrieval ranking ([RAG-ARCHITECTURE.md](RAG-ARCHITECTURE.md)).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Functional Requirements** | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `AI-009`, `AI-010`, `MEMORY-001`, `MEMORY-005` |
| **AI Engine** | [AI-ENGINE.md](AI-ENGINE.md) | `TurnExecutionPipeline` context assembly step, overflow handling (§6) |
| **Database Schema** | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) | `model_configs.context_window`, `model_configs.max_output_tokens`, `conversations.token_count`, `messages` |
| **Model Routing** | [MODEL-ROUTING.md](MODEL-ROUTING.md) | Resolved `ModelConfig` determines the budget |
| **Error Catalog** | [API-ERROR-CATALOG.md](../07-api/API-ERROR-CATALOG.md) | `ERR_AI_CONTEXT_OVERFLOW` |

## 4. Component Responsibilities

### 4.1 Modules (`apps/backend/src/jarvis/ai/context/`)

| Component | Responsibility |
| :--- | :--- |
| **`TokenCounter`** | Family-specific counting: Ollama `/api/tokenize`-compatible tokenizer files for Qwen 2.5 / Llama 3.x cached locally; `tiktoken` for OpenAI; provider count endpoints for Anthropic/Gemini when online, else a calibrated `chars / 3.2` estimate with a `+10%` safety margin. |
| **`TokenBudgetTracker`** | Computes the per-call budget from `model_configs.context_window` and `max_output_tokens`, tracks slot usage, raises warning thresholds, and updates `conversations.token_count`. |
| **`ContextManager`** | Fills slots in priority order, selects the rolling history window, triggers compaction, and produces the final ordered message list. |
| **`ConversationCompactor`** | Summarizes the oldest unsummarized history span with the warm `router`/`chat` local model into a structured `CompactionSummary`. |
| **`ToolOutputReducer`** | Shrinks large tool results (head/tail retention, JSON key pruning, log de-duplication) before they enter history. |
| **`WorkingMemory`** | Turn-scoped scratch state inside `OrchestratorState` (plan, intermediate tool results, active file/workspace refs) (`MEMORY-001`). |

### 4.2 Budget Model

```
usable_input = context_window − reserved_output − safety_margin
reserved_output = min(max_output_tokens, max(1024, 0.20 × context_window))
safety_margin   = 0.05 × context_window
```

Slots are filled in the order below. **Fixed** slots are never trimmed by the rolling window; **elastic** slots shrink when the budget is tight.

| Priority | Slot | Type | Default Cap (% of `usable_input`) | Trim Strategy |
| :-: | :--- | :--- | :-: | :--- |
| 1 | Security preamble + agent role + family adapter (layers 1–3) | Fixed | measured (≈ 6–12%) | Never trimmed |
| 2 | Tool schemas for active `AgentProfile` | Fixed | ≤ 15% | Drop optional descriptions, then fail if still over |
| 3 | Current user turn (+ attachment references) | Fixed | ≤ 25% | Oversized input → attachment/RAG path (§4.5) |
| 4 | Personality, language, runtime facts (layers 4–6) | Fixed | ≤ 5% | Never trimmed |
| 5 | Pinned memories & preferences | Elastic | ≤ 8% | Lowest `importance` first |
| 6 | Compaction summary | Elastic | ≤ 10% | Re-summarize to shorter form |
| 7 | Current-turn tool results (working memory) | Elastic | ≤ 25% | `ToolOutputReducer`, then oldest-first |
| 8 | Retrieved context (RAG/memory search) | Elastic | ≤ 20% | Drop lowest-ranked chunks |
| 9 | Rolling history (most recent turns) | Elastic | remainder | Oldest turns compacted |

### 4.3 Rolling Window & Compaction (`AI-009`)

- **History unit = turn pair** (user message + assistant reply + its tool messages). Tool call/result pairs are never split, so providers never see orphaned `tool_call_id`s.
- **Minimum recency:** the last **4** turn pairs are always kept verbatim unless they alone exceed the slot, in which case their tool outputs are reduced first.
- **Compaction trigger:** when projected input exceeds **80%** of `usable_input`, `ConversationCompactor` summarizes the oldest verbatim turns until projected usage is ≤ **60%**.
- **Summary persistence:** each compaction writes a `messages` row with `role='system'`, `status='completed'`, and `structured_json = {"type": "compaction_summary", "covers_message_ids": [...], "version": n}`. Original messages remain in SQLite and in the UI; only the model view changes.
- **`CompactionSummary` schema:** `user_goals[]`, `decisions[]`, `open_tasks[]`, `facts_stated_by_user[]`, `artifacts[]` (paths, branch names, IDs), `unresolved_questions[]`. Structured summaries preserve identifiers that free-text summaries tend to lose.
- **Untrusted content never enters summaries as instructions:** facts extracted from untrusted tool output are tagged `source: untrusted` and rendered inside an untrusted block.
- **Async pre-compaction:** after a turn completes with usage > 70%, compaction runs in the background so the next turn starts fast (`PERF-007`).

### 4.4 Warning Thresholds (`AI-010`)

| Threshold | Signal | UI / Behavior |
| :--- | :--- | :--- |
| ≥ 70% of `usable_input` | `info` | `ContextBudgetMeter` (`SCR-013`) turns amber; background pre-compaction scheduled |
| ≥ 80% | `warning` | Synchronous compaction before dispatch |
| ≥ 95% after compaction | `critical` | Emergency compaction (§6); UI suggests starting a new thread or switching to a larger-context model |
| Turn alone > `usable_input` | `overflow` | `ERR_AI_CONTEXT_OVERFLOW` (`400`) after emergency path fails |

Budget telemetry is attached to `chat.stream.completed` metadata (`prompt_tokens`) and to `ai_usage_logs` (`AI-016`).

### 4.5 Attachments & Large Inputs

- Attachments ≤ 8,000 tokens (or ≤ 25% slot, whichever is smaller) are inlined as untrusted context.
- Larger files are indexed transiently through the RAG pipeline (conversation-scoped, `knowledge_documents.workspace_id = NULL`, purged with the conversation) and only top-ranked chunks are injected ([RAG-ARCHITECTURE.md](RAG-ARCHITECTURE.md)).
- Images are passed only to `supports_vision=1` models; otherwise OCR text substitutes the image ([VISION-ENGINE.md](VISION-ENGINE.md)).

### 4.6 Model Switch Mid-Conversation

When `ModelRouter` changes the model (user override in `SCR-013` or fallback), the budget is recomputed for the new `context_window`. Switching to a smaller window triggers compaction before the first call; the compaction summary is model-agnostic and reused.

## 5. Data Flow

```mermaid
flowchart TB
    Req["Turn + Resolved ModelConfig"] --> Budget["TokenBudgetTracker\n(usable_input, slots)"]
    Budget --> Fixed["Fill fixed slots 1-4"]
    Fixed --> Elastic["Fill elastic slots 5-9 by priority"]
    Elastic --> Check{"Projected > 80%?"}
    Check -- "No" --> Out["Ordered message list -> LLMProviderAdapter"]
    Check -- "Yes" --> Compact["ConversationCompactor\n(oldest turns -> CompactionSummary)"]
    Compact --> Persist[("messages role='system'\ncompaction_summary")]
    Compact --> Recheck{"Fits?"}
    Recheck -- "Yes" --> Out
    Recheck -- "No" --> Emergency["Emergency path:\nreduce tools, drop RAG, shrink summary"]
    Emergency --> Final{"Fits?"}
    Final -- "Yes" --> Out
    Final -- "No" --> Err["ERR_AI_CONTEXT_OVERFLOW"]
```

## 6. Error Handling

- **Emergency compaction order** (`AI-ENGINE.md` §6): (1) reduce current-turn tool outputs to head/tail 2 KB each, (2) drop retrieved context, (3) drop pinned memories below `importance` 8, (4) re-summarize compaction summary to ≤ 300 tokens, (5) keep only the last 2 turn pairs. If still over, return `ERR_AI_CONTEXT_OVERFLOW` with guidance.
- **Compactor model unavailable:** falls back to deterministic truncation (drop oldest turns, keep artifacts list extracted by regex) and flags the conversation for later compaction.
- **Tokenizer missing for a model:** uses the estimate path with margin and logs once per model.

## 7. Security & Performance Considerations

- **Pinned system context is inviolable.** Layers 1–3 are never summarized, trimmed, or reordered (`TC-UNIT-07`).
- **Taint survives compaction.** If any summarized span contained untrusted content, the conversation's next turn starts with `untrusted_taint` evaluated from the summary's `source: untrusted` entries (`SEC-007`).
- **Secret hygiene.** Compaction input passes through `SecretRedactor`; summaries never contain API keys or tokens (`SEC-006`).
- **Cost.** Compaction runs on the cheapest warm local model; cloud models are never used for compaction unless the conversation itself is already routed to cloud with consent.
- **Latency.** Token counting uses cached tokenizers (`< 2 ms` per 1k tokens); background pre-compaction keeps compaction off the interactive path in the common case.

## 8. Edge Cases

- **Very long single tool output (e.g. 5 MB log):** stored to a temp file referenced by `ToolResult`, `64 KB` cap for context, and `ToolOutputReducer` head/tail plus error-line extraction.
- **User edits or deletes an old message:** compaction summaries covering that message are invalidated and regenerated lazily on the next turn.
- **Voice turns:** smaller default history (last 3 turn pairs) to keep first-token latency low on `router`-class models.
- **Branching / regenerate:** regenerating a reply reuses the same budget snapshot so results are comparable.

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-AI-01`, `AC-AI-04` in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Testing:** `TC-UNIT-07` (`ContextManager` & `TokenBudgetTracker`) in [UNIT-TEST-PLAN.md](../12-testing/UNIT-TEST-PLAN.md); long-conversation fidelity evaluation (summary retains artifacts and decisions) in [AI-EVALUATION.md](AI-EVALUATION.md) (`TEST-001`, `TEST-005`).

## 10. Related Documents

- [AI-ENGINE.md](AI-ENGINE.md) | [PROMPT-MANAGEMENT.md](PROMPT-MANAGEMENT.md) | [MEMORY-ENGINE.md](MEMORY-ENGINE.md) | [RAG-ARCHITECTURE.md](RAG-ARCHITECTURE.md) | [MODEL-ROUTING.md](MODEL-ROUTING.md)
