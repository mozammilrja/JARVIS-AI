# API Security — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define transport, authentication, origin isolation, rate-limiting, and payload-validation controls protecting the local FastAPI control plane from malicious browser pages or local unprivileged processes (`SEC-008`, `API-005`, `API-008`).

## 2. Security Controls

1. **Loopback Isolation (`SEC-008`):** FastAPI binds strictly to `127.0.0.1` on an ephemeral port (or configured localhost port), never `0.0.0.0`.
2. **Per-Boot Cryptographic Session Token:** Tauri generates a 256-bit random token (`secrets.token_urlsafe(32)`) at launch, passes it to Python via `stdin` pipe (not environment/CLI args), and requires `Authorization: Bearer <token>` on every REST endpoint except `/api/v1/health`.
3. **DNS Rebinding & CORS Protection (`API-008`):** Reject any HTTP `Host` header not matching `127.0.0.1:*` or `localhost:*`; allow CORS origins solely from `tauri://localhost` (and dev Vite origin `http://localhost:1420` in dev mode).
4. **Input & Payload Bounds (`API-002`, `API-005`):**
   - Max JSON body size: `2 MB` (multipart file/image uploads bounded to `25 MB`).
   - Sliding-window rate limit for mutating endpoints (`60 req/min` default) to contain runaway loops.
5. **Log Scrubbing:** Authorization headers and bearer tokens are stripped before access logging.

## 3. Related Documents

- [SECURITY-ARCHITECTURE.md](../09-security/SECURITY-ARCHITECTURE.md) | [SECRET-MANAGEMENT.md](../09-security/SECRET-MANAGEMENT.md) | [WEBSOCKET-SPECIFICATION.md](WEBSOCKET-SPECIFICATION.md)
