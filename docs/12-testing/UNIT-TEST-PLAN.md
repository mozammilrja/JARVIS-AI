# Unit Test Plan — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define isolated, fast, deterministic unit test cases across Python backend services (`Pytest`), React/TypeScript frontend modules (`Vitest` + `React Testing Library`), and Tauri Rust shell primitives (`Cargo test`) to achieve `>= 80%` core code coverage (`TEST-001`).

## 2. Scope

- **In Scope:**
  - Python domain logic (`ToolRegistry`, `PathGuard`, `PolicyEngine`, `ApprovalEngine`, `SecretRedactor`, `ContextManager`, `TokenBudgetTracker`, `WorkflowDAGValidator`, `NewsDeduplicator`, `PII/Exclusion` filters).
  - TypeScript/React UI components, Zustand stores, Zod form schemas, API/WS client parsers, and Markdown safe AST rendering.
  - Rust Tauri commands, sidecar argument/token pipe serializers, tray state mappers, and capability/ACL helpers.
- **Out of Scope:**
  - Real SQLite disk migrations, live FastAPI HTTP sockets, or live Ollama/PipeWire hardware (covered by [INTEGRATION-TEST-PLAN.md](INTEGRATION-TEST-PLAN.md), [AI-EVALUATION-PLAN.md](AI-EVALUATION-PLAN.md), and [VOICE-TEST-PLAN.md](VOICE-TEST-PLAN.md)).

## 3. Dependencies

- [TESTING-STRATEGY.md](TESTING-STRATEGY.md) (`TEST-001`, `TEST-008`)
- [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) (`SEC-002`–`SEC-006`, `PERF-009`, `UI-008`)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) (`AI-008`–`AI-014`)
- [BACKEND-ARCHITECTURE.md](../02-architecture/BACKEND-ARCHITECTURE.md)
- [FRONTEND-ARCHITECTURE.md](../02-architecture/FRONTEND-ARCHITECTURE.md)
- [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md)
- [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md)

## 4. Unit Test Matrix (`TC-UNIT-01` – `TC-UNIT-18`)

| Test Case ID | Layer / Runner | Component Under Test | Verification Scenario & Assertions | Mapped IDs |
| :--- | :--- | :--- | :--- | :--- |
| `TC-UNIT-01` | Python / `Pytest` | `ToolRegistry` & Pydantic schemas | Validates strict `extra="forbid"`, regex identifier bounds, and string length limits; malformed args raise `ERR_VAL_INVALID_INPUT` without side effects. | `TEST-001`, `SEC-002`, `AI-012` |
| `TC-UNIT-02` | Python / `Pytest` | `PathGuard.resolve_and_verify` | Allows canonical paths inside approved `dev_workspaces`; rejects `..`, null bytes, `/etc`, `~/.ssh`, `~/.aws`, and symlink targets escaping root. | `TEST-001`, `SEC-004` |
| `TC-UNIT-03` | Python / `Pytest` | `PolicyEngine` & Risk Tiers | Maps `Low`/`Medium`/`High`/`Critical` tools to `Allow`, `Allow within scope`, `Require approval`, or `Deny`; blocks untrusted session auto-escalation. | `TEST-001`, `SEC-015`, `SEC-007` |
| `TC-UNIT-04` | Python / `Pytest` | `ApprovalEngine` state machine | Verifies transitions (`pending` -> `approved` / `rejected` / `expired` / `cancelled`), fail-closed TTL expiration, and rejection of `auto_approve=true` on `High`/`Critical`. | `TEST-001`, `SEC-005`, `AUTO-006` |
| `TC-UNIT-05` | Python / `Pytest` | `SecretRedactor` filter | Scrubs active keyring tokens plus `sk-*`, `AIza*`, `ghp_*`, and `Bearer *` patterns from log records, exception tracebacks, and audit JSON payloads. | `TEST-001`, `SEC-006`, `SEC-012` |
| `TC-UNIT-06` | Python / `Pytest` | `PromptInjectionIsolator` | Wraps external/MCP content in `<untrusted_context>` delimiters, strips zero-width Unicode joiners, and restricts schema exposure in untrusted mode. | `TEST-001`, `SEC-007` |
| `TC-UNIT-07` | Python / `Pytest` | `ContextManager` & `TokenBudgetTracker` | Preserves pinned system instructions during rolling compaction, triggers warning thresholds, and truncates cleanly per model budget (`ERR_AI_CONTEXT_OVERFLOW` fallback). | `TEST-001`, `AI-009`, `AI-010` |
| `TC-UNIT-08` | Python / `Pytest` | `ModelRouting` & fallback chain | Evaluates per-conversation/per-agent model selection, offline-only lock enforcement (`SEC-014`), and deterministic fallback order when primary adapter errors. | `TEST-001`, `AI-007`, `AI-008`, `AI-015` |
| `TC-UNIT-09` | Python / `Pytest` | `PersonalityPreset` & structured JSON parser | Applies tone/verbosity presets (`AI-014`) and validates structured agent JSON outputs (`AI-011`) rejecting invalid schema payloads cleanly. | `TEST-001`, `AI-011`, `AI-014` |
| `TC-UNIT-10` | Python / `Pytest` | `WorkflowDAGValidator` & `FailureRecovery` | Rejects cyclic workflow graphs, validates `ApprovalStep` nodes, enforces backoff math, and checks idempotency key deduplication. | `TEST-001`, `AUTO-002`, `AUTO-010` |
| `TC-UNIT-11` | Python / `Pytest` | `NewsDeduplicator` & `Chunker` | Deduplicates canonicalized URLs/titles (`NEWS-001`), preserves attribution metadata, and computes deterministic SHA-256 file hashes for incremental indexing. | `TEST-001`, `NEWS-001`, `PERF-010` |
| `TC-UNIT-12` | Python / `Pytest` | `JarvisError` serializer & `EventBus` queue | Converts domain exceptions to canonical `API-ERROR-CATALOG` envelopes (`API-004`) and verifies `asyncio.Queue(maxsize=256)` drops stale telemetry while keeping critical events. | `TEST-001`, `API-004`, `PERF-009` |
| `TC-UNIT-13` | TS / `Vitest` + `RTL` | `StreamingMarkdown` & XSS defense | Renders Markdown/code blocks safely via AST without executing embedded `<script>` tags or `javascript:` links from untrusted content. | `TEST-001`, `SEC-007`, `UI-001` |
| `TC-UNIT-14` | TS / `Vitest` + `RTL` | `ApprovalModal` (`SCR-090`) & `EStopHUD` | Verifies focus trap, redacted argument display, explicit non-default destructive confirmation, and non-dismissible Emergency Stop HUD rendering. | `TEST-001`, `UI-009`, `UI-011`, `SEC-005` |
| `TC-UNIT-15` | TS / `Vitest` + `RTL` | `CommandPalette` (`SCR-088`) & state states | Tests fuzzy command filtering (`< 100 ms` target logic), keyboard arrow/`Esc`/`Enter` navigation, and Loading/Empty/Error/Permission-Denied state rendering. | `TEST-001`, `UI-004`, `UI-008`, `PERF-004` |
| `TC-UNIT-16` | TS / `Vitest` + `RTL` | Zustand stores, `ws-client`, & Zod schemas | Validates WS reconnect exponential backoff (`250ms`–`5s`), stream token buffer patching, theme toggle persistence, and form Zod validation. | `TEST-001`, `API-002`, `UI-010` |
| `TC-UNIT-17` | Rust / `Cargo test` | Sidecar bootstrapper & token pipe | Verifies 256-bit ephemeral token generation, `stdin` handoff formatting (never CLI args), `get_backend_connection()` IPC struct serialization, and parent exit cleanup. | `TEST-001`, `SEC-006`, `SEC-008` |
| `TC-UNIT-18` | Rust / `Cargo test` | Tray state, shortcut parser & Wayland/X11 guard | Verifies `orb.html` vs `main` window configuration guards, hotkey binding parser, and `XDG_SESSION_TYPE` compositor detection routing. | `TEST-001`, `DESKTOP-013`, `DESKTOP-014` |

