# LLM Provider Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the unified `LLMProviderAdapter` abstraction, local-first Ollama integration, optional consent-gated cloud adapters (OpenAI, Anthropic, Gemini, custom OpenAI-compatible endpoints), OS keyring credential handling, and on-demand model lifecycle management (`AI-006`, `AI-015`, `AI-016`, `PERF-008`, `ADR-004`).

## 2. Scope

- **In Scope:** `LLMProviderAdapter` interface, concrete adapters (`OllamaAdapter`, `LlamaCppAdapter`, `OpenAIAdapter`, `AnthropicAdapter`, `GeminiAdapter`), `ai_providers` persistence, OS keyring secret resolution, Cloud Egress Guard (`POL-11`), `ModelLifecycleManager` idle unloading, and circuit breakers.
- **Out of Scope:** Dynamic model selection rules and fallback ordering ([MODEL-ROUTING.md](MODEL-ROUTING.md)) and prompt templating ([PROMPT-MANAGEMENT.md](PROMPT-MANAGEMENT.md)).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Hybrid AI Decision** | [ADR-004-HYBRID-AI.md](../15-decisions/ADR-004-HYBRID-AI.md) | Hybrid local-first architecture rationale |
| **Security & Secrets** | [SECRET-MANAGEMENT.md](../09-security/SECRET-MANAGEMENT.md), [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | OS keyring (`SEC-006`) and Cloud Egress consent (`POL-11`) |
| **Data Privacy** | [DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md) | Offline-Only Lock and PII egress scanning |
| **Database Schema** | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) | `ai_providers`, `model_configs`, `ai_usage_logs` |
| **REST API** | [REST-API-SPECIFICATION.md](../07-api/REST-API-SPECIFICATION.md) | `GET/PUT /api/v1/ai/providers`, `GET /api/v1/ai/usage` |

## 4. Component Responsibilities

### 4.1 `LLMProviderAdapter` Contract (`apps/backend/src/jarvis/ai/providers/`)
Every provider implements a uniform AsyncIO protocol (`LOW-LEVEL-DESIGN.md`):
- `provider_type: Literal['ollama','openai','anthropic','gemini','custom_openai']`
- `is_local: bool`
- `async def chat_stream(request: LLMRequest, cancel_token: CancellationToken) -> AsyncIterator[LLMStreamChunk]`
- `async def chat_structured(request: LLMRequest, schema: type[BaseModel], cancel_token: CancellationToken) -> BaseModel`
- `async def embed(texts: list[str], model_name: str) -> list[list[float]]`
- `async def health_check() -> ProviderHealth` (latency, loaded models, error code)
- `async def unload_model(model_name: str) -> bool` (frees VRAM/RAM via Ollama `keep_alive=0`)

### 4.2 Supported Adapters
| Adapter | `provider_type` | Auth / Endpoint | Key Capabilities |
| :--- | :--- | :--- | :--- |
| **Ollama (Primary)** | `ollama` | `http://127.0.0.1:11434` (no key) | Chat, tool calling, structured JSON, vision (`Qwen2.5-VL`/`LLaVA`), embeddings (`nomic-embed-text`), dynamic tag discovery |
| **llama.cpp Fallback** | `custom_openai` | Local OpenAI-compatible HTTP | Alternative local inference server (`TECHNOLOGY-STACK.md`) |
| **OpenAI (Optional)** | `openai` | `keyring_ref` via `SecretStorage` | GPT chat, vision, native tool schemas, JSON schema mode |
| **Anthropic (Optional)** | `anthropic` | `keyring_ref` via `SecretStorage` | Claude chat, vision, tool use |
| **Gemini (Optional)** | `gemini` | `keyring_ref` via `SecretStorage` | Gemini chat, multimodal vision, structured output |

### 4.3 `ModelLifecycleManager` & Resource Governance (`PERF-008`)
- Tracks `last_used_at` per loaded local model (`model_configs.idle_unload_seconds`, default `300s`).
- Background timer triggers `unload_model()` on idle models to reclaim VRAM/RAM and meet the `< 300 MB` idle core RSS target (`PERF-002`).
- Manual immediate unload exposed via `SCR-010` Quick Diagnostics Drawer.

