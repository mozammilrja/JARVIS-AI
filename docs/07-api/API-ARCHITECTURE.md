# API Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the local transport architecture linking the Tauri 2 React frontend to the Python FastAPI core via versioned REST (`/api/v1/*`) and bidirectional WebSocket (`/ws/v1/events`) channels (`ADR-001`, `API-001`–`API-008`).

## 2. Transport Boundaries

| Channel | Protocol | Binding | Auth Mechanism | Primary Use |
| :--- | :--- | :--- | :--- | :--- |
| **REST Control Plane** | HTTP/1.1 (`127.0.0.1:ephemeral`) | Loopback only | `Authorization: Bearer <boot_token>` | CRUD, search, triggers, approvals, config |
| **Realtime Event Stream** | WebSocket (`ws://127.0.0.1:ephemeral/ws/v1/events`) | Loopback only | Initial auth frame or query/header token | Token streaming, voice state/levels, telemetry, E-Stop |
| **Tauri Native IPC** | Rust `invoke()` | In-process | Tauri v2 Capabilities ACL | Keyring secrets, tray, hotkeys, portal token handoff |

## 3. Versioning, Serialization & Contracts

- **URI Prefix:** `/api/v1` (breaking changes bump to `/api/v2`).
- **Schema Authority:** [`OPENAPI.yaml`](OPENAPI.yaml) is the authoritative contract used to validate Pydantic v2 models (`apps/backend`) and generate TypeScript client types (`packages/shared-types`).
- **Standard Envelope:** Errors follow [`API-ERROR-CATALOG.md`](API-ERROR-CATALOG.md); paginated collections return `{ "items": [...], "total": int, "limit": int, "offset": int }`.

## 4. Related Documents

- [Local Python plugin SDK](PLUGIN-SDK.md) | [REST-API-SPECIFICATION.md](REST-API-SPECIFICATION.md) | [OPENAPI.yaml](OPENAPI.yaml) | [WEBSOCKET-SPECIFICATION.md](WEBSOCKET-SPECIFICATION.md) | [API-SECURITY.md](API-SECURITY.md)