## 5. Coverage & Quality Thresholds

| Workspace | Target Line Coverage | Branch Coverage Floor | Strictness Policy |
| :--- | :---: | :---: | :--- |
| `apps/backend/src/jarvis/security/` & `tools/` | `>= 90%` | `>= 85%` | Zero untested security branches allowed |
| `apps/backend/src/jarvis/` (all core domains) | `>= 80%` | `>= 75%` | Enforced via `pytest --cov-fail-under=80` |
| `apps/desktop/src/` & `packages/ui/` | `>= 80%` | `>= 70%` | Enforced via Vitest `coverage.thresholds` |
| `apps/desktop/src-tauri/src/` | `>= 75%` | N/A | Core IPC, keyring wrapper, and sidecar logic covered |

## 6. Tooling & Execution Commands

```bash
# Run all Python unit tests (excluding integration/hardware markers)
pytest apps/backend/tests/unit --cov=jarvis --cov-fail-under=80 -v

# Run frontend Vitest + React Testing Library unit suite
npx vitest run --config apps/desktop/vitest.config.ts --coverage

# Run Rust Tauri shell unit tests
cargo test --manifest-path apps/desktop/src-tauri/Cargo.toml

# Run entire monorepo unit test stage via Turborepo
npx turbo run test:unit
```

## 7. Exit Criteria

1. `TC-UNIT-01` through `TC-UNIT-18` pass `100%` in GitHub Actions without skipped or relaxed assertions.
2. Backend core coverage meets `>= 80%` overall and `>= 90%` on `security/` and `tools/` modules (`TEST-001`).
3. Frontend coverage meets `>= 80%` with zero `tsc --noEmit` or ESLint errors (`TEST-008`).
4. `cargo test` and `cargo clippy -- -D warnings` pass cleanly on Ubuntu 24.04 runner.

## 8. Related Documents

- [TESTING-STRATEGY.md](TESTING-STRATEGY.md) | [INTEGRATION-TEST-PLAN.md](INTEGRATION-TEST-PLAN.md) | [SECURITY-TEST-PLAN.md](SECURITY-TEST-PLAN.md)
- [BACKEND-ARCHITECTURE.md](../02-architecture/BACKEND-ARCHITECTURE.md) | [FRONTEND-ARCHITECTURE.md](../02-architecture/FRONTEND-ARCHITECTURE.md) | [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md)
- [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md) | [APPROVAL-ENGINE.md](../09-security/APPROVAL-ENGINE.md)
