# Developer Agent & Tool Adapter Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify the architecture of JARVIS AI's `DeveloperAgent`, workspace security model, and **provider-independent `DevToolAdapter` framework** (`DEV-001`–`DEV-014`). This specification establishes honest runtime capability detection, strict workspace boundaries, explicit distinction between verified protocols and unverified proprietary internals, and safe fallbacks whenever a developer tool lacks an official automation API.

## 2. Scope

- **In Scope:**
  - `DeveloperAgent` orchestration, tool-calling boundaries, and context assembly inside approved `dev_workspaces`.
  - Provider-independent `DevToolAdapter` interface (`DEV-012`) and `AdapterRegistry` covering all 10 baseline developer tools (`DEV-013`, `DEV-014`): `claude_code`, `cursor`, `codex_cli`, `antigravity`, `vscode`, `git`, `github`, `docker`, `postman`, and `terminal`.
  - Test runner (`DEV-005`), local build monitor (`DEV-006`), local HTTP/Postman/Newman API tester (`DEV-008`, `DEV-014`), read-only workspace SQLite inspector (`DEV-008`), and allowlisted Terminal session adapter (`DEV-014`).
  - Persistence schemas (`dev_workspaces`, `dev_tool_adapters`), REST endpoints (`/api/v1/developer/*`), WebSocket events, and UI integration (`SCR-044`–`SCR-052`).
- **Out of Scope:**
  - Detailed per-tool adapter specs (covered in sibling docs `CLAUDE-CODE-INTEGRATION.md` through `PROJECT-INTELLIGENCE.md`).
  - Unrestricted arbitrary shell execution (`bash -c`, permanently `Deny` under `POL-04`, `SEC-003`).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| Functional Requirements | [`FUNCTIONAL-REQUIREMENTS.md`](../01-product/FUNCTIONAL-REQUIREMENTS.md) | Authoritative `DEV-001`–`DEV-014` definitions |
