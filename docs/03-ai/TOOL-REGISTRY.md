# Tool Registry — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the authoritative `ToolRegistry` (`apps/backend/src/jarvis/ai/tools/`): the registration contract, naming rules, metadata, risk-tier and policy bindings, and the complete catalog of built-in tools referenced by the 17 `AgentProfile` definitions. The registry is the **only** mechanism through which agents, workflows, voice commands, and MCP servers can cause side effects (`SEC-002`, `SEC-015`, `AI-012`, `ADR-006`).

## 2. Scope

- **In Scope:** `BaseTool` contract and registry metadata, naming convention, registration lifecycle and startup validation, the built-in tool catalog (identifier, owning domain, risk tier, `POL-xx` mapping, read-only flag, timeout), dynamic MCP tool registration rules, agent scoping, and user-tightenable overrides (`SCR-034`, `SCR-080`).
- **Out of Scope:** Runtime invocation sequence, repair loops, and scheduling ([TOOL-CALLING.md](TOOL-CALLING.md)); sandbox/subprocess mechanics ([TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md)); MCP transport ([MCP-ARCHITECTURE.md](MCP-ARCHITECTURE.md)).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Permission Matrix** | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | Canonical `Low`/`Medium`/`High`/`Critical` tiers and `POL-01`–`POL-14` |
| **Agent Registry** | [AGENT-REGISTRY.md](AGENT-REGISTRY.md) | Per-agent `allowed_tools` and `max_risk_tier` |
| **Low-Level Design** | [LOW-LEVEL-DESIGN.md](../02-architecture/LOW-LEVEL-DESIGN.md) | `BaseTool` interface (§3.1) |
| **Tool Permissions ADR** | [ADR-006-TOOL-PERMISSIONS.md](../15-decisions/ADR-006-TOOL-PERMISSIONS.md) | No raw shell; composable scoped tools; MCP default `High` |
| **Desktop / Developer Domains** | [COMPUTER-CONTROL.md](../04-desktop/COMPUTER-CONTROL.md), [DEVELOPER-AGENT.md](../05-developer/DEVELOPER-AGENT.md) | Platform adapters backing desktop and dev tools |
| **Database Schema** | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) | `approved_applications`, `dev_workspaces`, `mcp_servers`, `audit_logs`, `app_settings` |

## 4. Component Responsibilities

### 4.1 `BaseTool` Contract & Registry Metadata

Every tool subclasses `BaseTool` and declares the fields from `LOW-LEVEL-DESIGN.md` §3.1 plus registry metadata:

| Field | Type | Rule |
| :--- | :--- | :--- |
| `name` | `str` | Dotted `<domain>.<action>`; each segment `snake_case` matching `^[a-z][a-z0-9_]*$`; globally unique |
| `description` | `str` | ≤ 300 chars; imperative, model-facing; must state side effects explicitly |
| `risk_tier` | `RiskTier` | `LOW` \| `MEDIUM` \| `HIGH` \| `CRITICAL` (stored lowercase in `audit_logs.risk_tier`) |
| `default_policy` | `PolicyAction` | `ALLOW` \| `ALLOW_IN_SCOPE` \| `REQUIRE_APPROVAL` \| `DENY` |
| `policy_id` | `str` | Governing `POL-xx` row in the Permission Matrix |
| `args_schema` | `type[BaseModel]` | Pydantic v2, `extra="forbid"`, `strict=True`, bounded strings/lists |
| `is_read_only` | `bool` | `True` only if the tool cannot mutate local or remote state; enables parallel scheduling |
| `produces_untrusted` | `bool` | `True` when output contains external/third-party content (sets `untrusted_taint`) |
| `timeout_seconds` | `float` | Default `30.0`; capped at `600.0` |
| `requires_capability` | `str \| None` | Platform capability key checked against `PlatformDesktopAdapter.capabilities()` |
| `dynamic_risk` | `Callable \| None` | Optional escalation hook (may only **raise** tier based on args, never lower it) |

### 4.2 Registration Lifecycle

1. **Static discovery** at backend startup: modules under `jarvis/ai/tools/builtin/` register via `@register_tool`.
2. **Startup validation** (fail-fast, backend refuses to start on violation):
   - Unique names; valid naming pattern; `policy_id` exists; `risk_tier` consistent with `policy_id` row.
   - `args_schema` has `extra="forbid"` and produces a JSON Schema under 8 KB.
   - No tool declares a `DENY`-policy category (`POL-03`, `POL-04`) as executable.
