# CLAUDE.md — Claude Code Project Instructions

## 1. Project Overview

**JARVIS AI** is a local-first personal AI desktop assistant for Ubuntu 24.04 LTS (GNOME, Wayland/X11) built with **Tauri 2 + React + TypeScript** on the frontend and **Python + FastAPI + SQLite (WAL + sqlite-vec)** on the backend, orchestrated as a modular monolith inside a Turborepo monorepo.

## 2. Documentation Source of Truth

Always consult `docs/` before designing or editing code:
- **PRD & Traceability:** `docs/01-product/PRD.md`, `docs/16-validation/REQUIREMENTS-TRACEABILITY.md`
- **Architecture:** `docs/02-architecture/SYSTEM-ARCHITECTURE.md`, `docs/02-architecture/LOW-LEVEL-DESIGN.md`
- **AI & Agents:** `docs/03-ai/AGENT-ARCHITECTURE.md`, `docs/03-ai/TOOL-REGISTRY.md`
- **Database & API:** `docs/06-database/DATABASE-SCHEMA.md`, `docs/07-api/OPENAPI.yaml`, `docs/07-api/WEBSOCKET-SPECIFICATION.md`
- **Security:** `docs/09-security/SECURITY-ARCHITECTURE.md`, `docs/09-security/PERMISSION-MATRIX.md`
- **Roadmap & Tracker:** `docs/14-roadmap/IMPLEMENTATION-ROADMAP.md`, `docs/14-roadmap/IMPLEMENTATION-TRACKER.md`

## 3. Coding Standards

- **TypeScript / React:** Strict mode (`strict: true`), functional components, Tailwind CSS + shadcn/ui + ReUI, Zustand for client UI state, TanStack Query for server state, Zod + React Hook Form for all forms. No `any`.
- **Python / FastAPI:** Python 3.12+, full type annotations, Pydantic v2 schemas, AsyncIO non-blocking I/O, structured JSON logging with secret redaction, Ruff formatting/linting.
- **Rust / Tauri:** Minimal safe native bridge commands (`#[tauri::command]`), zero `unwrap()` in production paths, explicit error enums serialized to frontend.

## 4. Security Restrictions (Non-Negotiable)

- **No root execution.** Application runs strictly as standard user.
- **No unrestricted shell.** Every OS/file/git/docker action must execute through a registered, schema-validated tool in `ToolRegistry` with risk tier checks (`Low`, `Medium`, `High`, `Critical`).
- **Approval Engine:** Destructive actions, privileged requests, external messages, and sensitive-data cloud transmissions MUST pause for explicit user approval via `ApprovalEngine`.
- **Path Safety:** Canonicalize paths with `realpath`, reject traversal (`..`), and verify symlink targets remain within approved roots.
- **Secrets:** Use OS keyring only. Never write API keys to SQLite, `.env` in production, or logs.

## 5. Implementation Workflow

1. Check `docs/14-roadmap/IMPLEMENTATION-TRACKER.md` for the active phase and prerequisites.
2. Verify Phase 0 POC gates are resolved before building dependent modules.
3. Implement backend schema/migrations -> service/tool -> API/WS endpoint -> frontend UI -> tests.
4. Update `docs/14-roadmap/IMPLEMENTATION-TRACKER.md` and `docs/16-validation/REQUIREMENTS-TRACEABILITY.md` accurately.

## 6. Performance & Testing Requirements

- Targets (to be benchmarked on target laptop): Cold start `< 3s`, idle RAM `< 300 MB` (excl. AI models), idle CPU `< 2%`, UI interaction `< 100ms`, wake-word latency `< 500ms`.
- All new modules require unit tests (`pytest` / `vitest` / `cargo test`), API contract tests (`httpx`), and security boundary tests where tools or paths are handled.

## 7. Mandatory Validation Commands

Run these checks before completing any implementation or documentation task:
```bash
# Documentation & cross-reference integrity
python3 scripts/validate-docs.py

# Frontend checks (once workspace packages exist)
npm run lint && npm run typecheck && npm run test

# Backend checks (once apps/backend exists)
ruff check apps/backend && ruff format --check apps/backend && pytest apps/backend/tests

# Rust / Tauri checks (once apps/desktop/src-tauri exists)
cargo test --manifest-path apps/desktop/src-tauri/Cargo.toml
```

## 8. Definition of Done

A task is `VERIFIED` only when:
- Code satisfies all linked Requirement IDs and Acceptance Criteria.
- Security policies (`PERMISSION-MATRIX.md`) and error handling are enforced.
- Automated tests pass with no skipped assertions.
- `IMPLEMENTATION-TRACKER.md` is updated with accurate status (`IMPLEMENTED` -> `TESTED` -> `VERIFIED`).