| Database Schema | [`DATABASE-SCHEMA.md`](../06-database/DATABASE-SCHEMA.md) | `dev_workspaces`, `dev_tool_adapters`, `approval_requests`, `audit_logs` |
| Security & Permissions | [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | `POL-02`–`POL-07`, `POL-11`, `POL-13` risk & approval rules |
| Tool Sandboxing | [`TOOL-SANDBOXING.md`](../09-security/TOOL-SANDBOXING.md) | `PathGuard`, Pydantic schemas, `shell=False`, timeouts (`SEC-002`–`SEC-004`, `SEC-009`) |
| Approval Engine | [`APPROVAL-ENGINE.md`](../09-security/APPROVAL-ENGINE.md) | Human-in-the-loop gate for `High`/`Critical` dev actions (`SEC-005`) |
| REST & Event Specs | [`REST-API-SPECIFICATION.md`](../07-api/REST-API-SPECIFICATION.md) | `/api/v1/developer/*` endpoints & `EVENT-CATALOG.md` |
| UI Screen Inventory | [`SCREEN-INVENTORY.md`](../08-ui-ux/SCREEN-INVENTORY.md) | `SCR-044`–`SCR-052`, `SCR-006`, `SCR-078`, `SCR-080`, `SCR-090` |

## 4. Component Responsibilities

### 4.1 `DeveloperAgent` (`apps/backend/src/jarvis/developer/`)
- Receives coding, debugging, review, test, build, Git, Docker, and API inspection tasks routed by the shared `AgentOrchestrator`.
- Scopes all file reads, diffs, and process working directories (`cwd`) to an explicit `workspace_id` registered in `dev_workspaces` (`is_approved = 1`).
- Enforces **diff-first code generation** (`DEV-002`, `POL-06`): every file modification generates a structured unified diff preview for `SCR-045` / chat tool cards before writing.
- Correlates stack traces, test failures, build stderr, and recent `git log` commits for root-cause debugging (`DEV-003`).

### 4.2 Provider-Independent `DevToolAdapter` Interface (`DEV-012`)
Every external developer tool integrates through a uniform Python abstract contract so the `DeveloperAgent` and UI never hardcode provider assumptions:

| Contract Member | Type / Signature | Responsibility |
| :--- | :--- | :--- |
| `adapter_key` | `str` | Canonical unique key (`claude_code`, `cursor`, `codex_cli`, `antigravity`, `vscode`, `git`, `github`, `docker`, `postman`, `terminal`) |
| `display_name` | `str` | Human-readable label shown in `SCR-052` |
| `detect_capabilities()` | `async () -> AdapterCapabilityReport` | Probes binary path, version, auth status, verified protocols, and integration mode without executing untrusted code |
| `execute_action(action, ctx)` | `async (DevAction, ToolExecutionContext) -> DevActionResult` | Executes a typed, schema-validated action via the highest-trust supported mode |
| `fallback_strategy(action)` | `(DevAction) -> FallbackPlan` | Returns a deterministic, safe fallback when an official automation API is unavailable or unverified |

### 4.3 Canonical 10-Adapter Capability & Honesty Matrix (`DEV-013`, `DEV-014`)
JARVIS never assumes a tool offers an official programmatic automation API. Each adapter reports one of the canonical `dev_tool_adapters.integration_mode` values (`cli`, `api`, `mcp`, `extension`, `fallback_only`):

| `adapter_key` | Verified Integration Surfaces | Unverified / Absent Surfaces (Honesty Rule) | Default Mode & Safe Fallback |
| :--- | :--- | :--- | :--- |
| `claude_code` | `claude` CLI binary probe, MCP (`stdio`) config, workspace diff watch | Proprietary interactive TUI IPC internals (requires Phase 0/7 CLI flag check) | `cli` / `mcp` → fallback to `fallback_only` (clipboard brief + workspace diff) |
| `cursor` | `cursor` CLI launcher (`--diff`, open folder), `.cursor/rules` & `.cursor/mcp.json` | No official external Composer/Agent automation API | `fallback_only` → open file/`--diff`, handoff prompt, `git diff` watch |
| `codex_cli` | `codex` CLI binary probe, scoped `shell=False` invocation | Version-specific JSON/sandbox CLI flags verified in Phase 0/7 probe | `cli` → fallback to `fallback_only` (brief export or local `DeveloperAgent`) |
| `antigravity` | Binary/`.desktop` launch (`agy`/`antigravity`), MCP (`stdio`) bridge, workspace watch | Proprietary IDE internal agent/transcript APIs (do not assume) | `cli` / `mcp` / `fallback_only` → open workspace + MCP/clipboard + diff review |
| `vscode` | `code` CLI (`--goto`, `--diff`, `--list-extensions`), `.vscode/` files | Closed 3rd-party extension internals (e.g., Copilot private APIs) | `cli` (optional `extension` bridge) → `code` CLI + file watcher |
| `git` | Official `/usr/bin/git` CLI (`shell=False`) | None (mature CLI contract) | `cli` → read-only GitPython/file inspection if binary absent |
| `github` | Official `gh` CLI + GitHub REST API (`api.github.com`) | None for public APIs; requires user auth/PAT | `cli` / `api` → local PR/issue Markdown draft if offline or unauthenticated |
| `docker` | Official `docker` CLI + Engine UNIX socket | Rootless vs. rootful socket permissions vary by host | `cli` / `api` → permission guide (`SCR-049`) if socket inaccessible |
| `postman` | Postman Collection JSON v2.1 parser + `newman` CLI (`shell=False`) | Proprietary Postman Desktop GUI IPC (no assumption of local GUI control) | `cli` (`newman`) / local `httpx` runner → built-in `SCR-050` local HTTP tester |
| `terminal` | Allowlisted process runner (`pytest`, `vitest`, `cargo`, `ruff`, `eslint`, `npm`) + PTY capture in approved `cwd` | Unrestricted `bash -c` permanently forbidden (`POL-04`, `SEC-003`) | `cli` → structured log tail & exit-code capture |

### 4.4 Built-In Execution, API Testing & DB Inspection Services (`DEV-005`, `DEV-006`, `DEV-008`, `DEV-014`)
- **Test & Build Runners (`DEV-005`, `DEV-006`):** Invokes strictly allowlisted binaries (`pytest`, `vitest`, `jest`, `cargo`, `npm`, `pnpm`, `ruff`, `eslint`, `tsc`) with `shell=False`, workspace `cwd`, `300s` default timeout (`SEC-009`), streaming output over WebSocket (`SCR-046`, `SCR-047`), and structured failure parsers.
- **Postman / Newman & Local HTTP API Tester (`DEV-008`, `DEV-014`):**
  - Parses exported Postman Collection v2.1 JSON files inside `dev_workspaces`.
  - Executes collections via `newman run <collection.json>` (if `newman` binary is detected) or JARVIS's built-in `httpx` runner (`SCR-050`).
  - Loopback requests (`127.0.0.1`, `localhost`) are `Low`/`Medium` depending on HTTP method; outbound non-localhost mutating requests (`POST`/`PUT`/`DELETE`) require explicit approval (`SEC-005`).
- **Read-Only SQLite Schema Inspector (`DEV-008`, `SCR-051`):**
  - Opens `.db`/`.sqlite`/`.sqlite3` files strictly inside `dev_workspaces` using SQLite URI mode `?mode=ro` and immediately executes `PRAGMA query_only = ON;`.
  - Only single-statement `SELECT`, `EXPLAIN`, and `PRAGMA table_info`/`index_list` queries are permitted; row counts are capped (default `500` rows) and timeouts enforced (`5s`).
- **Allowlisted Terminal Session Adapter (`terminal`, `DEV-014`):**
  - Wraps interactive or non-interactive command execution strictly via `approved_executables` + `PathGuard` (`SEC-003`, `SEC-004`).
  - Captures bounded stdout/stderr (max `64 KB` forwarded to LLM context, full log buffered in memory/temp file for `SCR-046`/`SCR-047`), scrubs secrets via `SecretRedactor`, and supports immediate cancellation via `CancellationToken` / Emergency Stop (`SEC-010`, `SEC-011`).

## 5. Data Models & Persistence (`dev_workspaces`, `dev_tool_adapters`)

Canonical definitions match [`DATABASE-SCHEMA.md`](../06-database/DATABASE-SCHEMA.md):
- **`dev_workspaces`:** `id` (UUIDv7 PK), `name`, `root_path` (UNIQUE canonical path), `primary_language`, `git_remote_url`, `is_approved` (`1` active / `0` revoked), `last_scanned_at`, `created_at`.
- **`dev_tool_adapters`:** `id` (UUIDv7 PK), `adapter_key` (UNIQUE), `display_name`, `integration_mode` (`'cli'|'api'|'mcp'|'extension'|'fallback_only'`), `is_detected` (`0|1`), `executable_path`, `capabilities_json` (validated JSON storing `version`, `verified_features`, `unverified_hooks`, `auth_status`, `fallback_mode`), `last_probed_at`.

## 6. Data Flow & Architecture Diagram

```mermaid
flowchart TB
    UI["Developer Hub UI (SCR-044..SCR-052)"] --> API["FastAPI /api/v1/developer/*"]
    Chat["AI Chat / DeveloperAgent"] --> Reg["ToolRegistry + PathGuard (SEC-002..004)"]
    API --> WSM["WorkspaceManager (dev_workspaces)"]
    API --> Probe["AdapterProbeService (dev_tool_adapters)"]
    Reg --> Pol["PolicyEngine & ApprovalEngine (SEC-005)"]
    Pol --> Router["DevToolAdapter Router"]

    Router --> IDE["IDE / Coding CLI Adapters\n(claude_code, cursor, codex_cli, antigravity, vscode)"]
    Router --> CoreTools["Core Dev Adapters\n(git, github, docker, postman, terminal)"]

    IDE -->|API/CLI/MCP unavailable| Fallback["Safe Fallback Engine\n(Launch / Diff / Clipboard / Git Watch)"]
    CoreTools --> Audit["AuditLogger (audit_logs)"]
    Fallback --> Audit
```

## 7. Error Handling

All failures map to canonical envelopes in [`API-ERROR-CATALOG.md`](../07-api/API-ERROR-CATALOG.md):
- Unapproved or symlink-escaping workspace path → `ERR_SEC_PATH_OUTSIDE_ROOT` (`403`).
- Disallowed binary or raw shell attempt → `ERR_SEC_POLICY_DENIED` (`403`, logged to `audit_logs`).
- Missing tool binary or unverified IDE hook → `ERR_OS_CAPABILITY_UNSUPPORTED` (`501`) with `fallback_plan` details returned gracefully rather than crashing.
- Test/build/Newman execution timeout → `ERR_RES_TIMEOUT` (`408`) after `SIGTERM` → `SIGKILL` process group cleanup.
- Active Emergency Stop → `ERR_SEC_EMERGENCY_STOP_ACTIVE` (`409`).

## 8. Security & Performance Considerations

- **Security:**
  - `PathGuard` resolves `os.path.realpath()` and rejects paths outside `dev_workspaces` or inside `~/.ssh`, `~/.gnupg`, `~/.aws`, `/etc`, `/root`, and `/boot` (`POL-03`, `SEC-004`).
  - `shell=False` always (`SEC-003`); environment scrubbed to minimal allowlist (`PATH`, `HOME`, `LANG`, `XDG_RUNTIME_DIR`).
  - Sending code snippets or diffs to cloud AI coding tools (`claude_code`, `codex_cli`, or cloud LLM providers) enforces `POL-11` (`High` approval + secret redaction preview).
  - External outputs from `gh` issues/PRs, `newman` HTTP responses, or repo files are isolated as untrusted data (`SEC-007`).
- **Performance:**
  - Capability probing (`GET /api/v1/developer/adapters`) runs probes concurrently with `asyncio.gather` and a `2.0s` per-adapter probe timeout (`PERF-005` / `PERF-009`), caching results in `dev_tool_adapters`.
  - Test/build log streams batch WebSocket chunks (`50–100 ms` debounce) and enforce bounded ring buffers so large compiler logs cannot exhaust RAM (`PERF-002`, `PERF-009`).

## 9. Edge Cases

1. **Tool Installed via Snap/Flatpak/NVM/Cargo:** `AdapterProbeService` resolves user-local bin dirs (`~/.local/bin`, `~/.cargo/bin`, `~/.nvm/...`) in addition to `/usr/bin` while verifying binary ownership and canonical `realpath`.
2. **Tool Version Changes Between Boots:** `last_probed_at` refreshes on startup or user click in `SCR-052`; if a CLI flag changes or auth expires, the adapter downgrades cleanly to `fallback_only` and notifies the UI.
3. **Emergency Stop During Test/Build/CLI Run:** `CancellationToken` immediately terminates the child process group (`os.killpg`) and marks any pending `approval_requests` as `cancelled` (`SEC-011`).
4. **Symlink Inside Approved Repo Pointing to `~/.ssh`:** `PathGuard` `lstat` + `realpath` check blocks read/write/diff access before invoking any adapter (`POL-03`).

## 10. Acceptance & Testing References

- **Requirements Covered:** `DEV-001`–`DEV-014`, `SEC-002`–`SEC-005`, `SEC-007`, `SEC-009`, `SEC-011`, `SEC-012`.
- **Verification Strategy:**
  - Unit tests (`TEST-001`): Mocked `asyncio.create_subprocess_exec` verifying `detect_capabilities()`, `fallback_strategy()`, `PathGuard` rejections, and SQLite read-only enforcement.
  - Security tests (`TEST-004`): Adversarial path traversal, symlink escape, `shell=False` command-injection attempts (`; rm -rf`), and `PRAGMA query_only` bypass attempts (`INSERT`/`ATTACH`).
  - Integration tests (`TEST-002`): `GET/POST /api/v1/developer/workspaces` and `GET /api/v1/developer/adapters` against temporary SQLite DBs.

## 11. Related Documents

- [`CLAUDE-CODE-INTEGRATION.md`](CLAUDE-CODE-INTEGRATION.md) | [`CURSOR-INTEGRATION.md`](CURSOR-INTEGRATION.md) | [`CODEX-INTEGRATION.md`](CODEX-INTEGRATION.md) | [`ANTIGRAVITY-INTEGRATION.md`](ANTIGRAVITY-INTEGRATION.md) | [`VSCODE-INTEGRATION.md`](VSCODE-INTEGRATION.md)
- [`GIT-INTEGRATION.md`](GIT-INTEGRATION.md) | [`DOCKER-INTEGRATION.md`](DOCKER-INTEGRATION.md) | [`PROJECT-INTELLIGENCE.md`](PROJECT-INTELLIGENCE.md)
- [`FUNCTIONAL-REQUIREMENTS.md`](../01-product/FUNCTIONAL-REQUIREMENTS.md) | [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | [`TOOL-SANDBOXING.md`](../09-security/TOOL-SANDBOXING.md)