3. **Dynamic registration** (MCP only): tools discovered from enabled `mcp_servers` register as `mcp.<server_name>.<tool_name>` with `risk_tier = HIGH` until user-trusted (`PLUG-005`, `ADR-006`). See [MCP-ARCHITECTURE.md](MCP-ARCHITECTURE.md).
4. **Overrides:** Users may **tighten** a tool (raise tier, force approval, disable) in `SCR-034` / `SCR-080`; overrides persist in `app_settings` (`category='tool_policy'`). Loosening below the static tier is rejected except for MCP tools the user explicitly trusts (never below `MEDIUM`).

### 4.3 Built-In Tool Catalog

Wildcards used in [AGENT-REGISTRY.md](AGENT-REGISTRY.md) (`productivity.tasks_*`, `productivity.notes_*`, `docker.*`) are expanded below. `RO` = `is_read_only`; `UT` = `produces_untrusted`.

#### 4.3.1 Context, Memory & Knowledge

| Tool | Tier | Policy | RO | UT | Agents |
| :--- | :-: | :-: | :-: | :-: | :--- |
| `context.inspect_capabilities` | Low | `POL-01` | ✓ | | supervisor |
| `memory.search` | Low | `POL-01` | ✓ | | supervisor, conversation, research, memory |
| `memory.store_candidate` | Medium | `POL-01`¹ | | | memory |
| `memory.update_or_pin` | Medium | `POL-01`¹ | | | memory |
| `memory.delete` | High (bulk: Critical) | `POL-14` (bulk) | | | memory |
| `rag.query` | Low | `POL-01` | ✓ | ✓² | conversation, research |
| `rag.get_document_pages` | Low | `POL-02` | ✓ | ✓² | research |

¹ Local memory writes have no dedicated `POL` row; they inherit `Medium` / `Allow within approved scope` semantics. ² Indexed third-party documents (PDF, `intel`) are delimited as untrusted.

#### 4.3.2 Voice & Vision

| Tool | Tier | Policy | RO | UT | Agents |
| :--- | :-: | :-: | :-: | :-: | :--- |
| `voice.control` (start/stop/mute/speak) | Medium | `POL-05`³ | | | voice |
| `vision.capture_screen` | Medium | `POL-09` | ✓ | | vision |
| `vision.run_ocr` | Medium | `POL-09` | ✓ | ✓ | vision |
| `vision.inspect_ui_tree` | Medium | `POL-09` | ✓ | ✓ | vision |
| `vision.gui_click_type` | High | `POL-10` | | | vision |

³ Voice state changes are local, user-visible (`VOICE-015`), and blocked by Emergency Stop.

#### 4.3.3 Desktop & System

| Tool | Tier | Policy | RO | UT | Agents |
| :--- | :-: | :-: | :-: | :-: | :--- |
| `desktop.list_apps` | Low | `POL-01` | ✓ | | desktop |
| `desktop.get_displays` | Low | `POL-01` | ✓ | | desktop, vision |
| `desktop.launch_app` / `desktop.close_app` | Medium | `POL-05` | | | desktop |
| `desktop.manage_window` | Medium | `POL-05` | | | desktop |
| `desktop.set_volume` / `desktop.set_brightness` ⁷ | Medium | `POL-05` | | | desktop, voice |
| `desktop.clipboard_read` | Medium | `POL-05` | ✓ | ✓ | desktop |
| `desktop.clipboard_write` | Medium | `POL-05` | | | desktop |
| `desktop.gnome_setting` (allowlisted keys only) | Medium | `POL-05` | | | desktop |
| `desktop.notify` | Low | `POL-01` | | | desktop |
| `desktop.power_action` | Critical | `POL-08` | | | desktop |
| `system.get_metrics` / `system.list_processes` / `system.get_alerts` | Low | `POL-01` | ✓ | | system |
| `docker.list_containers` / `docker.inspect_logs` | Low | `POL-02` | ✓ | ✓ | system, developer |
| `docker.start_container` | Medium | `POL-06` | | | developer |
| `docker.restart_container` / `docker.stop_container` | High | `POL-07` | | | system, developer |
| `docker.prune` | High | `POL-07` | | | developer |

