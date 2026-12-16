# Codex CLI Integration — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the `codex_cli` `DevToolAdapter` (`DEV-012`, `DEV-013`) integrating JARVIS AI with **OpenAI Codex CLI** (`codex`), emphasizing strict CLI capability verification, double-sandboxed execution, OS keyring authentication, cloud-egress approval (`POL-11`), and explicit fallbacks.

## 2. Scope

- **In Scope:**
  - Detection and version/flag probing of the `codex` CLI binary (`dev_tool_adapters` key: `codex_cli`).
  - Approval-gated, `shell=False` non-interactive invocation inside approved `dev_workspaces` when supported by the probed CLI version.
  - Authentication via OS keyring (`OPENAI_API_KEY`) or Codex CLI login state, plus safe fallbacks (`fallback_only`).
- **Out of Scope:**
  - Assuming a persistent local Codex HTTP daemon API (none is assumed unless verified in Phase 0/7).
  - Permitting Codex CLI to run unrestricted shell commands outside `dev_workspaces` or bypass JARVIS's `PathGuard`.

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| Developer Agent Spec | [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | `DevToolAdapter` interface & double-sandbox model |
| Functional Requirements | [`FUNCTIONAL-REQUIREMENTS.md`](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `DEV-012`, `DEV-013`, `SEC-003`–`SEC-006` |
| Permission Matrix | [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | `POL-02`, `POL-05`, `POL-06`, `POL-11` |
| Tool Sandboxing | [`TOOL-SANDBOXING.md`](../09-security/TOOL-SANDBOXING.md) | `PathGuard`, `shell=False`, scrubbed env, `SEC-009` timeouts |
| Database Schema | [`DATABASE-SCHEMA.md`](../06-database/DATABASE-SCHEMA.md) | `dev_tool_adapters`, `approval_requests`, `audit_logs` |

## 4. Component Responsibilities

### 4.1 Honesty & Protocol Support Matrix

| Surface / Protocol | Classification | Details & Verification Rule |
| :--- | :--- | :--- |
| **`codex` binary presence & version** (`which codex`, `codex --version`) | **Verified (Standard CLI)** | Located on scrubbed `PATH` / user npm/pipx/cargo bin dirs. |
| **Non-interactive execution / JSON event flags** (e.g., `codex exec`, `--json`, `--sandbox` / approval flags) | **CLI-Version-Dependent (Verify in Phase 0/7)** | Codex CLI flags evolve rapidly across releases; `detect_capabilities()` inspects `codex --help` and `codex exec --help` before enabling headless dispatch. Unrecognized flag layouts downgrade to `fallback_only`. |
| **Workspace `AGENTS.md` context file** | **Verified (Plain Workspace File)** | JARVIS reads `AGENTS.md` inside `dev_workspaces` as untrusted repo context (`SEC-007`) and can draft updates via diff preview (`POL-06`). |
| **Persistent Daemon IPC / Private TUI Protocol** | **Unverified / Do Not Assume** | No background RPC socket or interactive TUI attachment API is assumed. |

### 4.2 Capability Detection (`detect_capabilities`)
1. Probe `codex` executable path (`realpath` checked against non-world-writable permissions).
2. Run `codex --version` and `codex --help` (`shell=False`, `2.0s` timeout, `stdin=DEVNULL`).
3. Verify presence of non-interactive subcommands/flags (such as `exec` or equivalent headless mode and read-only sandbox flags) in `capabilities_json`.
4. Check non-secret auth readiness (whether `OPENAI_API_KEY` exists in JARVIS OS Keyring or Codex CLI reports active login without reading raw token files).
5. Persist `integration_mode = 'cli'` when headless flags + auth are verified, or `'fallback_only'` otherwise.

### 4.3 Authentication Requirements
- **OS Keyring (`SEC-006`):** When JARVIS manages the OpenAI credential (`SCR-085`), `OPENAI_API_KEY` is fetched from `libsecret` in memory only after `ApprovalEngine` grants execution, passed strictly in the child process `env` dictionary (never CLI args), and never logged.
- **User CLI Login:** If the user authenticated `codex` natively, JARVIS runs without touching Codex's internal auth files; Offline Lock (`SCR-082`) blocks all Codex cloud invocations regardless of auth mode.

### 4.4 Limitations & Safe Fallbacks
- **Limitations:**
  - Headless Codex runs consume OpenAI API quota/tokens and transmit local repository context off-device (`POL-11`).
  - Interactive approval TUI sessions cannot be driven deterministically by JARVIS.
- **Safe Fallbacks:**
  1. **Local / Configured `DeveloperAgent` Execution:** Fall back to JARVIS's built-in `DeveloperAgent` (using local Ollama or user's selected provider) with `SCR-045` diff preview.
  2. **Brief + Terminal Handoff:** Copy a secret-scrubbed prompt + file list to clipboard (`DESKTOP-005`) or open an allowlisted terminal in `workspace.root_path` (`POL-05`) for manual `codex` execution, followed by `git diff` review.

## 5. Data Flow

```mermaid
sequenceDiagram
    participant User
    participant Agent as DeveloperAgent
    participant Codex as CodexCliAdapter
    participant App as ApprovalEngine
    participant Sub as codex Subprocess (shell=False)

    User->>Agent: "Run Codex CLI task in repo"
    Agent->>Codex: detect_capabilities()
    alt Headless Flags Verified & Online
        Codex->>App: Request POL-11 Cloud Egress Approval (SCR-090)
        App-->>Codex: Approved
        Codex->>Sub: spawn(codex, verified_readonly_or_scoped_flags, cwd=workspace_root, env=keyring_key)
        Sub-->>Codex: Stream bounded stdout/stderr
        Codex->>Agent: Report changes via git diff -> SCR-045
    else Unverified Flags / Offline Lock / Denied
        Codex-->>Agent: FallbackPlan (Local DeveloperAgent or Terminal/Clipboard Handoff)
    end
```

## 6. Error Handling

- **CLI Flag Mismatch After Upgrade:** `detect_capabilities()` detects missing expected flags, records `"unverified_flags": true`, downgrades to `fallback_only`, and surfaces `ERR_OS_CAPABILITY_UNSUPPORTED` with fallback options.
- **Missing API Key / Expired Auth:** Surfaces actionable error pointing to `SCR-085` (OS Keyring) or native `codex login`.
- **Rate Limit / Network Failure:** Maps cleanly to recoverable error with suggestion to retry or switch to local Ollama `DeveloperAgent`.
- **Timeout / Emergency Stop:** `SEC-009` timeout (`300s` max default) or `Ctrl+Shift+Escape` (`SEC-011`) sends `SIGTERM` → `SIGKILL` to the `codex` process group.

## 7. Security & Performance Considerations

- **Double-Sandbox Guarantee:** JARVIS never relies solely on Codex CLI's internal sandbox flags. JARVIS enforces `PathGuard` (`SEC-004`), `Offline Lock` checks, `POL-11` (`High` cloud egress approval), `SecretRedactor` pre-scan on referenced files, and minimal scrubbed environment variables (`SEC-003`).
- **Read-Only Preference:** By default, JARVIS prefers read-only/plan flags (if supported by the verified Codex version) so proposed changes return as diffs for `SCR-045` rather than silent disk mutations.
- **Performance:** Probe results are cached in `dev_tool_adapters`; output streams are capped (`64 KB` LLM summary cap) to avoid memory pressure (`PERF-002`, `PERF-009`).

## 8. Edge Cases

1. **`codex` Installed via `npx` / Global `npm` Under `nvm`:** Capability probe checks active user `nvm`/Node bin directories safely without executing `npm` downloads on the fly.
2. **Large Monorepo Context Overflow:** `CodexCliAdapter` passes explicit scoped relative file paths rather than letting an unverified prompt dump sensitive `.env` or build folders.
3. **Offline Lock Active:** Refuses outbound OpenAI API calls immediately (`ERR_SEC_POLICY_DENIED`) and triggers local Ollama fallback.

## 9. Acceptance & Testing References

- **Requirements:** `DEV-012`, `DEV-013`, `SEC-003`–`SEC-006`, `SEC-009`, `SEC-011`.
- **Tests:** Unit tests with mocked `codex --version` / `--help` fixtures across multiple version outputs, verifying flag-verification gate, secret-free logging of `OPENAI_API_KEY`, Offline Lock rejection, and `fallback_only` downgrade (`TEST-001`, `TEST-004`).

## 10. Related Documents

- [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | [`CLAUDE-CODE-INTEGRATION.md`](CLAUDE-CODE-INTEGRATION.md) | [`ANTIGRAVITY-INTEGRATION.md`](ANTIGRAVITY-INTEGRATION.md)
- [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | [`TOOL-SANDBOXING.md`](../09-security/TOOL-SANDBOXING.md) | [`SCREEN-INVENTORY.md`](../08-ui-ux/SCREEN-INVENTORY.md)
