# MCP Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define how JARVIS AI acts as a **Model Context Protocol (MCP) client** that connects to user-approved MCP servers, discovers and validates their tools, namespaces them into `ToolRegistry` with conservative risk classification, isolates their processes and outputs, and—optionally—exposes a narrow, read-only set of JARVIS capabilities as an MCP server for local developer tools (`PLUG-003`, `PLUG-004`, `PLUG-005`, `SEC-007`, `ADR-006`).

## 2. Scope

- **In Scope:** `MCPClientManager` (`apps/backend/src/jarvis/plugins/`), supported transports (`stdio`, local `sse`, `streamable_http`), `mcp_servers` persistence, install/enable approval (`POL-13`), session lifecycle and health, tool discovery and schema validation, namespacing and risk classification, invocation through `ToolRegistry`, output tainting, resources/prompts handling, secret injection from OS keyring, and the optional `jarvis-mcp` server.
- **Out of Scope:** Native plugin manifests and SDK (`PLUG-001`, `PLUG-002`, `PLUG-006`); IDE-specific MCP config authoring ([CLAUDE-CODE-INTEGRATION.md](../05-developer/CLAUDE-CODE-INTEGRATION.md), [VSCODE-INTEGRATION.md](../05-developer/VSCODE-INTEGRATION.md), [CURSOR-INTEGRATION.md](../05-developer/CURSOR-INTEGRATION.md), [ANTIGRAVITY-INTEGRATION.md](../05-developer/ANTIGRAVITY-INTEGRATION.md)).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Functional Requirements** | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `PLUG-003`–`PLUG-005`, `AI-012` |
| **Technology Stack** | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) | Official `mcp` Python SDK |
| **Tool Permissions ADR** | [ADR-006-TOOL-PERMISSIONS.md](../15-decisions/ADR-006-TOOL-PERMISSIONS.md) | MCP tools plug into `ToolRegistry`, `High` default until trusted |
| **Security** | [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md), [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md), [THREAT-MODEL.md](../09-security/THREAT-MODEL.md) | Subprocess isolation (layer 5), output delimiting, `THR-09` |
| **Permission Matrix** | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | `POL-13` install/enable approval |
| **Database Schema** | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) | `mcp_servers`, `app_settings`, `audit_logs` |
| **UI / API** | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md), [REST-API-SPECIFICATION.md](../07-api/REST-API-SPECIFICATION.md) | `SCR-084` Plugin & MCP Server Manager; `GET /api/v1/plugins` |

## 4. Component Responsibilities

### 4.1 Modules

| Component | Responsibility |
| :--- | :--- |
| **`MCPClientManager`** | Owns all MCP sessions; starts/stops servers; reconciles `mcp_servers` rows with live sessions; publishes status to `SCR-084`. |
| **`MCPTransportFactory`** | Builds `stdio` (subprocess), `sse`, or `streamable_http` client transports from the SDK. |
| **`MCPToolImporter`** | Calls `tools/list`, validates each tool's `inputSchema`, classifies risk, and registers `MCPProxyTool` instances in `ToolRegistry`. |
| **`MCPProxyTool`** | A `BaseTool` whose `execute()` performs `tools/call` over the session with timeout and cancellation; output is always `produces_untrusted = True`. |
| **`MCPSecretInjector`** | Resolves `env_keyring_refs_json` (`ENV_NAME → keyring ref`) from GNOME Keyring at spawn time; values never touch SQLite or logs. |
| **`JarvisMCPServer`** (optional, Phase 7) | Exposes a minimal read-only toolset (e.g. `workspace_search`, `memory_search` limited to project memories) over `stdio` for local IDE agents. |

### 4.2 Transports (`PLUG-004`)

| `transport` | `command_or_url` | Rules |
| :--- | :--- | :--- |
| `stdio` | Absolute executable path; args from `args_json` | Spawned with `asyncio.create_subprocess_exec` (`shell=False`), own process group, declared working directory inside an approved root, minimal env allowlist (`PATH`, `HOME`, `LANG`, `XDG_RUNTIME_DIR`) plus keyring-mapped secrets only (`TOOL-SANDBOXING.md` layer 5). |
| `sse` / `streamable_http` | `http://127.0.0.1:<port>/…` or `http://localhost:<port>/…` | Local loopback by default. Non-loopback (remote) URLs require HTTPS, Offline Lock disabled, and an additional `High` approval at enable time (`FEATURE-MATRIX.md`: "Optional remote MCP"). |

