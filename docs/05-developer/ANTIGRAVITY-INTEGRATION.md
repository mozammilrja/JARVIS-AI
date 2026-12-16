# Antigravity Integration — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the `antigravity` `DevToolAdapter` (`DEV-012`, `DEV-013`) enabling JARVIS AI to detect, launch workspaces in, optionally interoperate via MCP with, and observe workspace diffs from **Google Antigravity** (`antigravity` / `agy`), strictly enforcing the honesty rule that no proprietary internal IDE/agent IPC API is assumed.

## 2. Scope

- **In Scope:**
  - Detection of Antigravity desktop/CLI binaries (`antigravity`, `agy`) and `.desktop` entries in `approved_applications`.
  - Workspace opening (`<binary> <workspace_root>`) via `POL-05`, optional MCP (`stdio`) tool exposure (`PLUG-004`, `POL-13`), and Git/filesystem diff observation inside `dev_workspaces`.
  - Explicit documentation of unverified internal IDE surfaces and safe fallbacks (`fallback_only`).
- **Out of Scope:**
  - Reading private Antigravity app-data (`~/.gemini/antigravity*` conversation logs or internal state) or injecting commands into Antigravity's internal agent UI.

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| Developer Agent Spec | [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | `DevToolAdapter` contract & registry |
| Functional Requirements | [`FUNCTIONAL-REQUIREMENTS.md`](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `DEV-012`, `DEV-013`, `DESKTOP-001`, `PLUG-004` |
| Permission Matrix | [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | `POL-02`, `POL-03`, `POL-05`, `POL-06`, `POL-13` |
| Tool Sandboxing | [`TOOL-SANDBOXING.md`](../09-security/TOOL-SANDBOXING.md) | `PathGuard` root boundaries & blocked directories |
| Screen Inventory | [`SCREEN-INVENTORY.md`](../08-ui-ux/SCREEN-INVENTORY.md) | `SCR-044`, `SCR-045`, `SCR-052`, `SCR-080`, `SCR-084` |

## 4. Component Responsibilities

### 4.1 Honesty & Protocol Support Matrix

| Surface / Protocol | Classification | Details & Verification Rule |
| :--- | :--- | :--- |
| **Desktop / CLI binary presence** (`which agy`, `which antigravity`, `.desktop` in `approved_applications`) | **Verified (Standard Linux Binary / Desktop)** | Checked via `shutil.which` + `approved_applications` (`POL-05`); snap/flatpak paths resolved cleanly. |
| **Open workspace / file CLI flags** (`agy <workspace_path>`, `--version`, `--help`) | **CLI-Dependent (Verify in Phase 0/7)** | Exact subcommands/flags of installed `agy` / `antigravity` CLI (beyond basic folder launch) are verified via `--help` during Phase 0/7 probe rather than assumed. |
| **MCP (`stdio`) Interoperability** (`PLUG-004`) | **Verified Standard (Opt-In Only)** | If user enables MCP integration (`POL-13`, `SCR-084`), JARVIS can consume an Antigravity-compatible MCP server or expose scoped read-only workspace tools via standard MCP `stdio`. |
| **Workspace File & Git Diff Observation** | **Verified Local Fallback** | JARVIS monitors `dev_workspaces` via `git status`/`git diff` and presents edits in `SCR-045` (`DEV-002`, `DEV-004`). |
| **Antigravity Internal Agent RPC / Conversation / Transcript APIs** | **Unverified / Do Not Assume** | Any undocumented internal daemon socket, desktop-app sidecar, or agent orchestration hook is treated as **unavailable** (`requires Phase 0/7 verification` if an official public CLI/SDK is published and explicitly enabled). |

### 4.2 Capability Detection (`detect_capabilities`)
1. Probe `agy` and `antigravity` binaries (including `/snap/bin/`, `/usr/bin/`, `~/.local/bin/`) and matching `.desktop` entries in `approved_applications`.
2. Execute `<binary> --version` and `<binary> --help` (`shell=False`, `2.0s` timeout) to inspect documented CLI capabilities without launching GUI windows during probe.
3. Check whether user has explicitly enabled an MCP bridge in `mcp_servers` (`SCR-084`).
4. Store `"programmatic_agent_ipc": false` (unless an official verified CLI/API flag is confirmed in Phase 0/7) and set `integration_mode` to `'cli'`, `'mcp'`, or `'fallback_only'`.

### 4.3 Authentication Requirements
- Antigravity manages its own Google/account authentication inside its own runtime/sandbox.
- JARVIS stores **zero** Antigravity credentials and never accesses Antigravity's credential or session directories (`PathGuard` blocks access outside approved `dev_workspaces`).

### 4.4 Limitations & Safe Fallbacks
- **Limitation:** JARVIS cannot directly dispatch prompts into a running Antigravity GUI conversation or read its internal reasoning stream without an official public API.
- **Safe Fallbacks:**
  1. **Workspace Launch (`POL-05`):** Launch Antigravity pointed strictly at an approved `dev_workspaces.root_path` (`agy <root_path>` or `gtk-launch`).
  2. **Structured Handoff Brief:** Copy a secret-redacted task specification + target file paths to clipboard (`DESKTOP-005`) or write `.jarvis/handoff-task.md` inside the workspace (`POL-06`).
  3. **Post-Edit Verification:** After edits occur in the workspace, JARVIS runs `git diff` review (`SCR-045`), `pytest`/`vitest` (`SCR-046`), and security scans (`DEV-010`).

## 5. Data Flow

```mermaid
flowchart TB
    User["User Request"] --> Agent["DeveloperAgent"]
    Agent --> Probe["AntigravityAdapter.detect_capabilities()"]
    Probe -->|Binary / Desktop Entry Found| Mode{"Verified Mode?"}
    Mode -->|cli / fallback_only| Launch["Open Approved Workspace (POL-05) + Copy Task Brief"]
    Mode -->|mcp enabled by user| MCP["Standard MCP stdio Bridge (POL-13)"]
    Launch --> Diff["Observe Workspace via Git Diff & Test Runners (SCR-045 / SCR-046)"]
    MCP --> Diff
```

## 6. Error Handling

- **Binary Not Found (`antigravity`/`agy` absent):** Records `is_detected = 0`, marks `"Fallback Only"` in `SCR-052`, and keeps full local `DeveloperAgent` workflows operational.
- **App Not Allowlisted (`approved_applications`):** Launch blocked with `ERR_SEC_POLICY_DENIED` until approved in `SCR-080`.
- **Unsupported Agent Dispatch Call:** Returns `ERR_OS_CAPABILITY_UNSUPPORTED` along with the deterministic `FallbackPlan` (workspace launch + clipboard brief).
- **Probe Timeout (e.g., Snap cold start):** Bounded by `2.0s` timeout (`ERR_RES_TIMEOUT` caught gracefully, falling back to `.desktop` presence detection).

## 7. Security & Performance Considerations

- **Boundary Isolation:** `PathGuard` (`SEC-004`) prevents JARVIS from opening or scanning `~/.gemini/` or Antigravity internal app directories; only user-approved `dev_workspaces` paths may be passed to the launcher.
- **No Unapproved MCP Auto-Registration (`POL-13`):** JARVIS never modifies Antigravity's MCP config files without `High` approval (`SCR-090`).
- **Performance:** Non-blocking probe avoids spawning full Electron/GUI processes during `GET /api/v1/developer/adapters` (`PERF-005`).

## 8. Edge Cases

1. **Snap Packaging (`snap/antigravity-cli` or desktop snap):** `PATH` probing includes `/snap/bin`, and `.desktop` fallback handles environments where CLI wrappers are absent.
2. **CLI Spawns GUI Blocking Stdout:** Launcher uses `start_new_session=True` with detached stdio so closing or restarting JARVIS does not kill the user's open IDE window.
3. **Both `agy` and `antigravity` Present:** Adapter prefers the verified CLI binary recorded in `dev_tool_adapters.executable_path` and deduplicates capability rows.

## 9. Acceptance & Testing References

- **Requirements:** `DEV-012`, `DEV-013`, `DESKTOP-001`, `PLUG-004`, `SEC-003`–`SEC-005`.
- **Tests:** Unit tests verifying `detect_capabilities()` on missing binary, Snap binary, and `--help` output; verification that `programmatic_agent_ipc` defaults to `false`; `PathGuard` checks on workspace launch arguments (`TEST-001`, `TEST-004`).

## 10. Related Documents

- [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | [`CURSOR-INTEGRATION.md`](CURSOR-INTEGRATION.md) | [`CLAUDE-CODE-INTEGRATION.md`](CLAUDE-CODE-INTEGRATION.md)
- [`VSCODE-INTEGRATION.md`](VSCODE-INTEGRATION.md) | [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | [`SCREEN-INVENTORY.md`](../08-ui-ux/SCREEN-INVENTORY.md)
