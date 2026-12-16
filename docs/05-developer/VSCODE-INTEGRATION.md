# VS Code Integration — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the `vscode` `DevToolAdapter` (`DEV-012`, `DEV-013`) integrating JARVIS AI with **Visual Studio Code** (`code`), separating verified official `code` CLI and workspace file surfaces from an **optional** local companion extension (`extension` mode) and explicitly rejecting reliance on undocumented third-party extension APIs.

## 2. Scope

- **In Scope:**
  - `code` CLI probing (`code --version`, `code --list-extensions`, `code --status`) and workspace/file actions (`code <workspace>`, `code --goto <file>:<line>:<col>`, `code --diff <left> <right>`).
  - Scoped reading/authoring of `.vscode/settings.json`, `.vscode/tasks.json`, `.vscode/launch.json`, and `.vscode/mcp.json` inside approved `dev_workspaces`.
  - Optional Phase 7+ `jarvis-vscode-bridge` local extension protocol (loopback/UNIX socket with `SEC-008` bearer token) and clean CLI/file-watch fallbacks when absent.
- **Out of Scope:**
  - Driving closed third-party extensions (such as GitHub Copilot Chat internals) via undocumented private extension hosts.

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| Developer Agent Spec | [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | `DevToolAdapter` contract & registry |
| Cursor Integration | [`CURSOR-INTEGRATION.md`](CURSOR-INTEGRATION.md) | Shared VS Code-family CLI conventions |
| Functional Requirements | [`FUNCTIONAL-REQUIREMENTS.md`](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `DEV-012`, `DEV-013`, `DESKTOP-001`, `PLUG-004` |
| Permission Matrix | [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | `POL-02`, `POL-05`, `POL-06`, `POL-13` |
| API Security | [`DATABASE-SCHEMA.md`](../06-database/DATABASE-SCHEMA.md) | `dev_tool_adapters`, `approved_applications`, `audit_logs` |

## 4. Component Responsibilities

### 4.1 Honesty & Protocol Support Matrix

| Surface / Protocol | Classification | Details & Verification Rule |
| :--- | :--- | :--- |
| **`code` CLI** (`--version`, `--list-extensions`, `<dir>`, `--goto`, `--diff`) | **Verified (Official VS Code CLI)** | Stable official CLI flags supported across VS Code `.deb`/Snap installations. |
| **`.vscode/` workspace files** (`tasks.json`, `launch.json`, `settings.json`, `mcp.json`) | **Verified (Standard Workspace JSON)** | Parsed safely (JSONC comment-stripped) inside `dev_workspaces`; edits require diff preview (`POL-06`) and `mcp.json` changes require `High` approval (`POL-13`). |
| **Optional `jarvis-vscode-bridge` Companion Extension** | **Optional First-Party Extension (Phase 7+)** | If user explicitly installs & pairs JARVIS's own companion extension, exposes active file path, cursor line, open tabs, and Language Server diagnostics over authenticated `127.0.0.1` / UNIX socket. **Never assumed installed.** |
| **Third-Party Extension Internal APIs** (e.g., Copilot Chat, proprietary AI plugins) | **Unverified / Do Not Assume** | No automation or scraping of third-party VS Code extensions' internal state or webviews. |

### 4.2 Capability Detection (`detect_capabilities`)
1. Locate `code` (or `codium` if explicitly mapped, tracked distinctly) via scrubbed `PATH` (`/usr/bin/code`, `/snap/bin/code`).
2. Run `code --version` and `code --list-extensions` (`shell=False`, `3.0s` timeout) to record VS Code version and whether `jarvis.jarvis-vscode-bridge` is installed.
3. Probe optional companion extension health endpoint if installed and paired.
4. Persist `integration_mode = 'extension'` when the companion bridge responds authenticated, or `'cli'` when only the `code` CLI is available, or `'fallback_only'` if `code` is missing.

### 4.3 Authentication Requirements
- **CLI Mode:** No credentials required; respects OS user session and `approved_applications` (`POL-05`).
- **Optional Companion Extension Mode:** Authenticates exclusively with JARVIS's per-boot 256-bit loopback token (`SEC-008`) or user-scoped UNIX domain socket (`0600` permissions). Never accepts unauthenticated requests from external origins.

### 4.4 Limitations & Safe Fallbacks
- **Limitation (Without Companion Extension):** `code` CLI cannot report which file/line the user currently has focused or stream live LSP compiler squiggles back to JARVIS.
- **Safe Fallbacks:**
  1. **CLI Navigation & Diffs:** Use `code --goto <file>:<line>:<col>` to jump to stack-trace locations and `code --diff <orig> <proposed>` for visual patch inspection (`DEV-002`, `DEV-003`).
  2. **Workspace Diagnostics Fallback:** Run `tsc --noEmit`, `ruff`, or `eslint` directly via allowlisted `DeveloperAgent` runners (`DEV-010`) instead of needing LSP diagnostics from VS Code.
  3. **Git Diff Watch:** Monitor workspace changes via `git status` / `git diff` (`DEV-004`).

## 5. Data Flow

```mermaid
flowchart TB
    Agent["DeveloperAgent"] --> Probe["VsCodeAdapter.detect_capabilities()"]
    Probe --> Bridge{"jarvis-vscode-bridge\nactive & authenticated?"}
    Bridge -->|Yes (extension mode)| Ext["Authenticated Local Socket\n(active file, LSP diagnostics, open diff)"]
    Bridge -->|No (cli / fallback_only)| CLI["Official code CLI\n(--goto, --diff, --list-extensions)"]
    CLI --> LocalTools["Local Linters & Git Diff (ruff/tsc/git)"]
```

## 6. Error Handling

- **VS Code Installed via Snap / Flatpak Sandbox:** If `code` CLI fails inside restricted sandbox or isn't in `PATH`, adapter falls back to `approved_applications` `.desktop` launch (`DESKTOP-001`) and local `SCR-045` diff viewer.
- **Companion Extension Offline / Version Mismatch:** Transparently degrades from `extension` mode to `cli` mode without failing the user's coding task; `SCR-052` updates badge from `"Extension Active"` to `"CLI Mode"`.
- **Malformed JSONC in `.vscode/tasks.json`:** Parser reports structured line/column syntax error instead of crashing `ProjectIntelligence`.

## 7. Security & Performance Considerations

- **Security:**
  - `PathGuard` validates all paths passed to `code --goto` / `code --diff` are inside `dev_workspaces` (`SEC-004`).
  - Reading `.vscode/tasks.json` never auto-executes tasks; shell tasks inside `.vscode/tasks.json` are still blocked by `POL-04` unless mapped to an allowlisted runner binary (`pytest`, `npm`, `cargo`, `ruff`, `eslint`).
  - Companion extension (if enabled) binds strictly to `127.0.0.1` or `$XDG_RUNTIME_DIR/jarvis-vscode.sock` (`SEC-008`).
- **Performance:**
  - `code --list-extensions` is only run during explicit probe or startup discovery (`dev_tool_adapters`), never per chat turn (`PERF-005`).

## 8. Edge Cases

1. **Remote-SSH / Devcontainer Window:** If user is editing a remote SSH container inside VS Code, local `code --goto` cannot resolve remote paths inside local `dev_workspaces`; adapter warns cleanly and switches to local path guidance.
2. **VSCodium (`codium`):** Only probed if configured; kept separate from `code` so extension/CLI paths are never conflated.
3. **Large Diff Preview:** Creating temp comparison files for `code --diff` writes to a bounded `.jarvis/tmp/` cleanup directory inside the workspace (or OS temp) and cleans up stale previews automatically.

## 9. Acceptance & Testing References

- **Requirements:** `DEV-012`, `DEV-013`, `DESKTOP-001`, `SEC-003`, `SEC-004`, `SEC-008`.
- **Tests:** Unit tests with mocked `code --version` / `--list-extensions`, JSONC `.vscode/tasks.json` parsing, `extension` → `cli` automatic degradation test, and `PathGuard` validation on `--goto`/`--diff` (`TEST-001`, `TEST-004`).

## 10. Related Documents

- [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | [`CURSOR-INTEGRATION.md`](CURSOR-INTEGRATION.md) | [`ANTIGRAVITY-INTEGRATION.md`](ANTIGRAVITY-INTEGRATION.md)
- [`PROJECT-INTELLIGENCE.md`](PROJECT-INTELLIGENCE.md) | [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | [`SCREEN-INVENTORY.md`](../08-ui-ux/SCREEN-INVENTORY.md)
