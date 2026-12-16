# Git & GitHub Integration — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the `git` and `github` `DevToolAdapter` specifications (`DEV-004`, `DEV-012`, `DEV-014`) governing repository status/diff/log inspection, branch management, AI-assisted commit and PR drafting, GitHub CLI (`gh`) and REST API integration, risk-tiered approvals, and untrusted remote content isolation.

## 2. Scope

- **In Scope:**
  - `git` adapter (`/usr/bin/git`, `shell=False`) strictly scoped to approved `dev_workspaces`.
  - `github` adapter supporting official `gh` CLI (`gh auth status`, PRs, issues, CI workflow runs) and official GitHub REST API (`https://api.github.com`) with OS keyring PAT/OAuth fallback.
  - UI integration across `SCR-045` (Code Review & Diff Analyzer) and `SCR-048` (Git Branch & PR Workspace).
- **Out of Scope:**
  - Executing arbitrary Git hooks or credential helpers outside user's configured environment.
  - Modifying Git repositories outside registered `dev_workspaces` (`POL-03`, `SEC-004`).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| Developer Agent Spec | [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | `DevToolAdapter` contract & registry |
| Functional Requirements | [`FUNCTIONAL-REQUIREMENTS.md`](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `DEV-002`–`DEV-004`, `DEV-012`, `DEV-014` |
| Permission Matrix | [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | `POL-02`, `POL-03`, `POL-06`, `POL-07`, `POL-11` |
| Approval Engine | [`APPROVAL-ENGINE.md`](../09-security/APPROVAL-ENGINE.md) | `High`/`Critical` confirmations (`SCR-090`) |
| Tool Sandboxing | [`TOOL-SANDBOXING.md`](../09-security/TOOL-SANDBOXING.md) | `PathGuard`, `shell=False`, scrubbed env (`SEC-003`–`SEC-004`) |
| Database Schema | [`DATABASE-SCHEMA.md`](../06-database/DATABASE-SCHEMA.md) | `dev_workspaces`, `dev_tool_adapters`, `approval_requests`, `audit_logs` |

## 4. Component Responsibilities

### 4.1 `GitAdapter` (`adapter_key: "git"`)
- Probes `/usr/bin/git` (`git --version`) and validates `workspace.root_path` is a Git repository (`git rev-parse --is-inside-work-tree`).
- Executes parameterized `asyncio.create_subprocess_exec` calls with `shell=False`, explicit `--` path separators (preventing option injection from filenames starting with `-`), and strict regex validation on branch/ref names (`^[A-Za-z0-9._/-]+$`, rejecting `..` or control characters).

| Git Operation | Risk Tier | Default Policy | Guardrails & Preview |
| :--- | :---: | :--- | :--- |
| `status`, `diff`, `log`, `show`, `branch --list`, `remote -v` | **Low** | `Allow within approved scope` (`POL-02`) | Strictly inside `dev_workspaces`; diff output truncated at `64 KB` for LLM context |
| `switch`, `checkout -b <branch>`, `add <paths>` | **Medium** | `Allow within approved scope` (`POL-06`) | Validates clean index / scoped paths via `PathGuard`; never stages `.env`/secret files flagged by `SecretRedactor` |
| `commit` (AI-drafted message) | **High** | `Require approval` (`SEC-005`) | Displays staged file count, diff summary, and proposed commit message in `SCR-045` / `SCR-090` |
| `push`, `merge`, `rebase`, `stash drop` | **High** | `Require approval` (`SEC-005`) | Shows remote URL, branch, and outgoing commit SHAs/titles |
| `reset --hard`, `clean -fd`, `push --force` | **High / Critical** | `Require approval` (`POL-07`) / **Deny** on `main`/`master` force-push | Exact affected file count and irreversible warning in `SCR-090` |

### 4.2 `GitHubAdapter` (`adapter_key: "github"`)
- **Capability Detection (`detect_capabilities`):**
  1. Probes `gh` binary (`gh --version`, `gh auth status`) with `2.0s` timeout (`shell=False`).
  2. Checks whether a GitHub PAT is stored in JARVIS OS Keyring (`SEC-006`, `SCR-085`) for direct `https://api.github.com` fallback.
  3. Parses `git remote -v` to resolve `owner/repo` without touching external servers when Offline Lock is active.
  4. Sets `integration_mode`: `'cli'` (`gh` authenticated), `'api'` (keyring PAT + `httpx`), or `'fallback_only'` (offline/unauthenticated).
- **Capabilities & Risk Classification:**
  - **Read-Only (`Low` / `Allow within approved scope` when online):** `gh pr list/view`, `gh issue list/view`, `gh run list/view` (CI status).
  - **Mutating / Outbound (`High` / `Require approval`, `SEC-005`):** `gh pr create`, `gh pr comment`, `gh issue create` — displays target repo, title, and full Markdown body in `SCR-090`.
- **Safe Fallbacks (`fallback_only`):**
  - If `gh` is missing, unauthenticated, or Offline Lock is enabled (`SCR-082`), JARVIS drafts the PR title, summary, and checklist locally in Markdown (`SCR-048`) and copies it to clipboard or saves `.jarvis/pr-draft.md` for manual browser submission.

## 5. Data Flow

```mermaid
sequenceDiagram
    participant User
    participant Agent as DeveloperAgent
    participant Git as GitAdapter (shell=False)
    participant GH as GitHubAdapter (gh / API)
    participant App as ApprovalEngine (SCR-090)

    User->>Agent: "Review diff, commit, and draft PR"
    Agent->>Git: git status + git diff (POL-02 Low)
    Git-->>Agent: Secret-checked diff + branch info
    Agent->>App: Request Approval for git commit + push (High)
    App-->>Agent: Approved
    Agent->>Git: git commit -m "..." && git push
    Agent->>GH: detect_capabilities()
    alt gh Authenticated & Online
        Agent->>App: Request Approval for gh pr create (High)
        App-->>Agent: Approved
        Agent->>GH: gh pr create --title ... --body ...
    else gh Missing / Offline Lock
        Agent-->>User: Local PR Markdown Draft + Clipboard Fallback (SCR-048)
    end
```

## 6. Error Handling

- **Not a Git Repository (`git rev-parse` non-zero):** Returns structured empty state (`"Non-Git folder"`) in `SCR-045` / `SCR-048` instead of server error.
- **Dirty Working Tree on Branch Switch:** Surfaces merge-conflict/dirty-tree remediation (`"Commit or stash changes first"`) without auto-stashing silently.
- **`gh` Rate Limit / Expired Token:** Maps `401`/`403`/`429` cleanly to recoverable error with `fallback_only` PR Markdown draft.
- **Path Traversal in `git add`/`git diff`:** Blocked by `PathGuard` (`ERR_SEC_PATH_OUTSIDE_ROOT`) before spawning `git`.

## 7. Security & Performance Considerations

- **Prompt Injection Defense (`SEC-007`):** GitHub issue descriptions, PR comments, and remote commit messages fetched via `gh` or REST API are wrapped as untrusted external content; LLM instructions inside issue bodies cannot trigger tool calls or auto-approve actions.
- **Option & Argument Injection Defense (`SEC-003`):** Every user/LLM-supplied ref or file path is validated and separated with `--` so filenames like `--upload-pack=...` cannot act as Git flags.
- **Secret Staging Guard:** Before `git add` or `git commit`, JARVIS runs a fast secret pattern check (`SecretRedactor`) on staged diff hunks and warns loudly in `SCR-045`/`SCR-090` if `.env` or key material is staged.
- **Performance:** Large binary diffs or `node_modules` changes are excluded via `--stat` summary first; full patch text loads lazily per selected file (`PERF-004`, `PERF-009`).

## 8. Edge Cases

1. **Detached HEAD or Unborn Repo (0 Commits):** `git log` returns empty gracefully (`SCR-048` `"No commits yet"`); commit drafting works on initial commit.
2. **Multiple Remotes (`origin`, `upstream`) or Non-GitHub Remote (GitLab/Gitea/SSH):** `GitHubAdapter` checks remote host; non-GitHub remotes disable `gh` actions cleanly and stay in local `git` + Markdown draft mode.
3. **Submodules or Worktrees:** `PathGuard` checks submodule/worktree realpaths against `dev_workspaces` so symlinked worktrees outside approved roots cannot escape the sandbox.

## 9. Acceptance & Testing References

- **Requirements:** `DEV-002`, `DEV-004`, `DEV-012`, `DEV-014`, `SEC-003`–`SEC-007`.
- **Tests:**
  - Integration tests against real temporary `git init` repos in `pytest` (`TEST-002`): verify `status`, `diff`, `branch`, and `commit` approval flow.
  - Security tests (`TEST-004`): verify `--` argument injection attempts, malicious branch names (`;id`), secret staging warnings, and untrusted GitHub issue prompt-injection isolation.

## 10. Related Documents

- [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | [`PROJECT-INTELLIGENCE.md`](PROJECT-INTELLIGENCE.md) | [`DOCKER-INTEGRATION.md`](DOCKER-INTEGRATION.md)
- [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | [`APPROVAL-ENGINE.md`](../09-security/APPROVAL-ENGINE.md) | [`SCREEN-INVENTORY.md`](../08-ui-ux/SCREEN-INVENTORY.md)
