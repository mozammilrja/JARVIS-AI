# Model Routing Specification — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify how `ModelRouter` selects the optimal local or user-approved cloud model per conversation, per agent role, and per task capability (`chat`, `vision`, `embedding`, `coding`, `router`), while enforcing configurable fallback chains, Offline Lock rules, and hardware resource budgets (`AI-007`, `AI-008`, `AI-015`).

## 2. Scope

- **In Scope:** `ModelRouter` resolution algorithm, `model_configs` schema usage, capability matching, per-conversation and per-agent bindings (`SCR-013`, `SCR-032`), fallback chain traversal, and VRAM/RAM degradation policies.
- **Out of Scope:** Provider HTTP/SDK transport details ([LLM-PROVIDER-ARCHITECTURE.md](LLM-PROVIDER-ARCHITECTURE.md)) and agent prompt templates ([PROMPT-MANAGEMENT.md](PROMPT-MANAGEMENT.md)).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Functional Requirements** | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `AI-007`, `AI-008`, `AI-015`, `VISION-001`, `MEMORY-008` |
| **Database Schema** | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) | `model_configs`, `ai_providers`, `conversations` |
| **Technology Stack** | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) | Default Ollama models (`Qwen 2.5`, `Llama 3.1/3.2`, `nomic-embed-text`, `Qwen2.5-VL`) |
| **UI Screens** | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) | `SCR-013` Model Selector, `SCR-018` Offline View, `SCR-032` Agent Registry |

## 4. Component Responsibilities

### 4.1 Resolution Precedence (`ModelRouter.resolve()`)
`ModelRouter` resolves a target `ModelConfig` + ordered fallback list using strict deterministic precedence:
1. **Explicit Per-Request / Conversation Override:** `conversations.model_config_id` when set by the user in `SCR-013`.
2. **Per-Agent Binding:** Configured model assigned to the active `AgentProfile` in `SCR-032` (e.g., `developer_agent` -> `coding` capability; `vision_agent` -> `vision` capability; `supervisor_agent` -> `router` capability).
3. **Task Capability Default:** `model_configs.is_default = 1` matching required `capability` (`chat`, `vision`, `embedding`, `coding`, `router`) and feature flags (`supports_tools = 1`, `supports_vision = 1`).
4. **System Fallback Chain:** Recursive traversal of `model_configs.fallback_model_id` (cycle-checked, max depth `4`).

### 4.2 Capability & Hardware Routing Tiers
| Workload Class | Capability Key | Preferred Local Tier | Optional Cloud Tier (Consent-Gated) |
| :--- | :--- | :--- | :--- |
| **Routing / Classification / Voice Commands** | `router` | Fast 3B–7B quantized local (Qwen 2.5 / Llama 3.2) | None needed (local <300ms target) |
| **General Chat & Summarization** | `chat` | 7B–14B local (Qwen 2.5 / Llama 3.1) | OpenAI / Anthropic / Gemini (`POL-11`) |
| **Code Generation, Diff & Debugging** | `coding` | 14B–32B coding model (Qwen 2.5 Coder) | Claude / GPT coding model (`POL-11`) |
| **Screenshot & Visual Error Analysis** | `vision` | `Qwen2.5-VL` / `LLaVA` (`supports_vision=1`) | Cloud Vision (`POL-11`) |
| **Semantic Memory & Document RAG** | `embedding` | `nomic-embed-text` (`768` dims) | Strictly local by default (`VECTOR-SEARCH.md`) |

### 4.3 Fallback Chain Rules (`AI-008`)
- Triggers automatically on `ERR_AI_PROVIDER_OFFLINE`, `ERR_AI_RATE_LIMITED`, circuit breaker `OPEN`, or missing capability (e.g., primary model lacks `supports_tools=1`).
- Never silently escalates from a local model to a cloud model when `Offline Lock` is active or `requires_cloud_consent=1` has not been approved (`SEC-005`).
- Emits an informational fallback badge to the UI stream metadata (`model_used` recorded accurately on `messages` and `ai_usage_logs`).

## 5. Data Flow

```mermaid
flowchart TD
    Start["Routing Request (agent_id, capability, needs_tools, needs_vision)"] --> Filter["Filter Enabled Providers & Offline Lock"]
    Filter --> Cand["Build Ordered Candidate Chain:\n1. Conversation Override -> 2. Agent Binding -> 3. Capability Default -> 4. fallback_model_id"]
    Cand --> Check{"Candidate Healthy & Capable?"}
    Check -- "Yes" --> Consent{"Cloud & Requires Consent?"}
    Consent -- "No / Approved" --> Dispatch["Dispatch to LLMProviderAdapter"]
    Consent -- "Rejected / Offline Lock" --> Next["Advance to Next Local Candidate"]
    Check -- "No (Circuit Open / Missing Flag)" --> Next
    Next --> Exhausted{"Chain Exhausted?"}
    Exhausted -- "No" --> Check
    Exhausted -- "Yes" --> Err["Return ERR_AI_PROVIDER_OFFLINE"]
```

## 6. Error Handling

- **Fallback Cycle Prevention:** `ModelRouter` validates `fallback_model_id` links at write time (`PATCH`/`PUT`) and tracks visited IDs at runtime to prevent infinite fallback loops.
- **Embedding Dimension Lock (`VECTOR-SEARCH.md`):** Routing refuses to mix an embedding model whose vector dimension != `768` (`memory_embeddings` / `document_chunk_embeddings`) unless a full re-index migration is triggered.
- **No Tool-Capable Model Available:** If the selected small model has `supports_tools = 0`, `ModelRouter` either falls back to a `supports_tools = 1` model or enables prompt-engineered structured JSON tool mode with strict Pydantic repair (`ADR-004`).

## 7. Security & Performance Considerations

- **No Silent Cloud Fallback (`SEC-005`, `SEC-014`):** A failed local Ollama call NEVER falls back to OpenAI/Anthropic/Gemini unless the user explicitly configured a cloud fallback AND granted cloud consent.
- **VRAM Contention Avoidance:** `ModelRouter` inspects active loaded models in `ModelLifecycleManager` and prefers an already-warm local model for lightweight routing/classification tasks to avoid thrashing GPU/RAM swaps (`PERF-002`, `PERF-008`).

## 8. Edge Cases

- **Deleted or Uninstalled Ollama Model:** If `conversations.model_config_id` points to a model removed from Ollama (`ollama rm`), `ModelRouter` logs a warning, seamlessly drops to the capability default, and notifies the user in `SCR-013`.
- **Vision Attachment on Non-Vision Chat Model:** When a user attaches a screenshot in a thread bound to a text-only chat model, `ModelRouter` routes the image analysis sub-step through `vision_agent` (`supports_vision=1`) or OCR (`RapidOCR`) before returning text context to the chat model.

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-AI-02` (offline local fallback without internet) in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Testing:** Unit tests for precedence, cycle detection, Offline Lock enforcement, and fallback chain traversal (`TEST-001`, `TEST-004`) in [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md).

## 10. Related Documents

- [LLM-PROVIDER-ARCHITECTURE.md](LLM-PROVIDER-ARCHITECTURE.md) | [AI-ENGINE.md](AI-ENGINE.md) | [AGENT-ARCHITECTURE.md](AGENT-ARCHITECTURE.md) | [VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md) | [ADR-004-HYBRID-AI.md](../15-decisions/ADR-004-HYBRID-AI.md)