### 4.4 Cloud Egress Guard & Keyring Integration (`SEC-005`, `SEC-006`, `POL-11`)
- Raw API keys are stored strictly in GNOME Keyring / `libsecret`; `ai_providers.keyring_ref` holds only the symbolic lookup key (`DATA-DICTIONARY.md`).
- When `Offline Lock` (`app_settings`) is enabled, all non-local adapters (`is_local = 0`) immediately refuse requests without initiating sockets.
- When `ai_providers.requires_cloud_consent = 1` or payload includes local workspace code, files, memories, or screenshots, `CloudEgressGuard` scans for secrets/PII, redacts detected tokens, and pauses for `High` approval (`POL-11`) showing provider name and payload preview (`SCR-090`).

## 5. Data Flow

```mermaid
flowchart TB
    Req["LLMRequest (Messages, Tools, Attachments)"] --> Lock{"Offline Lock Active?"}
    Lock -- "Yes & !is_local" --> Block["Reject / Reroute to Local Fallback"]
    Lock -- "No" --> LocalCheck{"is_local == 1?"}
    LocalCheck -- "Yes" --> Ollama["OllamaAdapter (127.0.0.1:11434)"]
    LocalCheck -- "No" --> Egress["CloudEgressGuard: Secret Scan + POL-11 Approval"]
    Egress -- "Approved" --> Keyring["Fetch API Key from OS Keyring"]
    Keyring --> Cloud["OpenAI / Anthropic / Gemini Adapter (httpx)"]
    Ollama --> Usage["Log Tokens, Latency & Cost -> ai_usage_logs"]
    Cloud --> Usage
```

## 6. Error Handling

- **Provider Circuit Breaker (`ERROR-HANDLING.md`):** 3 consecutive connection/5xx errors trip a provider's circuit breaker to `OPEN` for `60s`, immediately routing eligible requests to the next fallback model (`AI-008`) instead of hanging.
- **Rate Limits (`ERR_AI_RATE_LIMITED` / HTTP `429`):** Parses `Retry-After` headers, applies jittered backoff for bounded retries (max 1 retry on interactive chat), or fails over to local Ollama.
- **Unreachable Local Ollama (`ERR_AI_PROVIDER_OFFLINE`):** Returns clear remediation (`"Start ollama serve or verify port 11434"`) surfaced in `SCR-002`, `SCR-010`, and `SCR-018`.
- **Locked Keyring:** Returns recoverable auth error prompting user to unlock GNOME Keyring (`SCR-085`) without leaking key references.

## 7. Security & Performance Considerations

- **Zero Secret Leakage (`SEC-006`):** HTTP client debug logging is disabled for `Authorization` / `x-api-key` headers; `SecretRedactor` scrubs `sk-*`, `AIza*`, and bearer patterns from all logs and error responses.
- **Local Socket Binding:** Local Ollama connections default strictly to loopback `127.0.0.1` unless the user explicitly configures a LAN URL.
- **Pooled Async HTTPX:** Each adapter reuses a bounded `httpx.AsyncClient` connection pool with explicit connect (`5s`), read (`60s` streaming chunk), and total turn timeouts (`SEC-009`).

## 8. Edge Cases

- **Custom OpenAI Endpoint Spoofing:** Custom base URLs require `https://` unless pointing to `127.0.0.1` or `localhost`, preventing accidental plaintext credential transmission.
- **Model Pulled Externally in Ollama:** `GET /api/v1/ai/models` queries Ollama `/api/tags` dynamically and reconciles newly pulled local models into `model_configs`.
- **Token Usage Omission by Provider:** If a streaming provider omits usage counts on early cancellation, `UsageTracker` estimates prompt/completion tokens locally so `ai_usage_logs` remains accurate (`AI-016`).

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-AI-01`, `AC-AI-02`, `AC-AI-04` in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Testing:** Mocked HTTPX adapter transport tests (`TEST-002`), Offline Lock and Cloud Egress approval bypass tests (`TEST-004`), and model load/unload telemetry checks (`PERF-008`, `TEST-007`) in [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md).

## 10. Related Documents

- [AI-ENGINE.md](AI-ENGINE.md) | [MODEL-ROUTING.md](MODEL-ROUTING.md) | [SECRET-MANAGEMENT.md](../09-security/SECRET-MANAGEMENT.md) | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | [ADR-004-HYBRID-AI.md](../15-decisions/ADR-004-HYBRID-AI.md)
