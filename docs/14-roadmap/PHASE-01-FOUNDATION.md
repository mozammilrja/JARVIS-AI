# Phase 1 — Foundation, Security Core & Desktop Shell — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)  
**Phase ID:** `PHASE-01` | **Nominal Duration:** 5 weeks | **Task Effort:** 53 engineer-days | **Exit Gate:** `GATE-P01`

---

## 1. Objective

Scaffold the Turborepo monorepo and deliver the security-first platform every later phase builds on: the authenticated localhost FastAPI core, Tauri 2 shell with sidecar supervision, typed `ToolRegistry`, `ApprovalEngine`, `PathGuard`, audit log, keyring bridge, Emergency Stop, the React design-system shell with onboarding, and CI quality gates.

### 1.1 Goals

1. Monorepo layout exactly as specified in [MONOREPO-ARCHITECTURE.md](../02-architecture/MONOREPO-ARCHITECTURE.md) with strict TypeScript, Ruff, Clippy.
2. All Phase 1 security NFRs enforced in code and covered by adversarial tests (`SEC-001`–`SEC-006`, `SEC-008`, `SEC-009`, `SEC-011`, `SEC-012`, `SEC-015`, `TEST-004`).
3. Versioned REST + WebSocket contract aligned with [OPENAPI.yaml](../07-api/OPENAPI.yaml) and generated TS types (`API-001`–`API-006`, `API-008`).
4. Dark-first UI shell with keyboard navigation, Command Palette, onboarding, approval overlay and E-Stop HUD (`UI-001`, `UI-004`–`UI-012`).
5. GitHub Actions CI enforcing lint, typecheck, tests, coverage and documentation validation (`TEST-001`, `TEST-002`, `TEST-008`).

## 2. Scope

### 2.1 In Scope

- `apps/desktop` (Tauri + React), `apps/backend` (FastAPI), `packages/shared-types`, `packages/ui`, `packages/config`.
- Core SQLite WAL bootstrap and migration runner with the security/settings/audit tables from [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md).
- Generic cancellation-token registry used by Emergency Stop (LLM stream cancellation wiring completes in Phase 2 with `SEC-010`).
- In-app `Ctrl+Shift+Escape` / `Ctrl+K` handling; system-wide registration is delivered with `DESKTOP-013` in Phase 4.
- Creation of `scripts/validate-docs.py` (referenced by README/CLAUDE.md but not yet present).

### 2.2 Out of Scope

- Any LLM, voice, vision, or desktop-control tools (Phases 2–6); only test/no-op tools are registered.
- Packaging, auto-update and systemd integration (Phase 10).
- Performance optimisation beyond `PERF-004`, `PERF-005`, `PERF-009` instrumentation.

## 3. Dependencies & Entry Criteria

| Dependency | Required State | Reference |
| :--- | :--- | :--- |
| **Phase 0 gate** | `POC-01`, `POC-02`, `POC-06` resolved; fallbacks chosen | [PHASE-00-POC.md](PHASE-00-POC.md) |
| **API contract** | Authoritative endpoints and WS envelopes | [OPENAPI.yaml](../07-api/OPENAPI.yaml), [WEBSOCKET-SPECIFICATION.md](../07-api/WEBSOCKET-SPECIFICATION.md) |
| **Security model** | Risk tiers and policies `POL-01`–`POL-14` | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) |

## 4. Requirements Covered

Requirements whose target phase is **Phase 1** in the requirement catalogs (35 total). Requirements from other phases touched by a task are listed in §4.2.

### 4.1 Owned Requirements

