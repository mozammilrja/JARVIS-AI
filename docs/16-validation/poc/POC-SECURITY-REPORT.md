# POC Security Report — Phase 0 / Early Phase 1

**Version:** 1.0.0 | **Status:** Measured | **Date:** 2026-12-16

---

## 1. Controls Implemented and Exercised

| Control | Requirement | Evidence |
| :--- | :--- | :--- |
| Refuse to run as root | `SEC-001` | `jarvis.main` exits when `os.geteuid() == 0` |
| Bind loopback only, per-boot token (≥ 32 chars, 0600 file or stdin) | `SEC-008`, `API-008` | Live stack: unauthenticated request → `401` |
| Host header and Origin allowlist, 2 MB body cap, mutating-request rate limit | `SEC-008` | `apps/backend/tests/test_security.py` |
| WebSocket first-frame auth within 2 s (close `4001`) | `API-003` | `apps/backend/tests/test_security.py` |
| Every action goes through `ToolRegistry` → schema → policy → approval → audit | `SEC-002`, `SEC-015` | `apps/backend/tests/test_security.py`, `apps/backend/tests/test_chat_and_core.py` |
| `PathGuard`: `realpath`, `..`/NUL rejection, symlink escape, sensitive names | `SEC-004` | Tests; live check: `file.read_text /etc/passwd` → `ERR_SEC_PATH_OUTSIDE_ROOT` |
| Approvals bound to an argument hash, single-use, 300 s expiry | `SEC-005` | Tests |
| SHA-256 hash-chained audit log, append-only trigger | `SEC-012` | Live stack: chain valid, 5 entries checked |
| Emergency Stop cancels in-flight tasks and pending approvals | `SEC-010`, `SEC-011` | Tests |
| Secrets in the OS keyring only; redaction in logs | `SEC-006` | `security/keyring.py`, `logging_setup.redact` |
| Untrusted tool output wrapped before it reaches the LLM | `SEC-007` | `ai/prompts.wrap_untrusted` |
| Markdown rendered with `skipHtml`; ESLint bans `dangerouslySetInnerHTML`; CSP in `index.html` | `SEC-009` | `Markdown.test.tsx` |

## 2. Not Yet Covered

- **SafeExecutor allowlist.** A general executable allowlist (`SEC-003`) is not yet built. The only subprocess path today is the fixed-argv, shell-free `run_argv` call in the platform adapter.
- **Prompt injection.** No adversarial prompt-injection corpus exists yet (`TEST-004`).
- **Tauri security.** Tauri capabilities, CSP enforcement in the WebView and sidecar supervision are blocked on the Tauri toolchain.
- **Cloud egress.** There is no cloud provider path yet, so `POL-11` egress approval has not been exercised.

## 3. Related Documents

- [SECURITY-ARCHITECTURE.md](../../09-security/SECURITY-ARCHITECTURE.md) | [PERMISSION-MATRIX.md](../../09-security/PERMISSION-MATRIX.md) | [SECURITY-TEST-PLAN.md](../../12-testing/SECURITY-TEST-PLAN.md)