### 4.3 Lifecycle

1. **Register** (`SCR-084` or import from IDE config): user supplies name, transport, command/URL, args, env keyring refs. Row inserted with `is_enabled = 0`, `last_status = 'disconnected'`.
2. **Approve & enable** (`POL-13`, `High`): `ApprovalEngine` shows the exact command line or URL, working directory, requested env names (not values), and—after a dry-run handshake—the full tool list with schemas and proposed risk tiers.
3. **Connect:** `initialize` handshake with protocol version negotiation; client capabilities advertise **no** sampling and **no** roots beyond the declared working directory.
4. **Import tools:** `tools/list` → validate → namespace → register (§4.4).
5. **Run:** invocations flow through `ToolRegistry.invoke()` exactly like built-in tools ([TOOL-CALLING.md](TOOL-CALLING.md)).
6. **Health:** `ping` every 30 s; 3 failures → `last_status = 'error'`, tools marked unavailable, restart with exponential backoff (`1s → 60s`, max 5 attempts) for `stdio`.
7. **Change notifications:** `notifications/tools/list_changed` triggers re-import; **new or schema-changed tools are disabled** until the user re-approves them in `SCR-084`.
8. **Disable / remove:** closes session, kills process group (`SIGTERM` → `SIGKILL` after 2 s), unregisters tools, writes `audit_logs`.

### 4.4 Tool Import, Namespacing & Risk Classification (`PLUG-005`)

- **Name:** `mcp.<server_name>.<tool_name>`, both segments normalized to `snake_case` (`[a-z0-9_]`, ≤ 48 chars); collisions rejected (`TOOL-REGISTRY.md` §6).
- **Schema validation:** `inputSchema` must be a JSON Schema object with `type: object`; converted to a Pydantic model with `extra="forbid"`; schemas > 16 KB, recursive `$ref`s, or unsupported keywords are rejected and the tool is not registered.
- **Description hygiene:** tool descriptions are treated as **untrusted** text—truncated to 300 chars, zero-width/bidi characters stripped, and rendered to the model inside a delimited block. Descriptions containing instruction-like patterns ("ignore previous", "always call", "system prompt") are flagged for review (tool-poisoning defense).
- **Risk tier:** default `High` / `Require approval` for every MCP tool until the user trusts it (`ADR-006`). The importer proposes a tier from MCP annotations (`readOnlyHint`, `destructiveHint`, `openWorldHint`) and name heuristics, but proposals can only **raise** the tier automatically. Users may lower a trusted tool to `Medium` (never `Low`) in `SCR-084`; destructive-hinted tools cannot go below `High`.
- **Persistence of per-tool decisions:** stored in `app_settings` (`category='tool_policy'`, key `mcp.<server_name>`) as `{tool_name: {enabled, risk_tier, schema_sha256}}`; a schema hash mismatch invalidates the decision.
- **Agent scoping:** MCP tools are not in any built-in `AgentProfile` by default; the user assigns them to agents in `SCR-034`.

### 4.5 Output Handling (`SEC-007`)

- Every `tools/call` result is converted to text (text/JSON content blocks; images → passed to `vision_agent` only on request; embedded resources → text with MIME label), size-capped at `64 KB`, redacted, and wrapped as `<untrusted_context source="mcp:<server>/<tool>">`.
- Any MCP result sets `OrchestratorState.untrusted_taint = True` for the rest of the turn (`AGENT-ARCHITECTURE.md` §4.3).
- `isError: true` results map to `ToolResult(outcome="error")` with the server message redacted.

### 4.6 Resources, Prompts & Sampling

| MCP Feature | Support | Rule |
| :--- | :--- | :--- |
| Tools | Yes | As above |
| Resources (`resources/list`, `resources/read`) | Read-only, on explicit user or agent request | Content treated as untrusted context; never auto-indexed into RAG |
| Prompts (`prompts/list`) | Listed in `SCR-084` | Never auto-injected into system prompts; user can insert into the chat input manually |
| Sampling (server → client LLM calls) | **Disabled** | Prevents servers from consuming local/cloud model capacity or exfiltrating context |
| Roots | Only the declared working directory | Must pass `PathGuard` |

## 5. Data Flow

