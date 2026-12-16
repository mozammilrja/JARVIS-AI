# Claude Code Integration — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the `claude_code` `DevToolAdapter` (`DEV-012`, `DEV-013`) enabling JARVIS AI to detect, safely interoperate with, and fall back gracefully from Anthropic's **Claude Code** CLI without relying on undocumented internal TUI or daemon mechanics.

## 2. Scope

- **In Scope:**
  - Binary & authentication capability probing for `claude` CLI (`dev_tool_adapters` key: `claude_code`).
  - Documented CLI delegation (bounded, approval-gated headless prompts), MCP (`stdio`) configuration interoperability, and workspace file-diff observation.
  - Explicit documentation of unverified internal surfaces and safe fallbacks (`fallback_only` mode).
- **Out of Scope:**
  - Scraping or injecting keystrokes into an active interactive Claude Code terminal session without explicit `POL-10` GUI approval.
  - Bypassing Claude Code's own interactive tool-permission prompts or reading Anthropic private session tokens.

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| Developer Agent Spec | [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | `DevToolAdapter` contract & registry lifecycle |
| Functional Requirements | [`FUNCTIONAL-REQUIREMENTS.md`](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `DEV-012`, `DEV-013`, `PLUG-004` |
| Permission Matrix | [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | `POL-02`, `POL-05`, `POL-06`, `POL-11`, `POL-13` |
| Approval Engine | [`APPROVAL-ENGINE.md`](../09-security/APPROVAL-ENGINE.md) | Cloud egress & write-action approval (`SEC-005`) |
| Secret Management | [`DATABASE-SCHEMA.md`](../06-database/DATABASE-SCHEMA.md) | `dev_tool_adapters`, `mcp_servers`, `audit_logs` |

## 4. Component Responsibilities

### 4.1 Honesty & Protocol Support Matrix

| Surface / Protocol | Classification | Details & Verification Rule |
| :--- | :--- | :--- |
| **`claude` CLI presence & version** (`which claude`, `claude --version`) | **Verified (Standard CLI)** | Safe read-only binary check; `PathGuard` confirms executable is non-world-writable. |
| **Non-interactive CLI prompt mode** (e.g., `claude -p ... --output-format json`) | **CLI-Dependent (Verify in Phase 0/7)** | Supported only if `claude --help` probe confirms the exact non-interactive and structured-output flags on the installed version. |
| **MCP (`stdio`) interoperability** (`.mcp.json` / user MCP config) | **Verified Standard (`PLUG-004`)** | JARVIS can expose approved local tools (e.g., read-only workspace index) or consume shared MCP definitions with `High` approval (`POL-13`). |
| **Workspace Git / File Diff Observation** | **Verified Local Fallback** | JARVIS inspects files created/modified by Claude Code via `git status`/`git diff` inside `dev_workspaces` (`POL-02`). |
| **Interactive TUI IPC / Internal Daemon Hooks** | **Unverified / Do Not Assume** | No official stable local socket/RPC API is assumed for attaching to or driving a running interactive `claude` TUI session; marked `requires Phase 0/7 verification` if ever introduced upstream. |

### 4.2 Capability Detection (`detect_capabilities`)
1. Locate `claude` binary on scrubbed `PATH` (plus `~/.local/bin`, `~/.npm-global/bin`, `~/.nvm`).
2. Execute `claude --version` and `claude --help` with `shell=False` and `2.0s` timeout.
3. Parse supported non-interactive flags (`-p`/`--print`, `--output-format`, `--allowedTools` if present) and store the verified flag map in `dev_tool_adapters.capabilities_json`.
4. Probe authentication readiness without reading secret values (check non-secret status output or presence of configured keyring reference `ANTHROPIC_API_KEY` if JARVIS-managed).
5. Set `integration_mode` to `'cli'` (or `'mcp'` if MCP bridge active), or `'fallback_only'` if binary is missing or flags are unverified.

### 4.3 Authentication Requirements
- **User-Managed Auth:** Claude Code typically manages its own OAuth/subscription login or `ANTHROPIC_API_KEY` environment. JARVIS does **not** extract tokens from `~/.claude*` config files.
- **JARVIS-Managed Key (Optional):** If the user configures an Anthropic key in JARVIS OS Keyring (`SCR-085`, `SEC-006`) and explicitly opts into passing it to `claude` subprocesses, it is injected strictly in-memory for the approved invocation and scrubbed from all logs.

### 4.4 Limitations & Safe Fallbacks
- **Limitation:** Interactive TUI prompts inside a user's existing terminal cannot be safely parsed or auto-answered programmatically.
- **Safe Fallbacks:**
  1. **Context & Prompt Handoff:** Copy a secret-redacted task brief + file list to clipboard (`DESKTOP-005`) or write `.jarvis/handoff-claude.md` inside the approved `dev_workspaces` root (`POL-06`).
  2. **Approved Terminal Launch:** Launch the user's allowlisted terminal in `workspace.root_path` (`POL-05`) so the user runs `claude` directly.
  3. **Post-Edit Review:** Once the user finishes in Claude Code, JARVIS runs `git diff` + `SCR-045` code review and test verification (`DEV-005`).

## 5. Data Flow

```mermaid
sequenceDiagram
    participant User
    participant Agent as DeveloperAgent
    participant Adapter as ClaudeCodeAdapter
    participant App as ApprovalEngine
    participant CLI as claude CLI (shell=False)

    User->>Agent: "Delegate refactor task to Claude Code"
    Agent->>Adapter: detect_capabilities()
    alt CLI Verified & Auth Ready
        Adapter->>App: Request POL-11 Cloud Egress + Scope Approval (SCR-090)
        App-->>Adapter: Approved (correlation_id)
        Adapter->>CLI: spawn(claude, [verified_flags], cwd=workspace_root)
        CLI-->>Adapter: Bounded stdout/stderr + workspace edits
        Adapter-->>Agent: Diff summary + audit_logs entry
    else Missing Binary / Unverified Flags / Auth Missing
        Adapter-->>Agent: FallbackPlan (copy prompt / launch terminal / use local DeveloperAgent)
    end
```

## 6. Error Handling

- **Binary Not Found / Flag Mismatch:** Returns `ERR_OS_CAPABILITY_UNSUPPORTED` with `FallbackPlan` (`SCR-052` shows `"Fallback Only"`).
- **Auth Unconfigured / Expired:** Surfaces non-fatal remediation (`"Authenticate Claude Code CLI or switch to local DeveloperAgent"`).
- **Timeout / Hanging Prompt (`claude` awaiting stdin):** Closed `stdin=DEVNULL` in non-interactive mode plus `SEC-009` timeout kills process group cleanly and returns `ERR_RES_TIMEOUT`.
- **Emergency Stop:** Immediately kills active `claude` child process group (`SEC-011`).

## 7. Security & Performance Considerations

- **Cloud Data Egress (`POL-11`):** Every headless `claude` invocation sends workspace code/prompts to Anthropic Cloud; therefore, every delegation is classified `High` (`Require approval`) and displays the target `dev_workspaces` path, prompt summary, and `SecretRedactor` warning in `SCR-090`.
- **Secret Scrubbing:** Before constructing prompts or handoff files, JARVIS scans target snippets for `.env` keys/tokens (`SEC-006`, `SEC-014`).
- **Workspace Jail (`SEC-004`):** `cwd` is strictly validated by `PathGuard`; symlinked directories outside `dev_workspaces` are rejected.
- **Performance:** Binary probe is cached in `dev_tool_adapters` until user re-probes (`SCR-052`); stdout is bounded to prevent memory spikes (`PERF-009`).

## 8. Edge Cases

1. **Headless CLI Blocks on Interactive Confirmation:** Passing `stdin=asyncio.subprocess.DEVNULL` and strict timeout prevents silent deadlock if an unverified flag triggers an interactive prompt.
2. **Offline Lock Enabled (`SCR-082`):** When Offline Lock is active, `ClaudeCodeAdapter` refuses cloud delegation (`ERR_SEC_POLICY_DENIED`) and routes to local Ollama-backed `DeveloperAgent`.
3. **Claude Code Modifies Files Outside Task Intent:** JARVIS runs `git status` before and after execution so the user sees every modified file in `SCR-045`.

## 9. Acceptance & Testing References

- **Requirements:** `DEV-012`, `DEV-013`, `SEC-003`–`SEC-006`, `SEC-009`, `SEC-011`.
- **Tests:** Unit tests with mocked `claude --version` / `--help` outputs verifying flag detection, `DEVNULL` stdin deadlock prevention, `POL-11` approval gating, Offline Lock denial, and `fallback_strategy()` output (`TEST-001`, `TEST-004`).

## 10. Related Documents

- [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | [`CODEX-INTEGRATION.md`](CODEX-INTEGRATION.md) | [`CURSOR-INTEGRATION.md`](CURSOR-INTEGRATION.md)
- [`GIT-INTEGRATION.md`](GIT-INTEGRATION.md) | [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | [`SCREEN-INVENTORY.md`](../08-ui-ux/SCREEN-INVENTORY.md)