⁷ **Alias reconciliation:** [COMPUTER-CONTROL.md](../04-desktop/COMPUTER-CONTROL.md) §4.3 names the same platform bindings `desktop.audio_control` / `desktop.brightness_control`, `desktop.capture_screenshot`, and `desktop.gui_input`. The registry treats the agent-facing names in this catalog as canonical (`desktop.set_volume` / `desktop.set_brightness`, `vision.capture_screen`, `vision.gui_click_type`) and registers the `COMPUTER-CONTROL.md` names as deprecated aliases resolving to the same `BaseTool` class, tier, and policy.

#### 4.3.4 Files & Browser

| Tool | Tier | Policy | RO | UT | Agents |
| :--- | :-: | :-: | :-: | :-: | :--- |
| `file.search` / `file.read_metadata` | Low | `POL-02` | ✓ | | file |
| `file.read_text` (≤ 256 KB, approved roots) | Low | `POL-02` | ✓ | ✓ | file |
| `file.move_rename` / `file.archive` | Medium | `POL-02`/`POL-06` scope | | | file |
| `file.delete` (single) | High | `POL-07` | | | file |
| `file.delete` (recursive / > 50 items) | Critical (dynamic) | `POL-07` | | | file |
| `browser.open_url` | Medium | `POL-05` | | | browser |
| `browser.fetch_extract` | Low | `POL-01` | ✓ | ✓ | browser, research |
| `browser.automate_step` | High | `POL-10` | | ✓ | browser |

#### 4.3.5 Developer

| Tool | Tier | Policy | RO | UT | Agents |
| :--- | :-: | :-: | :-: | :-: | :--- |
| `dev.scan_repo` / `dev.read_file` / `dev.git_read` | Low | `POL-02` | ✓ | ✓⁴ | developer, verification |
| `dev.run_tests` / `dev.run_build` (`300s`) | Low | `POL-02` | ✓⁵ | ✓ | developer, verification |
| `dev.inspect_dependencies` | Low | `POL-02` | ✓ | | developer, tech_intel |
| `dev.inspect_sqlite_readonly` | Low | `POL-02` | ✓ | ✓ | developer |
| `dev.http_test_local` (`127.0.0.1`/`localhost` only) | Low | `POL-02` | ✓ | ✓ | developer |
| `dev.adapter_probe` | Low | `POL-01` | ✓ | | developer |
| `dev.write_patch` | Medium | `POL-06` | | | developer |
| `dev.git_commit_push` | High | `POL-07`⁶ | | | developer |
| `dev.run_command_template` (`DEV-014`) | High | `POL-07`⁶ | | ✓ | developer |

⁴ Repository content (READMEs, comments) may contain injection text. ⁵ Tests may write build artefacts inside the workspace; treated as read-only for scheduling but never parallelized with writes. ⁶ No dedicated Permission Matrix row exists for commits/pushes or command templates; they bind to the `High` / `Require approval` tier definition (§2 of the matrix).

#### 4.3.6 Productivity, Intelligence, Security & Workflow

| Tool | Tier | Policy | RO | UT | Agents |
| :--- | :-: | :-: | :-: | :-: | :--- |
| `productivity.tasks_list` / `productivity.notes_list` / `productivity.notes_read` | Low | `POL-01` | ✓ | | personal |
| `productivity.tasks_create` (alias `productivity.create_task`) / `tasks_update` / `tasks_complete` | Medium | `POL-06`¹ | | | personal, voice |
| `productivity.tasks_delete` / `productivity.notes_delete` | High | `POL-07` | | | personal |
| `productivity.notes_create` / `productivity.notes_update` | Medium | `POL-06`¹ | | | personal |
| `productivity.calendar_read` | Low | `POL-01` | ✓ | ✓ | personal |
| `productivity.focus_mode` | Medium | `POL-05` | | | personal |
| `productivity.email_triage` | Low | `POL-01` | ✓ | ✓ | personal |
| `productivity.email_send` | Critical | `POL-12` | | | personal |
| `intel.query_items` / `intel.compile_briefing` | Low | `POL-01` | ✓ | ✓ | tech_intel |
| `intel.sync_sources` | Low | `POL-01` | | ✓ | tech_intel |
| `security.get_posture` / `security.query_audit` / `security.scan_secrets` / `security.inspect_manifest` | Low | `POL-01` | ✓ | | security |
| `workflow.validate_dag` / `workflow.get_run_status` | Low | `POL-01` | ✓ | | workflow |
| `workflow.save_draft` | Medium | `POL-06`¹ | | | workflow |
| `workflow.trigger_run` | Medium → High (dynamic if DAG has `High+` step) | `POL-07` | | | workflow |