| Requirement | Description | Priority | Tasks |
| :--- | :--- | :---: | :--- |
| `SEC-001` | Never execute the Tauri desktop app or FastAPI core service as `root`. | P0 | `P01-T003` |
| `SEC-002` | Route every agent/desktop action through a typed `ToolRegistry` validating inputs against strict Pydantic/JSON schemas. | P0 | `P01-T008` |
| `SEC-003` | Enforce allowlisted executable/application registries and parameterized subprocess invocations (`shell=False`) to block command injection. | P0 | `P01-T009` |
| `SEC-004` | Enforce approved filesystem root boundaries with canonical path resolution (`realpath`) and symlink escape rejection. | P0 | `P01-T009` |
| `SEC-005` | Require explicit user approval via `ApprovalEngine` for destructive ops, privileged ops, external communications, and sending sensitive local data to cloud AI. | P0 | `P01-T010`, `P01-T019` |
| `SEC-006` | Store all API keys, OAuth tokens, and session secrets in the OS keyring (`libsecret`/`SecretStorage`) and redact secrets from all logs. | P0 | `P01-T002`, `P01-T012` |
| `SEC-008` | Bind local backend HTTP/WS services exclusively to `127.0.0.1` and require per-boot cryptographic session authentication tokens. | P0 | `P01-T003`, `P01-T014` |
| `SEC-009` | Enforce per-tool and per-workflow execution timeouts, memory/CPU guardrails, and output size bounds. | P0 | `P01-T009` |
| `SEC-011` | Provide a globally accessible Emergency Stop (`Ctrl+Shift+Escape` + persistent UI button) that halts all active agents, workflows, audio capture, and queued tools. | P0 | `P01-T013` |
| `SEC-012` | Record tamper-evident structured audit logs for all tool invocations, approval decisions, auth failures, and config changes. | P0 | `P01-T011`, `P01-T019` |
| `SEC-015` | Classify all tools into `Low`, `Medium`, `High`, or `Critical` risk tiers with default policies (`Allow`, `Allow within approved scope`, `Require approval`, `Deny`). | P0 | `P01-T008` |
| `API-001` | Expose a versioned REST API (`/api/v1/*`) documented as an authoritative OpenAPI 3.1 specification. | P0 | `P01-T005` |
| `API-002` | Validate all REST/WS payloads using Pydantic v2 schemas and generate aligned TypeScript types. | P0 | `P01-T005`, `P01-T007` |
| `API-003` | Provide authenticated WebSocket channels (`/ws/v1/events`) for chat tokens, voice states, telemetry, workflow updates, and approval prompts. | P0 | `P01-T006` |
| `API-004` | Return standardized structured error envelopes (`code`, `message`, `details`, `correlation_id`, `recoverable`) per Error Catalog. | P0 | `P01-T005` |
| `API-005` | Enforce local API rate limits and bounded WebSocket backpressure queues to protect UI responsiveness. | P1 | `P01-T006` |
| `API-006` | Provide `/api/v1/health` and `/api/v1/ready` endpoints reporting subsystem statuses (DB, Ollama, voice, portals). | P0 | `P01-T005` |
| `API-008` | Enforce strict local CORS policy allowing only the Tauri desktop origin (`tauri://localhost` / `http://localhost:*` in dev). | P0 | `P01-T003` |
| `UI-001` | Implement a dark-first futuristic design system with cyan/blue accents, optional light theme, Tailwind CSS, shadcn/ui, and ReUI. | P0 | `P01-T015` |
| `UI-004` | Provide a global keyboard-first Command Palette (`Ctrl+K` / `Ctrl+Space`) for navigation, commands, and quick queries (`SCR-088`). | P0 | `P01-T016` |
| `UI-005` | Support keyboard-first navigation across all primary screens with visible focus rings and documented shortcuts. | P0 | `P01-T016` |
| `UI-006` | Use resizable split panels and responsive desktop layouts (`1024x700` minimum up to 4K multi-monitor). | P1 | `P01-T016` |
| `UI-007` | Guide first-time users through an Onboarding Wizard (`SCR-001`–`SCR-006`) verifying hardware, portals, AI models, and mic setup. | P0 | `P01-T018` |
| `UI-008` | Implement explicit Loading, Empty, Error, and Permission-Denied UI states on every screen in the 90-screen inventory. | P0 | `P01-T017` |
| `UI-009` | Meet WCAG 2.1 Level AA contrast (`>= 4.5:1` body text), ARIA labeling, and `prefers-reduced-motion` support. | P0 | `P01-T017` |
| `UI-010` | Support instant switching between Dark and Light themes without flicker and persist preference locally. | P1 | `P01-T015` |
| `UI-011` | Display a non-dismissible Emergency Stop HUD control and pending-approval badge across all primary views. | P0 | `P01-T013`, `P01-T019` |
| `UI-012` | Keep animation budget lightweight using `Motion` with GPU-composited transforms and no heavy CSS blur/particle overhead. | P1 | `P01-T015` |
| `PERF-004` | Target UI interaction latency under `100 ms` (input feedback, route switches, palette filtering). | P0 | `P01-T016` |
| `PERF-005` | Target simple local REST API round-trip latency under `100 ms` (p95, excluding LLM inference). | P0 | `P01-T022` |
| `PERF-009` | Bound all AsyncIO worker queues, background thread pools, and concurrent workflow/indexing limits. | P0 | `P01-T006` |
| `TEST-001` | Maintain automated unit test suites (`Pytest`, `Vitest`, `Cargo test`) covering core services, tools, and UI logic (`>= 80%` core coverage target). | P0 | `P01-T002`, `P01-T022` |
| `TEST-002` | Maintain integration tests (`HTTPX`, temporary SQLite DBs) verifying REST, WebSocket, migrations, and provider adapters. | P0 | `P01-T004`, `P01-T022` |
| `TEST-004` | Maintain adversarial security tests covering command injection, path traversal, symlink escape, prompt injection, and approval bypass. | P0 | `P01-T021` |
| `TEST-008` | Enforce lint (`Ruff`, `ESLint`), format (`Prettier`), strict `tsc`, `validate-docs.py`, and test suites in GitHub Actions CI. | P0 | `P01-T001`, `P01-T020` |

