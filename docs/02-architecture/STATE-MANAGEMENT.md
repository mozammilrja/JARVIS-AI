# State Management — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Establish clear ownership boundaries between persistent database state, backend in-memory runtime state, TanStack Query server cache, and Zustand client UI state.

## 2. State Ownership Matrix

| State Category | Authoritative Owner | Frontend Mirror | Persistence |
| :--- | :--- | :--- | :--- |
| **Conversations, Memories, Workflows, Sources, Audit Logs** | SQLite (`jarvis.db`) | TanStack Query Cache | Durable on disk (WAL) |
| **Secrets & API Keys** | OS Keyring (`libsecret`) | Masked boolean flags only | Encrypted OS keyring |
| **Active Streaming Chat / Agent Trace** | Backend Orchestrator + SQLite draft | Zustand streaming buffer | Persisted on turn end |
| **Voice Pipeline State & Audio Levels** | Backend `VoicePipeline` | Zustand `useVoiceStore` | Ephemeral (in-memory) |
| **Pending Approval Futures** | Backend `ApprovalEngine` + SQLite | Zustand + Query `approvals` | Persisted until resolved |
| **UI Layout, Sidebar Collapse, Orb Position, Theme** | Local React / Tauri Config | Zustand `persist` (`localStorage` / settings) | Local preferences |

## 3. Synchronization Rules

1. **Single Writer:** Frontend never mutates persistent state optimistically without server confirmation for security-sensitive entities (approvals, permissions, memory deletions).
2. **WS-Driven Cache Invalidation:** WebSocket domain events trigger targeted `queryClient.invalidateQueries()` calls—preventing aggressive HTTP polling (`PERF-003`).
3. **Emergency Stop State:** Triggers an immediate backend state transition (`IDLE` / `LOCKED_DOWN`) broadcast to all open Tauri windows synchronously.

## 4. Related Documents

- [FRONTEND-ARCHITECTURE.md](FRONTEND-ARCHITECTURE.md) | [DATABASE-ARCHITECTURE.md](../06-database/DATABASE-ARCHITECTURE.md) | [WORKFLOW-STATE-MACHINE.md](../10-automation/WORKFLOW-STATE-MACHINE.md)
