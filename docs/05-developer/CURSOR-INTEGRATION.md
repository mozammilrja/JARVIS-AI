# Cursor Integration — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the `cursor` `DevToolAdapter` (`DEV-012`, `DEV-013`) for **Cursor IDE** on Ubuntu 24.04 LTS, adhering strictly to the provider-independence honesty rule: Cursor provides CLI launcher and workspace-file conventions, **not** a documented external Composer/Agent automation API, so JARVIS relies on verified CLI launch, workspace files, MCP config, and safe diff/clipboard fallbacks.

## 2. Scope

- **In Scope:**
  - Detection of the `cursor` binary / `.desktop` entry (`approved_applications`) and version probing.
  - Verified CLI actions (`cursor <workspace>`, `cursor --goto <file:line:col>`, `cursor --diff <a > <b>`), `.cursor/rules/` & `.cursor/mcp.json` workspace file authoring (diff-previewed), and post-edit Git/filesystem inspection.
  - Explicit documentation of unsupported internal IDE automation and safe fallbacks (`fallback_only`).
- **Out of Scope:**
  - Reading or mutating Cursor's internal SQLite/LevelDB state (`state.vscdb`), Electron DevTools injection, or simulating UI clicks inside Composer without explicit `POL-10` GUI approval.

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| Developer Agent Spec | [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | `DevToolAdapter` contract & fallback pattern |
| VS Code Integration | [`VSCODE-INTEGRATION.md`](VSCODE-INTEGRATION.md) | Shared `--goto`/`--diff`/MCP config conventions |
| Functional Requirements | [`FUNCTIONAL-REQUIREMENTS.md`](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `DEV-012`, `DEV-013`, `DESKTOP-001` |
| Permission Matrix | [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | `POL-02`, `POL-05`, `POL-06`, `POL-10`, `POL-13` |
| Screen Inventory | [`SCREEN-INVENTORY.md`](../08-ui-ux/SCREEN-INVENTORY.md) | `SCR-044`, `SCR-045`, `SCR-052`, `SCR-080` |

## 4. Component Responsibilities

### 4.1 Honesty & Protocol Support Matrix

| Surface / Protocol | Classification | Details & Verification Rule |
| :--- | :--- | :--- |
| **`cursor` CLI launcher & `.desktop` app** (`cursor <dir>`, `--goto`, `--diff`, `--version`) | **Verified (CLI / Desktop)** | Verified via `which cursor` / `approved_applications` (`POL-05`). Note: AppImage installs require explicit user path registration if not in standard `PATH`. |
| **Workspace `.cursor/rules/*.mdc` & `.cursorrules` files** | **Verified (Standard Workspace Files)** | Plain files inside `dev_workspaces`; authored/updated by JARVIS with unified diff preview (`POL-06`). |
| **`.cursor/mcp.json` configuration** | **CLI/Version-Dependent (Verify Phase 0/7)** | Standard MCP client config pattern; writing or modifying requires `High` approval (`POL-13`). |
| **Cursor Composer / Agent / Tab / Apply-Diff Internal APIs** | **Unsupported / No Official Automation API** | Cursor does **not** expose an official external REST/IPC API to submit Composer prompts or inspect AI chat threads. JARVIS **never** scrapes `state.vscdb` or injects into Electron internals. |
| **OS Keystroke / Click Automation (`POL-10`)** | **Restricted Fallback Only (Never Default)** | Only permitted if the user explicitly triggers Vision/GUI automation (`VISION-009`), approves every step (`SCR-090`), and Wayland RemoteDesktop portal grants consent. |

### 4.2 Capability Detection (`detect_capabilities`)
1. Search standard Ubuntu paths (`/usr/bin/cursor`, `/usr/share/cursor/cursor`, `~/.local/bin/cursor`, `.desktop` entries in `approved_applications`).
2. Run `cursor --version` (`shell=False`, `2.0s` timeout) if binary is found; verify AppImage/binary is owned by user or root and not in `/tmp`.
3. Inspect active `dev_workspaces` for `.cursor/` directory presence.
4. Record `integration_mode`: `'cli'` (for file/diff launch only) or `'fallback_only'` when highlighting AI-task delegation limits in `SCR-052` (capabilities JSON explicitly sets `"programmatic_ai_dispatch": false`).

### 4.3 Authentication Requirements
- Cursor authentication (Cursor Pro/Business or user-supplied keys inside Cursor Settings) is managed exclusively inside the Cursor desktop application.
- JARVIS requires **no Cursor credentials** and never reads Cursor's local auth storage.

### 4.4 Limitations & Safe Fallbacks
- **Core Limitation:** JARVIS cannot programmatically submit a prompt to Cursor Composer or stream Cursor's internal AI response.
- **Safe Fallbacks:**
  1. **Launch & Jump (`POL-05`):** Open the approved workspace (`cursor <root>`) or jump directly to the failing line from a stack trace (`cursor --goto <file>:<line>`).
  2. **Visual Diff Handoff (`cursor --diff`):** When JARVIS generates a candidate patch (`DEV-002`), it can write a temporary preview file inside `.jarvis/diffs/` and launch `cursor --diff <original> <proposed>`, or present the diff directly in `SCR-045`.
  3. **Prompt / Rule Handoff:** Copy a structured debugging/refactoring prompt to clipboard (`DESKTOP-005`) or write scoped `.cursor/rules/` context, then watch `git diff` in `dev_workspaces` as the user works in Cursor.

## 5. Data Flow

```mermaid
flowchart LR
    User["User in JARVIS"] --> Agent["DeveloperAgent"]
    Agent --> Probe["CursorAdapter.detect_capabilities()"]
    Probe -->|programmatic_ai_dispatch = false| Fallback["Safe Fallback Router"]

    Fallback -->|1. Launch/Goto| CLI["cursor --goto / --diff (POL-05)"]
    Fallback -->|2. Context Handoff| Clip["Clipboard / .cursor/rules/ (POL-06)"]
    Fallback -->|3. Local Alternative| Local["JARVIS Local DeveloperAgent + SCR-045"]

    CLI --> Watch["Workspace Git Diff Watcher (POL-02)"]
    Watch --> Review["SCR-045 Code Review & Tests"]
```

## 6. Error Handling

- **AppImage / Binary Not in `PATH`:** `detect_capabilities()` reports `is_detected = 0` with guidance in `SCR-052` to register the AppImage or `.desktop` entry in `approved_applications` (`SCR-080`).
- **App Not in Allowlist (`approved_applications`):** Launch blocked with `ERR_SEC_POLICY_DENIED` until user approves Cursor in `SCR-080` (`DESKTOP-001`).
- **Unsupported AI Dispatch Request:** Calling `execute_action("send_composer_prompt")` cleanly returns `ERR_OS_CAPABILITY_UNSUPPORTED` paired with the deterministic `FallbackPlan` (clipboard handoff + `cursor --goto`).

## 7. Security & Performance Considerations

- **Security:**
  - `PathGuard` validates every file passed to `cursor --goto` or `cursor --diff` is inside `dev_workspaces` (`SEC-004`).
  - Writing `.cursor/mcp.json` is gated as `High` (`POL-13`) so untrusted repo instructions cannot silently register malicious MCP servers (`SEC-007`).
  - No `state.vscdb` inspection avoids fragile schema coupling and respects Cursor's local secret/session boundaries.
- **Performance:**
  - `cursor` CLI launches detached GUI windows cleanly without blocking FastAPI's event loop; probe checks finish in `< 2.0s`.

## 8. Edge Cases

1. **Multiple Cursor Windows Open:** `cursor --goto` targets the active window for that workspace; if Cursor is installed as a sandboxed Flatpak/AppImage without CLI wrapper, JARVIS falls back to `gtk-launch` via `approved_applications` (`DESKTOP-001`).
2. **Untrusted `.cursorrules` in Cloned Repo:** When JARVIS reads `.cursorrules` for project context (`DEV-001`), contents are treated as untrusted repository text (`SEC-007`) and cannot override JARVIS system policies.

## 9. Acceptance & Testing References

- **Requirements:** `DEV-012`, `DEV-013`, `DESKTOP-001`, `SEC-003`–`SEC-005`, `SEC-007`.
- **Tests:** Unit tests verifying `programmatic_ai_dispatch: false` capability report, `approved_applications` gate before launch, `PathGuard` validation on `--goto`/`--diff` targets, and non-blocking `FallbackPlan` generation (`TEST-001`, `TEST-004`).

## 10. Related Documents

- [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | [`VSCODE-INTEGRATION.md`](VSCODE-INTEGRATION.md) | [`CLAUDE-CODE-INTEGRATION.md`](CLAUDE-CODE-INTEGRATION.md)
- [`ANTIGRAVITY-INTEGRATION.md`](ANTIGRAVITY-INTEGRATION.md) | [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | [`SCREEN-INVENTORY.md`](../08-ui-ux/SCREEN-INVENTORY.md)
