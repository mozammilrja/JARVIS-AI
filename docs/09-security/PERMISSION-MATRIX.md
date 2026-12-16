# Permission Matrix — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the canonical **4-tier risk classification** and **4 default permission policies** governing every tool, agent action, and external integration (`SEC-015`, `ADR-006`).

## 2. Risk Tiers & Default Policy Definitions

| Risk Tier | Definition | Default Policy |
| :--- | :--- | :--- |
| **Low** | Read-only local inspection, non-destructive UI actions, local offline inference | `Allow` |
| **Medium** | Scoped local writes/edits inside approved workspace, launching allowlisted apps, local volume/brightness | `Allow within approved scope` (or confirm on first workspace/app) |
| **High** | File deletions, Git commits/pushes, Docker container stops/prunes, sending local data to Cloud AI, plugin/MCP install, GUI click/type | `Require approval` |
| **Critical** | System power actions (reboot/shutdown), bulk/recursive delete, external emails/messages, privileged elevation requests | `Require approval` (Explicit modal + countdown/warning) or `Deny` for unguarded raw shell |

## 3. Authoritative Action-to-Policy Matrix

| Policy ID | Action / Tool Category | Risk Tier | Default Policy | Scope / Constraint |
| :--- | :--- | :---: | :--- | :--- |
| `POL-01` | Local LLM chat, memory read, system telemetry read | Low | `Allow` | Local only |
| `POL-02` | Read files, `git status`, `git diff`, run `pytest`/`vitest` | Low | `Allow within approved scope` | Must be inside `dev_workspaces` or approved FS roots (`SEC-004`) |
| `POL-03` | Read/write files outside approved filesystem roots or symlinks escaping root | Critical | `Deny` | Hard block in `PathGuard` |
| `POL-04` | Unrestricted shell execution (`bash -c`, arbitrary binary) | Critical | `Deny` | Permanently disabled (`SEC-003`) |
| `POL-05` | Launch or close allowlisted desktop app (`approved_applications`) | Medium | `Allow within approved scope` | Allowlist check (`DESKTOP-001`) |
| `POL-06` | Write/patch code files inside approved `dev_workspaces` | Medium | `Allow within approved scope` | Diff preview shown; optional strict mode requires approval |
| `POL-07` | Delete files/directories or `git reset --hard` / `docker prune` | High | `Require approval` | Exact target path/count shown in `SCR-090` |
| `POL-08` | Power management (`suspend`, `reboot`, `shutdown`) | Critical | `Require approval` | Explicit modal (`DESKTOP-011`) |
| `POL-09` | Screenshot capture & local OCR/Vision | Medium | `Allow within approved scope` | Wayland Portal consent + blocked on excluded apps (`VISION-010`) |
| `POL-10` | GUI mouse click / keyboard typing automation | High | `Require approval` | Wayland RemoteDesktop portal + per-step/batch approval (`VISION-009`) |
| `POL-11` | Transmit local files, code, or screenshots to Cloud AI provider | High | `Require approval` | Redacted payload preview + provider shown (`SEC-005`) |
| `POL-12` | Send outbound email or external message | Critical | `Require approval` | Recipient + full body preview (`PROD-002`, `SEC-005`) |
| `POL-13` | Install or enable plugin / MCP server | High | `Require approval` | Permission manifest inspection (`PLUG-002`) |
| `POL-14` | Modify security policies, allowlists, or wipe memory/audit settings | Critical | `Require approval` | Explicit UI confirmation (`SCR-077`) |

## 4. Related Documents

- [APPROVAL-ENGINE.md](APPROVAL-ENGINE.md) | [TOOL-SANDBOXING.md](TOOL-SANDBOXING.md) | [TOOL-REGISTRY.md](../03-ai/TOOL-REGISTRY.md)