### 4.2 Cross-Phase Requirements Touched

None.

## 5. Task Breakdown

Estimates are ideal engineer-days (`d`) for one engineer and exclude review latency. All statuses start at `NOT_STARTED`; live status is maintained only in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md).

| Task ID | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `P01-T001` | Scaffold Turborepo + npm workspaces (`apps/desktop`, `apps/backend`, `packages/shared-types`, `packages/ui`, `packages/config`) with strict `tsconfig.base.json` | `infra` | `TEST-008` | P0 | 2 d |
| `P01-T002` | Backend skeleton: FastAPI app factory, `ServiceContainer`, internal `EventBus`, structured JSON logging with secret redaction, Ruff/Pytest config | `backend-core` | `SEC-006`, `TEST-001` | P0 | 2 d |
| `P01-T003` | Startup security guard: refuse `root`, bind `127.0.0.1` only, per-boot 256-bit session token, bearer auth on REST/WS, strict CORS | `security` | `SEC-001`, `SEC-008`, `API-008` | P0 | 2 d |
| `P01-T004` | SQLite WAL bootstrap, migration runner with pre-migration snapshot, core settings/security tables | `database` | `TEST-002` | P0 | 2 d |
| `P01-T005` | REST `/api/v1/*` skeleton from `OPENAPI.yaml` with Pydantic v2 models and standard error envelope; `/health` and `/ready` subsystem probes | `api` | `API-001`, `API-002`, `API-004`, `API-006` | P0 | 3 d |
| `P01-T006` | Authenticated WebSocket `/ws/v1/events` with bounded backpressure queues and local rate limiting | `api` | `API-003`, `API-005`, `PERF-009` | P0 | 2 d |
| `P01-T007` | Codegen pipeline: OpenAPI + WS schemas → `packages/shared-types` (Turborepo `codegen` task) | `api` | `API-002` | P0 | 1 d |
| `P01-T008` | `ToolRegistry` with JSON-schema/Pydantic validation, `Low`/`Medium`/`High`/`Critical` risk tiers and default policies | `security` | `SEC-002`, `SEC-015` | P0 | 3 d |
| `P01-T009` | `SafeExecutor` (`shell=False`, executable allowlist) and `PathGuard` (`realpath`, traversal and symlink-escape rejection), per-tool timeouts/output bounds | `security` | `SEC-003`, `SEC-004`, `SEC-009` | P0 | 3 d |
| `P01-T010` | `ApprovalEngine`: request lifecycle, WS approval prompts, timeout/deny defaults, decision persistence | `security` | `SEC-005` | P0 | 3 d |
| `P01-T011` | Tamper-evident (hash-chained) audit log for tool calls, approvals, auth failures, config changes | `security` | `SEC-012` | P0 | 2 d |
| `P01-T012` | Keyring bridge: Tauri `#[tauri::command]` + backend access path; no secrets in SQLite/logs | `tauri` | `SEC-006` | P0 | 2 d |
| `P01-T013` | Emergency Stop core: cancellation-token registry, `/api/v1/emergency-stop`, in-app `Ctrl+Shift+Escape`, Lockdown screen `SCR-081` | `security` | `SEC-011`, `UI-011` | P0 | 3 d |
| `P01-T014` | Tauri shell: sidecar spawn/supervision, parent-PID heartbeat, `/ready` wait, main window, typed Rust error enums | `tauri` | `SEC-008` | P0 | 3 d |
| `P01-T015` | Design system: Tailwind + shadcn/ui + ReUI tokens (verify Tailwind version), dark-first with light theme switch, Motion animation budget | `frontend` | `UI-001`, `UI-010`, `UI-012` | P0 | 3 d |
| `P01-T016` | App shell: lazy routes, resizable split panels, keyboard-first navigation, in-app Command Palette `SCR-088` | `frontend` | `UI-004`, `UI-005`, `UI-006`, `PERF-004` | P0 | 3 d |
| `P01-T017` | Shared Loading/Empty/Error/Permission-Denied state components and WCAG 2.1 AA baseline (axe checks) | `frontend` | `UI-008`, `UI-009` | P0 | 2 d |
| `P01-T018` | Onboarding Wizard `SCR-001`–`SCR-006` (hardware, portal, model, mic, workspace-root steps with probes stubbed for later phases) | `frontend` | `UI-007` | P0 | 3 d |
| `P01-T019` | Security UI: Pending Approvals `SCR-078`, Approval Overlay `SCR-090`, Audit Log `SCR-079`, E-Stop HUD + approval badge on all primary views | `frontend` | `UI-011`, `SEC-005`, `SEC-012` | P0 | 3 d |
| `P01-T020` | GitHub Actions (`ubuntu-24.04`): ESLint, Prettier, `tsc --noEmit`, Ruff, Clippy, Pytest, Vitest, `cargo test`; create `scripts/validate-docs.py` | `infra` | `TEST-008` | P0 | 2 d |
| `P01-T021` | Adversarial security suite baseline: command injection, path traversal, symlink escape, approval bypass, root refusal, unauthenticated `401` | `testing` | `TEST-004` | P0 | 2 d |
| `P01-T022` | Unit/integration harness with temp SQLite + HTTPX, `>= 80%` core coverage gate, API p95 latency micro-benchmark | `testing` | `TEST-001`, `TEST-002`, `PERF-005` | P0 | 2 d |

