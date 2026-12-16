# Tool Sandboxing — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define strict runtime sandboxing, input validation, path jails, subprocess restrictions, and resource bounds enforced around every tool invocation (`SEC-002`, `SEC-003`, `SEC-004`, `SEC-009`).

## 2. Five Mandatory Sandbox Layers

1. **Schema Validation (`SEC-002`):** Pydantic v2 `BaseModel` with `extra="forbid"`, strict string length limits, regex character allowlists for identifiers (branch names, container names), and numeric bounds.
2. **Executable Allowlist (`SEC-003`):** Subprocess tools invoke exact resolved binary paths (e.g., `/usr/bin/git`, `/usr/bin/docker`) using `asyncio.create_subprocess_exec(*argv)` (`shell=False` always). Environment variables are scrubbed to a minimal safe allowlist (`PATH`, `HOME`, `LANG`, `XDG_RUNTIME_DIR`).
3. **Filesystem Root Jail & Symlink Guard (`SEC-004`):**
   - `PathGuard.resolve_and_verify(target_path, mode)`:
     1. Rejects null bytes and raw `..` traversal anomalies.
     2. Resolves canonical path via `os.path.realpath(target_path)`.
     3. Verifies canonical path is strictly inside an approved root (`dev_workspaces` or configured user folders) and NOT inside blocked sensitive directories (`~/.ssh`, `~/.gnupg`, `~/.aws`, `~/.config/jarvis-ai/secrets`, `/etc`, `/root`, `/boot`).
     4. For write/delete, verifies `lstat` parent components to prevent TOCTOU symlink escapes.
4. **Resource Limits (`SEC-009`):** Default `30s` tool timeout (configurable per tool, e.g., `300s` for `pytest`/builds), max `64 KB` LLM output truncation, and `RLIMIT_AS` / memory guardrails where applicable.
5. **Plugin / MCP Isolation (`PLUG-003`):** External `stdio` MCP servers run in isolated subprocesses with explicitly declared working directory and zero inherited secret env vars unless mapped via OS keyring references.

## 3. Related Documents

- [TOOL-REGISTRY.md](../03-ai/TOOL-REGISTRY.md) | [THREAT-MODEL.md](THREAT-MODEL.md) | [MCP-ARCHITECTURE.md](../03-ai/MCP-ARCHITECTURE.md)