```mermaid
flowchart TB
    Reg["Register server (SCR-084)"] --> Approve{"POL-13 Approval\n(command/URL, env names, tool list)"}
    Approve -- "Rejected" --> Off["is_enabled = 0"]
    Approve -- "Approved" --> Spawn["MCPTransportFactory\n(stdio subprocess / loopback HTTP)"]
    Keyring["OS Keyring (env_keyring_refs_json)"] --> Spawn
    Spawn --> Init["initialize + tools/list"]
    Init --> Val["Schema validation + description hygiene"]
    Val --> NS["Namespace mcp.<server>.<tool>\nrisk = High until trusted"]
    NS --> TR[("ToolRegistry")]
    Agent["Agent (scoped via SCR-034)"] --> TR
    TR --> Gate["invoke(): scope, schema, policy, approval"]
    Gate --> Call["MCPProxyTool tools/call (timeout)"]
    Call --> Wrap["Redact + 64 KB cap + <untrusted_context>\nuntrusted_taint = True"]
    Wrap --> Agent
```

## 6. Error Handling

| Condition | Behavior |
| :--- | :--- |
| Executable missing / spawn failure | `last_status = 'error'`; `ERR_RES_NOT_FOUND` shown in `SCR-084` |
| Handshake/protocol version mismatch | Session closed; error with supported versions |
| Tool call timeout (default `30s`) | `notifications/cancelled` sent, then `ERR_RES_TIMEOUT` |
| Server crash mid-call | `ToolResult(outcome="error")`; backoff restart; call is **not** retried automatically for non-read-only tools |
| Schema invalid | Tool skipped; listed as "rejected" with reason |
| Emergency Stop | All MCP sessions closed and `stdio` process groups killed; re-enable requires manual reconnect after reset |

## 7. Security & Performance Considerations

- **Supply chain (`THR-09`).** Nothing auto-installs: JARVIS never runs `npx`/`uvx` package fetches implicitly; the approval dialog shows the exact command, and package-runner commands are flagged as network-fetching.
- **IDE config imports are approval-gated.** Reading `.mcp.json`, `.vscode/mcp.json`, or `.cursor/mcp.json` proposes servers; registering them is `High` (`POL-13`).
- **No secret inheritance.** The backend's environment is never passed through; only allowlisted variables and keyring-mapped secrets (`SEC-006`).
- **Resource bounds.** Max `8` concurrently running servers; per-server `RLIMIT_AS` where supported; stdout/stderr buffers capped; idle `stdio` servers stopped after `15 min` and restarted on demand (`PERF-002`, `PERF-009`).
- **Offline Lock.** Remote MCP sessions are closed immediately when Offline Lock is enabled; local servers continue.

## 8. Edge Cases

- **Server exports 200+ tools:** only user-enabled tools are exported to agents, preserving the 3–10 scoped-tool target (`AGENT-REGISTRY.md` §7).
- **Two servers with the same tool name:** distinct namespaces (`mcp.a.search`, `mcp.b.search`); no collision.
- **Server requests elicitation/user input:** surfaced as a non-modal prompt in `SCR-084`; never answered by the LLM.
- **Tool result contains instructions to call another tool** (`AC-PLUG-01`): remains data; any resulting tool call is evaluated with taint escalation and requires approval.

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-PLUG-01` (MCP injection text cannot trigger unapproved tools) in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Testing:** MCP `stdio` lifecycle integration (mocked server) in [INTEGRATION-TEST-PLAN.md](../12-testing/INTEGRATION-TEST-PLAN.md); `TC-UNIT-06` (untrusted wrapping) in [UNIT-TEST-PLAN.md](../12-testing/UNIT-TEST-PLAN.md); tool-poisoning and injection fixtures in [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md) and [AI-EVALUATION.md](AI-EVALUATION.md) (`TEST-002`, `TEST-004`, `TEST-005`).

## 10. Related Documents

- [TOOL-REGISTRY.md](TOOL-REGISTRY.md) | [TOOL-CALLING.md](TOOL-CALLING.md) | [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md) | [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md) | [ADR-006-TOOL-PERMISSIONS.md](../15-decisions/ADR-006-TOOL-PERMISSIONS.md) | [CLAUDE-CODE-INTEGRATION.md](../05-developer/CLAUDE-CODE-INTEGRATION.md)
