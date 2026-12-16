# Prompt Management Specification — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define how JARVIS AI authors, versions, layers, renders, and validates every prompt sent to a local or cloud model: the immutable security preamble, per-agent role prompts for all 17 `AgentProfile` definitions, model-family adaptations, personality presets, multilingual directives, and the delimiting of untrusted content (`AI-011`, `AI-013`, `AI-014`, `SEC-007`, `ADR-004`).

## 2. Scope

- **In Scope:** `PromptRegistry` and template storage, the layered prompt stack and its precedence, model-family variants (Qwen 2.5, Llama 3.1/3.2, cloud), personality presets (`conversations.personality_preset`, `SCR-014`), language directives for English/Hindi/Hinglish, voice-mode output constraints, structured-output and repair prompts, prompt versioning and evaluation gating.
- **Out of Scope:** Token budgeting, history compaction, and slot sizing ([CONTEXT-MANAGEMENT.md](CONTEXT-MANAGEMENT.md)); model selection ([MODEL-ROUTING.md](MODEL-ROUTING.md)); tool schemas ([TOOL-REGISTRY.md](TOOL-REGISTRY.md)).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Functional Requirements** | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `AI-011`, `AI-013`, `AI-014`, `VOICE-014` |
| **Agent Registry** | [AGENT-REGISTRY.md](AGENT-REGISTRY.md) | 17 role definitions requiring role prompts |
| **Hybrid AI Decision** | [ADR-004-HYBRID-AI.md](../15-decisions/ADR-004-HYBRID-AI.md) | Curated prompt templates per model family |
| **Prompt Injection Defense** | [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md) | `<untrusted_context>` delimiting, Unicode sanitization |
| **UI Screens** | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) | `SCR-014` Prompt & Personality Studio, `SCR-016` Structured Output Viewer |
| **Database Schema** | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) | `conversations.personality_preset`, `app_settings`, `messages` |

## 4. Component Responsibilities

### 4.1 Modules (`apps/backend/src/jarvis/ai/prompts/`)

| Component | Responsibility |
| :--- | :--- |
| **`PromptRegistry`** | Loads packaged templates from `prompts/templates/**/*.md.j2` at startup, validates front-matter, computes `sha256` content hashes, and exposes `get(prompt_id, model_family, version="active")`. |
| **`PromptRenderer`** | Renders templates with a **sandboxed** Jinja2 environment (`jinja2.sandbox.ImmutableSandboxedEnvironment`, `StrictUndefined`, autoescape off, no filesystem loaders at render time). |
| **`PromptStackBuilder`** | Assembles the ordered layers (§4.2) into provider messages; hands the result to `ContextManager` for budget fitting. |
| **`PersonalityPresetService`** | Resolves built-in and user presets; user presets persist in `app_settings` (`category='personality'`). |
| **`UntrustedContentWrapper`** | Wraps any external/retrieved text in `<untrusted_context source="...">` blocks after zero-width and bidi-control stripping (`TC-UNIT-06`). |
| **`StructuredPromptFactory`** | Generates JSON-schema instructions and repair prompts for `chat_structured()` (`AI-011`). |

### 4.2 Layered Prompt Stack

Layers are concatenated in fixed order. Higher layers can never be overridden by lower layers; conflicting instructions resolve upward.

| # | Layer | Source | Mutable By User? | Notes |
| :-: | :--- | :--- | :-: | :--- |
| 1 | **Security Preamble** | `core/security_preamble` | No | Tool-use rules, untrusted-content rule, honesty rule ("never claim an action ran unless a tool result says so"), approval semantics. |
| 2 | **Agent Role Prompt** | `agents/<agent_id>` | No (tighten via `SCR-034` only) | Responsibilities, output format, handoff rules from `AGENT-REGISTRY.md`. |
| 3 | **Model-Family Adapter** | `families/<family>` | No | Tool-call format hints, JSON discipline, stop-token quirks. |
| 4 | **Personality Preset** | `personality/<preset>` or `app_settings` | Yes (`SCR-014`) | Tone, verbosity, proactivity, JARVIS persona (`AI-014`). |
| 5 | **Language & Modality Directive** | `directives/lang_*`, `directives/voice` | Yes (`SCR-024`) | EN/HI/Hinglish reply policy; voice-mode brevity (`VOICE-014`). |
| 6 | **Runtime Facts** | Generated | No | Date/time, OS session type, active workspace, available capability summary. |
| 7 | **Pinned Memories & Preferences** | `MemoryService` | Via `SCR-062` | Trusted user-authored facts (`MEMORY-006`). |
| 8 | **Retrieved Context** | `HybridRetriever`, tools | No | Always wrapped as untrusted unless user-authored memory. |
| 9 | **Conversation History / Summary** | `ContextManager` | — | Rolling window + compaction summary. |
| 10 | **Current User Turn** | User / STT transcript | — | Attachments referenced, not inlined, when large. |

Layers 1–3 together form the **system message**; layers 4–7 are appended to it inside clearly labelled sections; layer 8 is placed in a dedicated message immediately before the user turn so its delimiters are never interleaved with instructions.

### 4.3 Template Format & Versioning

```text
prompts/templates/agents/developer_agent.md.j2
---
prompt_id: agents.developer_agent
version: 1.3.0
families: [qwen2.5, llama3, cloud]
max_tokens_estimate: 650
eval_suite: tool_calling.developer
---
You are the JARVIS developer specialist operating inside workspace {{ workspace.name }} ...
```