## 6. Deliverables

1. Buildable monorepo: `npm run lint && npm run typecheck && npm run test`, Ruff, Pytest and `cargo test` green in CI.
2. Desktop app that boots the backend sidecar, completes onboarding skeleton, and shows Command Center shell with E-Stop HUD.
3. Security core (`ToolRegistry`, `SafeExecutor`, `PathGuard`, `ApprovalEngine`, audit log, keyring bridge) with adversarial tests.
4. `scripts/validate-docs.py` implemented and wired into CI.

## 7. Acceptance & Exit Gate (`GATE-P01`)

The phase exits only when **every** check below is satisfied and evidenced (CI run link, benchmark log, or signed checklist). Statuses follow the Definition of Done in [CLAUDE.md](../../CLAUDE.md) §8.

| Check | Criterion |
| :--- | :--- |
| `G01-01` | `AC-SEC-01` and `AC-SEC-02` pass in CI ([ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md)). |
| `G01-02` | Testing Strategy Phase 1 Gate met: `TEST-001`, `TEST-002`, `TEST-004`, `TEST-008` passing with `>= 80%` core coverage ([TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md)). |
| `G01-03` | Every REST/WS route in scope validates against `OPENAPI.yaml`; error envelopes match [API-ERROR-CATALOG.md](../07-api/API-ERROR-CATALOG.md). |
| `G01-04` | Emergency Stop cancels a long-running dummy tool and a dummy workflow within one event-loop tick (measured in test). |
| `G01-05` | All Phase 1 tasks `VERIFIED` in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md). |

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| ReUI incompatible with chosen Tailwind major version | Design-system rework | Pin versions in Phase 1 spike; wrap ReUI behind `packages/ui` primitives |
| Sidecar orphaning or port race on startup | Zombie backends, auth failures | Parent-PID heartbeat + random-port handshake ([SYSTEM-ARCHITECTURE.md](../02-architecture/SYSTEM-ARCHITECTURE.md)) |
| Security core scope creep delays phase | Downstream phases blocked | Strict scope: only no-op/test tools registered in Phase 1 |
| UI-004/UI-011 depend on Phase 4 global shortcuts | Requirement cannot be fully verified in Phase 1 | Verify in-app behaviour in Phase 1; re-verify system-wide hotkeys at Phase 4 gate |

## 9. Related Documents

- [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) | [TASK-BACKLOG.md](TASK-BACKLOG.md) | [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) | Previous: [PHASE-00-POC.md](PHASE-00-POC.md) | Next: [PHASE-02-AI-CORE.md](PHASE-02-AI-CORE.md)
- [BACKEND-ARCHITECTURE.md](../02-architecture/BACKEND-ARCHITECTURE.md) | [FRONTEND-ARCHITECTURE.md](../02-architecture/FRONTEND-ARCHITECTURE.md) | [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) | [SECURITY-ARCHITECTURE.md](../09-security/SECURITY-ARCHITECTURE.md) | [APPROVAL-ENGINE.md](../09-security/APPROVAL-ENGINE.md) | [EMERGENCY-STOP.md](../09-security/EMERGENCY-STOP.md) | [CI-CD.md](../13-deployment/CI-CD.md) | [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
