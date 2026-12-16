# API Error Catalog — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Standardize all REST and WebSocket error codes, HTTP status mappings, user remediation messages, and secret-redaction guarantees (`API-004`).

## 2. Standard Error Envelope

```json
{
  "code": "ERR_SEC_PATH_OUTSIDE_ROOT",
  "message": "Requested file path lies outside approved workspace roots.",
  "correlation_id": "01946f2c-8a1b-7c3d-9e10-abcdef123456",
  "recoverable": true,
  "details": { "policy": "SEC-004" }
}
```

## 3. Canonical Error Code Table

| Error Code | HTTP Status | Recoverable | Meaning & User Remediation |
| :--- | :---: | :---: | :--- |
| `ERR_VAL_INVALID_INPUT` | `422` | Yes | Request or tool argument failed Pydantic schema validation |
| `ERR_AUTH_UNAUTHORIZED` | `401` | Conditional | Missing or invalid per-boot bearer token |
| `ERR_AUTH_ORIGIN_DENIED` | `403` | No | Disallowed CORS/Origin header |
| `ERR_SEC_APPROVAL_REQUIRED` | `403` | Yes | Action requires explicit approval (`approval_id` returned) |
| `ERR_SEC_POLICY_DENIED` | `403` | No | Action blocked by `PERMISSION-MATRIX.md` |
| `ERR_SEC_PATH_OUTSIDE_ROOT` | `403` | Yes | Path traversal, unapproved directory, or unsafe symlink |
| `ERR_SEC_APP_EXCLUDED` | `403` | Yes | Vision capture blocked because excluded sensitive app is active |
| `ERR_SEC_EMERGENCY_STOP_ACTIVE` | `409` | Yes | Operation rejected while Emergency Stop lockdown is active |
| `ERR_AI_PROVIDER_OFFLINE` | `503` | Yes | Ollama or cloud provider unreachable; start Ollama or switch model |
| `ERR_AI_RATE_LIMITED` | `429` | Yes | Upstream cloud provider rate limit hit; retry or fallback local |
| `ERR_AI_CONTEXT_OVERFLOW` | `400` | Yes | Prompt exceeds model context window after compaction |
| `ERR_OS_PORTAL_DENIED` | `403` | Yes | User cancelled Wayland XDG Desktop Portal consent prompt |
| `ERR_OS_CAPABILITY_UNSUPPORTED` | `501` | Yes | Requested desktop action unsupported on current compositor |
| `ERR_RES_NOT_FOUND` | `404` | Yes | Requested resource ID does not exist |
| `ERR_RES_TIMEOUT` | `408` | Yes | Tool or workflow step exceeded execution timeout |
| `ERR_SYS_INTERNAL` | `500` | Logged | Unexpected server error (secrets scrubbed; see correlation ID) |

## 4. Related Documents

- [ERROR-HANDLING.md](../02-architecture/ERROR-HANDLING.md) | [OPENAPI.yaml](OPENAPI.yaml) | [API-SECURITY.md](API-SECURITY.md)
