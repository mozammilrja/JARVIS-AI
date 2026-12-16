# Secret Management — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Ensure all API keys, OAuth credentials, and session tokens are stored securely in the Ubuntu OS keyring (`libsecret` / GNOME Keyring) and never persisted in plaintext files, SQLite, or logs (`SEC-006`).

## 2. Secret Storage Architecture

| Secret Type | Storage Location | Access Pattern |
| :--- | :--- | :--- |
| Cloud LLM Keys (OpenAI, Anthropic, Gemini) | OS Keyring (`service="jarvis-ai"`, `account="provider:<id>"`) | Read lazily at adapter invocation; masked in UI (`sk-...4f9a`) |
| GitHub / CalDAV / IMAP / MCP Env Tokens | OS Keyring (`account="mcp:<server>:<var>"` etc.) | Injected only into approved adapter/process env |
| Per-Boot Backend Auth Token | Ephemeral RAM only (Rust <-> Python `stdin` pipe) | Rotated every app launch (`SEC-008`) |

## 3. Log Redaction & Leak Prevention

- A global `SecretRedactor` filter runs on Python `logging`, exception tracebacks, `audit_logs.details_redacted_json`, and `approval_requests.args_redacted_json`.
- Detects both exact active keyring secret values (via in-memory SHA/prefix matcher) and common token regexes (`sk-*`, `AIza*`, `ghp_*`, `Bearer *`).

## 4. Edge Cases

- **Headless/Unlocked Keyring:** If GNOME Keyring is locked or `org.freedesktop.secrets` is unavailable, `SCR-085` alerts the user cleanly and blocks saving cloud keys rather than silently falling back to plaintext files.

## 5. Related Documents

- [API-SECURITY.md](../07-api/API-SECURITY.md) | [AUDIT-LOGGING.md](AUDIT-LOGGING.md) | [DATA-PRIVACY.md](DATA-PRIVACY.md)