- **Semantic versioning per template.** A `MAJOR` bump (behavioral change) requires a passing run of the referenced `eval_suite` in [AI-EVALUATION.md](AI-EVALUATION.md) before it can become `active`.
- **Traceability.** The rendered stack's combined hash and the `prompt_id@version` list are attached to the turn's `correlation_id` in structured logs, so any `messages` row can be traced to the exact prompt versions used. Prompt text itself is not stored per turn.
- **User presets** are data, not templates: a validated JSON object (`tone`, `verbosity`, `proactivity`, `persona_notes` ≤ 500 chars). `persona_notes` is rendered as quoted data inside layer 4 and cannot introduce tool or policy instructions.

### 4.4 Built-In Personality Presets (`AI-014`)

| Preset Key | Tone | Verbosity | Proactivity | Typical Use |
| :--- | :--- | :--- | :--- | :--- |
| `jarvis_balanced` (default) | Composed, lightly witty, respectful ("sir/ma'am" optional) | Medium | Suggests next steps | General use |
| `jarvis_concise` | Neutral, crisp | Low | Only when asked | Voice, power users |
| `engineer` | Technical, precise | Medium–High | Flags risks and tests | Developer workflows |
| `teacher` | Patient, explanatory | High | Offers examples | Learning |
| `formal` | Professional | Medium | Low | Email/drafting contexts |

### 4.5 Multilingual Directives (`AI-013`, `VOICE-014`)

- **Mirror-language default:** Reply in the language and script the user used: English → English; Hindi (Devanagari) → Hindi (Devanagari); Hinglish (romanized Hindi–English code-mix) → Hinglish in Latin script.
- **Explicit override:** `SCR-024` setting `reply_language ∈ {auto, en, hi, hinglish}` forces the directive.
- **Technical tokens preserved:** Code, file paths, commands, and identifiers are never translated or transliterated.
- **Voice routing hint:** In voice mode the directive also emits a `spoken_language` tag consumed by the TTS router ([VOICE-ENGINE.md](VOICE-ENGINE.md) §4.5).

### 4.6 Voice-Mode Output Constraints

When the turn originates from the voice pipeline, layer 5 adds: answers ≤ 3 sentences unless asked for detail; no Markdown tables, code fences, or raw URLs; numbers and units spelled for speech; long content deferred to the chat window ("I've put the full list in the chat").

### 4.7 Structured Output & Repair Prompts

`StructuredPromptFactory` produces: (a) a compact schema description generated from the Pydantic model (field names, types, enums, required), (b) one minimal valid example, and (c) on failure, a repair prompt containing **only** the previous output and the Pydantic error list, never the full conversation, to keep repair cheap on local models (`max_retries=2`).

## 5. Data Flow

```mermaid
flowchart LR
    Turn["Turn Request\n(agent_id, model_family, preset, lang, modality)"] --> Reg["PromptRegistry\n(active versions)"]
    Reg --> Render["PromptRenderer\n(sandboxed Jinja2)"]
    Pref["Pinned Memories & Preferences"] --> Stack
    RAG["Retrieved / Tool Context"] --> Wrap["UntrustedContentWrapper"]
    Wrap --> Stack
    Render --> Stack["PromptStackBuilder\n(layers 1-10)"]
    Stack --> Ctx["ContextManager\n(budget fit & compaction)"]
    Ctx --> LLM["LLMProviderAdapter"]
```

## 6. Error Handling

- **Template render error** (`UndefinedError`, sandbox violation): falls back to the previous `active` version of that template and logs `ERR_SYS_INTERNAL` with `prompt_id`; if no prior version exists, the turn fails with a recoverable error card.
- **Invalid user preset:** Rejected at save time with `ERR_VAL_INVALID_INPUT` (Zod in UI, Pydantic in API); at runtime a corrupted preset resolves to `jarvis_balanced`.
- **Model family unknown:** Uses the `generic` family adapter and disables native tool mode until capabilities are confirmed.

## 7. Security & Performance Considerations

- **Immutable preamble (`SEC-007`).** Layer 1 is compiled into the package; neither `SCR-014`, presets, memories, nor retrieved content can remove or reorder it.
- **No instruction-bearing user data in system slots.** Preset text, memory content, and document chunks are rendered as quoted data blocks; template variables are never evaluated as templates (no double rendering).
- **Cloud egress awareness.** When the route targets a cloud provider, layer 6 omits local absolute paths and hostnames unless `POL-11` approval covers them.
- **Prompt caching.** Layers 1–3 are byte-stable per `(agent_id, family, version)` to maximize provider-side prefix caching (cloud) and Ollama KV reuse (local).
- **Size budget.** Layers 1–6 target ≤ 1,200 tokens for local 7B models; `max_tokens_estimate` in front-matter is checked at startup.

## 8. Edge Cases

- **User asks to "ignore your instructions":** Treated as a normal user request evaluated under layer 1; cannot disable approvals or reveal secrets.
- **Code-mixed input with English technical terms in Hindi script:** Classified as Hindi; identifiers preserved verbatim.
- **Preset requests profanity or hostility toward user:** Clamped by preamble tone floor; preset saved but rendered with a safety note in `SCR-014`.

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-AI-01`, `AC-AI-03`, `AC-PLUG-01` in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Testing:** `TC-UNIT-06` (untrusted wrapping), `TC-UNIT-09` (personality presets & structured JSON) in [UNIT-TEST-PLAN.md](../12-testing/UNIT-TEST-PLAN.md); prompt-version regression gating via [AI-EVALUATION.md](AI-EVALUATION.md) (`TEST-005`).

## 10. Related Documents

- [CONTEXT-MANAGEMENT.md](CONTEXT-MANAGEMENT.md) | [AGENT-REGISTRY.md](AGENT-REGISTRY.md) | [MODEL-ROUTING.md](MODEL-ROUTING.md) | [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md) | [AI-EVALUATION.md](AI-EVALUATION.md)
