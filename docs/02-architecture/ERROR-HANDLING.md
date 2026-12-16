# Error Handling — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Establish uniform error classification, propagation, retry, degraded-mode fallback, and user-facing remediation across Rust (Tauri), React, and Python (FastAPI).

## 2. Error Taxonomy

| Category | Code Prefix | HTTP Status | Recoverable? | Standard Handling |
| :--- | :--- | :---: | :---: | :--- |
| **Validation / Schema** | `ERR_VAL_*` | `400` / `422` | Yes | Return field-level Pydantic/Zod errors; LLM gets schema hint for tool retry |
| **Auth / Session** | `ERR_AUTH_*` | `401` / `403` | Conditional | Refresh IPC session token or deny unauthorized origin |
| **Security / Policy** | `ERR_SEC_*` | `403` | Policy-gated | Block action, emit audit log, show user-readable policy explanation |
| **Provider / AI Offline** | `ERR_AI_*` | `502` / `503` | Yes | Trigger configured fallback chain (`AI-008`) or offline banner |
| **Desktop / Portal Denied** | `ERR_OS_*` | `403` / `501` | Yes | Surface Wayland portal or missing binary guidance with manual fallback |
| **Resource / Timeout** | `ERR_RES_*` | `408` / `429` | Yes | Cancel hung task cleanly; respect backoff |
| **Internal / Storage** | `ERR_SYS_*` | `500` | Logged | Redact secrets, capture correlation ID, display safe diagnostic card |

## 3. Resilience Patterns

1. **Circuit Breakers:** External RSS sources and cloud LLM providers trip to `OPEN` for 60s after 3 consecutive network/5xx failures, immediately routing to cached feeds or local Ollama fallback.
2. **Secret Redaction Filter:** A global Python `logging.Filter` and error serializer scrubs bearer tokens, API keys (`sk-*`, `AIza*`, `ghp_*`), and keyring values before writing logs or returning error details (`SEC-006`).
3. **Graceful Degradation:** Missing optional components (e.g., no GPU, Ollama stopped, no internet, Wayland portal cancelled) never crash the desktop shell; affected modules render explicit status banners with one-click recovery actions.

## 4. Related Documents

- [API-ERROR-CATALOG.md](../07-api/API-ERROR-CATALOG.md) | [FAILURE-RECOVERY.md](../10-automation/FAILURE-RECOVERY.md) | [TROUBLESHOOTING.md](../13-deployment/TROUBLESHOOTING.md)