### 4.4 Agent Scoping Rules

- `AgentProfile.allowed_tools` is an explicit allowlist of tool names (wildcards resolved at startup, never at runtime).
- `AgentProfile.max_risk_tier` caps execution even for allowlisted tools (`AGENT-REGISTRY.md` §6).
- `POL-03` and `POL-04` categories have **no** registered tool and cannot be granted (`AGENT-REGISTRY.md` §7).

## 5. Data Flow

```mermaid
flowchart TB
    Boot["Backend Startup"] --> Disc["Discover @register_tool classes"]
    Disc --> Val{"Startup Validation\n(names, schema, POL binding)"}
    Val -- "Fail" --> Abort["Refuse start (ERR_SYS_INTERNAL, logged)"]
    Val -- "Pass" --> Reg[("ToolRegistry\n(in-memory, immutable core)")]
    MCP["MCPClientManager tools/list"] --> Ns["Namespace mcp.<server>.<tool>\nrisk=HIGH until trusted"]
    Ns --> Reg
    Ovr["app_settings (category=tool_policy)\nUser tighten-only overrides"] --> Reg
    Reg --> Export["ToolSchemaExporter\n(per AgentProfile scope)"]
    Reg --> Invoke["ToolRegistry.invoke()\n(TOOL-CALLING.md)"]
```

## 6. Error Handling

- **Duplicate or invalid registration:** Startup aborts with a precise log message identifying the offending module.
- **MCP name collision:** A second server exporting the same namespaced name is rejected; the first registration wins and the conflict is shown in `SCR-084`.
- **Override referencing unknown tool:** Ignored with an audit warning; the static definition remains in force.
- **Capability missing at runtime** (e.g. `desktop.manage_window` on GNOME Wayland): tool stays registered but returns `ERR_OS_CAPABILITY_UNSUPPORTED`; `context.inspect_capabilities` lets the supervisor avoid choosing it.

## 7. Security & Performance Considerations

- **Static policy, dynamic only upward.** `dynamic_risk` hooks may escalate (e.g. bulk delete → `Critical`) but can never downgrade (`SEC-015`).
- **Executable allowlist binding.** Subprocess-backed tools hold resolved absolute binary paths (`/usr/bin/git`, `/usr/bin/docker`, `/usr/bin/wpctl`) set at registration (`SEC-003`).
- **Immutable core.** The built-in registry is frozen after startup; only MCP entries are mutable and only via `MCPClientManager`.
- **Cheap lookups.** Registry is a dict keyed by name; schema JSON is pre-rendered and cached per `AgentProfile` for zero-cost export per turn.

## 8. Edge Cases

- **Tool renamed in a later release:** Old name kept as a deprecated alias for one minor version so saved workflows (`workflow_versions.dag_json`) continue to validate; `MigrationRunner` rewrites DAGs on upgrade.
- **Workflow referencing a disabled tool:** DAG validation fails at save time and at run start; the run is marked failed without partial execution.
- **User disables a tool an agent depends on:** Agent receives `ERR_SEC_POLICY_DENIED` and must explain the constraint.

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-AI-03`, `AC-SEC-02`, `AC-PLUG-01` in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Testing:** `TC-UNIT-01`, `TC-UNIT-03` in [UNIT-TEST-PLAN.md](../12-testing/UNIT-TEST-PLAN.md); registry startup-validation and tier-consistency tests; adversarial scope-escape tests in [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md) (`TEST-001`, `TEST-004`).

## 10. Related Documents

- [TOOL-CALLING.md](TOOL-CALLING.md) | [AGENT-REGISTRY.md](AGENT-REGISTRY.md) | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md) | [MCP-ARCHITECTURE.md](MCP-ARCHITECTURE.md) | [ADR-006-TOOL-PERMISSIONS.md](../15-decisions/ADR-006-TOOL-PERMISSIONS.md)
