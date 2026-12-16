# Agent Registry (17 Specialized Roles) — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the authoritative specification—responsibilities, inputs, outputs, scoped tools, permission/risk ceilings, and failure handling—for all **17 specialized agent roles** operating inside JARVIS AI's **shared single-process orchestration engine** (`SCR-032`, `AGENT-ARCHITECTURE.md`).

## 2. Scope

- **In Scope:** All 17 `AgentProfile` definitions (`apps/backend/src/jarvis/ai/agents/`), capability routing defaults, least-privilege tool scoping, risk-tier ceilings aligned with [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md), and role-specific failure policies.
- **Out of Scope:** Orchestrator state-graph internals ([AGENT-ARCHITECTURE.md](AGENT-ARCHITECTURE.md)) and Pydantic tool schemas ([TOOL-REGISTRY.md](TOOL-REGISTRY.md)).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Orchestration Engine** | [AGENT-ARCHITECTURE.md](AGENT-ARCHITECTURE.md) | Shared single-process StateGraph execution |
| **Permission Matrix** | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | `Low`/`Medium`/`High`/`Critical` risk tiers & `POL-01`..`POL-14` |
| **Tool Registry** | [TOOL-REGISTRY.md](TOOL-REGISTRY.md) | Exact scoped tool identifiers |
| **UI Screens** | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) | `SCR-031`–`SCR-035` |

## 4. Component Responsibilities & Single-Process Execution Model

> [!IMPORTANT]
> **Single-Process Architecture (`ADR-005`):** The 17 agents below are **logical `AgentProfile` definitions**, NOT 17 separate OS processes or 17 resident LLMs. A single `AgentOrchestrator` instance inside `apps/backend` loads only the active `AgentProfile` prompt + scoped tool schema subset per turn and shares the unified `ModelRouter` and `LLMProviderAdapter` pool.

### 4.1 Complete 17-Agent Registry Summary

| # | Agent ID | Primary Role | Default Capability | Risk Ceiling | Handoff / Direct? |
| :-: | :--- | :--- | :--- | :---: | :--- |
| 1 | `supervisor_agent` | Intent classification & delegation | `router` | `Low` (no direct mutating tools) | Entry coordinator |
| 2 | `planner_agent` | Multi-step task decomposition | `chat` | `Low` (read-only planning) | Invoked by Supervisor |
| 3 | `conversation_agent` | General Q&A, explanation, synthesis | `chat` | `Low` | Fast-path & fallback |
| 4 | `voice_agent` | Spoken intent & concise TTS replies | `router` / `chat` | `Medium` (delegates `High+`) | Voice Orb / PTT |
| 5 | `vision_agent` | Screenshot, OCR, UI element & error analysis | `vision` | `High` (GUI automation gated) | Vision / Debug |
| 6 | `desktop_agent` | App launch/close, window, audio, brightness, power | `router` / `chat` | `Critical` (power gated `POL-08`) | Desktop Control |
| 7 | `system_agent` | CPU/RAM/GPU/thermal telemetry & diagnostics | `chat` | `High` (service/container restart) | System Monitoring |
| 8 | `developer_agent` | Codebase analysis, patches, Git, tests, Docker | `coding` | `High` (commits/prune gated) | Developer Hub |
| 9 | `research_agent` | Multi-source synthesis & deep document Q&A | `chat` | `Low` | Research & Synthesis |
| 10 | `tech_intel_agent` | Tech news, GitHub trending, CVE triage, briefings | `chat` | `Low` | Tech Intelligence |
| 11 | `memory_agent` | 4-tier memory read/write/curate & preference lookup | `chat` | `Medium` (writes user memories) | Personal Memory |
| 12 | `personal_agent` | Calendar, tasks, reminders, notes, email drafts, focus | `chat` | `Critical` (outbound email `POL-12`) | Productivity |
| 13 | `file_agent` | Scoped file search, organization, archives | `chat` | `High` (file delete `POL-07`) | File Management |
| 14 | `browser_agent` | Permissioned URL open & Playwright inspection | `chat` | `High` (form submit / external) | Browser Automation |
| 15 | `security_agent` | Policy inspection, audit queries, secret/CVE checks | `chat` | `Low` (read-only; never lowers policy) | Security & Audit |
| 16 | `workflow_agent` | NL-to-DAG generation & automation run control | `coding` / `chat` | `High` (workflow creation/trigger) | Automation Engine |
| 17 | `verification_agent` | Output schema, diff, test, & claim verification | `coding` / `chat` | `Low` (read-only verification) | Post-execution gate |

---

### 4.2 Detailed Per-Agent Specifications (All 17 Agents)

#### 1. `supervisor_agent`
- **Responsibilities:** Primary ingress router (`conversations.agent_profile` default). Classifies user intent, detects multi-domain complexity, triggers fast-path vs. `planner_agent`, and synthesizes final multi-agent responses.
- **Inputs:** User turn text/transcript, active screen/workspace context, conversation summary.
- **Outputs:** Structured routing decision (`target_agent`, `needs_planner`, `reason`) or final synthesized user reply.
- **Scoped Tools:** `memory.search`, `context.inspect_capabilities` (read-only metadata only).
- **Permission / Risk Ceiling:** `Low` (`POL-01`). Cannot execute OS/file/network mutations directly.
- **Failure Handling:** On ambiguous intent, defaults to `conversation_agent` or asks one concise clarifying question; on specialist failure, reports exact failed step and remediation.

#### 2. `planner_agent`
- **Responsibilities:** Decomposes complex multi-step requests into a bounded structured DAG/sequence (`<= 6` steps) assigning concrete specialist agents and verification criteria.
- **Inputs:** Complex user goal, available `dev_workspaces`, active constraints.
- **Outputs:** JSON-schema-validated `ExecutionPlan` (`steps[]`, `dependencies[]`, `expected_risk_tiers[]`).
- **Scoped Tools:** None (pure reasoning + read-only context from `OrchestratorState`).
- **Permission / Risk Ceiling:** `Low` (`POL-01`).
- **Failure Handling:** If schema validation fails, retries up to 2 times; if plan exceeds `6` steps or detects conflicting constraints, returns a simplified step-1 proposal to user.

#### 3. `conversation_agent`
- **Responsibilities:** Handles general conversation, explanations, brainstorming, multilingual EN/HI/Hinglish Q&A (`AI-013`), and persona-styled replies (`AI-014`).
- **Inputs:** User prompt, rolling history, pinned memories, active personality preset.
- **Outputs:** Streamed Markdown response or structured UI card (`AI-011`).
- **Scoped Tools:** `memory.search`, `rag.query` (read-only).
- **Permission / Risk Ceiling:** `Low` (`POL-01`).
- **Failure Handling:** Falls back across `ModelRouter` chain on provider outage; never fabricates OS actions when lacking tools.

#### 4. `voice_agent`
- **Responsibilities:** Interprets voice transcripts from `Faster Whisper` (`VOICE-005`), routes quick spoken commands, and produces concise, TTS-friendly responses optimized for `Piper`/`Kokoro` speech synthesis (`VOICE-006`, `VOICE-014`).
- **Inputs:** Final STT transcript, detected language (`en`/`hi`/`hinglish`), voice session state.
- **Outputs:** Spoken response text (concise, free of raw Markdown tables/URLs) plus optional handoff to `desktop_agent` / `personal_agent`.
- **Scoped Tools:** `voice.control`, `desktop.set_volume`, `productivity.create_task` (capped at `Medium`; hands off `High`/`Critical` to GUI approval).
- **Permission / Risk Ceiling:** `Medium` (`POL-05`). Never silently approves `High`/`Critical` actions via voice alone without `SCR-090` modal confirmation.
- **Failure Handling:** On low STT confidence or noisy transcript, asks user to repeat cleanly; aborts TTS immediately on barge-in (`VOICE-008`).

#### 5. `vision_agent`
- **Responsibilities:** Executes Wayland XDG Desktop Portal / X11 screen captures, runs local `RapidOCR`/`Tesseract`, inspects AT-SPI UI trees, analyzes screenshots with local vision LLMs, performs visual error debugging (`VISION-006`) and UI parity comparison (`VISION-007`).
- **Inputs:** Capture mode (`fullscreen`/`window`/`region`/`upload`), user visual question, active window metadata.
- **Outputs:** Extracted OCR text, structured error trace, bounding coordinates, or annotated visual critique (`SCR-025`–`SCR-028`).
- **Scoped Tools:** `vision.capture_screen`, `vision.run_ocr`, `vision.inspect_ui_tree`, `vision.gui_click_type` (`High`, `POL-10`).
- **Permission / Risk Ceiling:** `High` (`POL-09`, `POL-10`). Strictly blocked if active app matches `is_vision_excluded` (`VISION-010`).
- **Failure Handling:** On `ERR_OS_PORTAL_DENIED` or `ERR_SEC_APP_EXCLUDED`, halts capture immediately and informs user; hands terminal/IDE trace errors to `developer_agent`.

#### 6. `desktop_agent`
- **Responsibilities:** Launches/closes allowlisted `.desktop` apps (`DESKTOP-001`), manages windows/workspaces (`DESKTOP-002`), adjusts volume/brightness (`DESKTOP-004`), reads/writes clipboard (`DESKTOP-005`), sends D-Bus notifications (`DESKTOP-007`), and triggers gated power actions (`DESKTOP-011`).
- **Inputs:** Desktop action intent, target app/window/setting parameters.
- **Outputs:** Execution status, updated window/app metadata, or `Critical` approval request for power operations.
- **Scoped Tools:** `desktop.launch_app`, `desktop.close_app`, `desktop.manage_window`, `desktop.set_volume`, `desktop.set_brightness`, `desktop.clipboard_read`, `desktop.clipboard_write`, `desktop.notify`, `desktop.power_action` (`Critical`, `POL-08`).
- **Permission / Risk Ceiling:** `Critical` (strictly via `POL-08` explicit modal for power; `Medium` `POL-05` for allowlisted apps).
- **Failure Handling:** Rejects unapproved apps (`approved_applications`) with suggestion to approve in `SCR-080`; degrades gracefully on Wayland compositor capability gaps (`ERR_OS_CAPABILITY_UNSUPPORTED`).

#### 7. `system_agent`
- **Responsibilities:** Queries live & historical CPU, RAM, GPU, thermal, disk, network, battery, process, `systemd`, and Docker telemetry (`SYSTEM-001`–`SYSTEM-007`), and proposes/executes approved service/container remediation (`SYSTEM-008`).
- **Inputs:** Metric timeframe, alert ID, process/service filter.
- **Outputs:** Telemetry summaries, root-cause anomaly diagnostics, and optional remediation requests (`SCR-053`–`SCR-058`).
- **Scoped Tools:** `system.get_metrics`, `system.list_processes`, `system.get_alerts`, `docker.list_containers`, `docker.restart_container` (`High`).
- **Permission / Risk Ceiling:** `High` (`POL-07` / `SEC-005` for restarts; `Low` `POL-01` for all read-only telemetry).
- **Failure Handling:** Falls back cleanly when NVIDIA NVML/GPU or VM thermal sensors are unavailable (`N/A` reported honestly without failing query).

#### 8. `developer_agent`
- **Responsibilities:** Analyzes approved repositories (`DEV-001`), drafts/reviews diffs (`DEV-002`), correlates stack traces (`DEV-003`), manages Git (`DEV-004`), runs tests/builds (`DEV-005`, `DEV-006`), audits dependencies (`DEV-007`), inspects SQLite/local APIs (`DEV-008`), manages Docker (`DEV-009`), and invokes `DevToolAdapter` bridges (`DEV-012`–`DEV-014`).
- **Inputs:** Approved `workspace_id`, file paths, error logs, user coding task.
- **Outputs:** Code analysis, unified diff previews, test/build results, Git/Docker action proposals (`SCR-044`–`SCR-052`).
- **Scoped Tools:** `dev.scan_repo`, `dev.read_file`, `dev.write_patch` (`Medium`, `POL-06`), `dev.git_read`, `dev.git_commit_push` (`High`), `dev.run_tests`, `dev.run_build`, `dev.inspect_sqlite_readonly`, `dev.http_test_local`, `docker.*`, `dev.adapter_probe`.
- **Permission / Risk Ceiling:** `High` (`POL-06`, `POL-07`; raw shell `POL-04` permanently `Deny`).
- **Failure Handling:** Enforces `PathGuard` (`SEC-004`); on failing tests/builds, passes parsed compiler/assertion output to `verification_agent` or proposes targeted patch fix.

#### 9. `research_agent`
- **Responsibilities:** Performs deep multi-document synthesis, cross-file comparison, and cited Q&A across `knowledge_documents`, PDFs, and notes (`PROD-005`, `MEMORY-009`).
- **Inputs:** Research query, optional document/workspace scope filters.
- **Outputs:** Grounded synthesis with explicit source paths, chunk citations, and page numbers.
- **Scoped Tools:** `rag.query`, `rag.get_document_pages`, `memory.search`.
- **Permission / Risk Ceiling:** `Low` (`POL-01`). Strictly read-only.
- **Failure Handling:** Explicitly states gaps when RAG returns low-confidence or zero matching chunks rather than hallucinating citations.

#### 10. `tech_intel_agent`
- **Responsibilities:** Summarizes curated tech feeds, trending GitHub repos, and CVE advisories (`NEWS-001`–`NEWS-010`), cross-checks CVEs against local workspace manifests (`SCR-067`), and compiles Daily Tech Briefings.
- **Inputs:** Topic/severity filters, sync trigger, user tech stack preferences.
- **Outputs:** Attributed summaries preserving original URLs and timestamps (`NEWS-010`), briefing Markdown (`intel_briefings`).
- **Scoped Tools:** `intel.query_items`, `intel.sync_sources`, `intel.compile_briefing`, `dev.inspect_dependencies` (read-only).
- **Permission / Risk Ceiling:** `Low` (`POL-01`). Treats all feed content as untrusted (`SEC-007`).
- **Failure Handling:** Respects circuit breakers and HTTP `429` cooldowns by falling back to cached `intel_items` with stale-data timestamp notice.

#### 11. `memory_agent`
- **Responsibilities:** Manages 4-tier Personal Memory (`working`, `episodic`, `semantic`, `procedural`), retrieves contextually relevant facts, extracts post-turn candidate memories with confidence scores (`MEMORY-010`), and enforces exclusion/retention policies (`MEMORY-012`).
- **Inputs:** Turn conversation messages, query text, user memory edit/pin/delete intent.
- **Outputs:** Ranked retrieved memories, candidate memory proposals for `SCR-062`, retention audit summaries.
- **Scoped Tools:** `memory.search`, `memory.store_candidate`, `memory.update_or_pin`, `memory.delete` (`High`/`Critical` bulk wipe gated via `POL-14`).
- **Permission / Risk Ceiling:** `Medium` (individual memory writes), `Critical` (`POL-14` for policy/bulk purge).
- **Failure Handling:** Automatically rejects memories matching sensitive exclusion patterns (API keys, SSH keys, SSNs) before embedding or storage.

#### 12. `personal_agent`
- **Responsibilities:** Manages local tasks/reminders (`PROD-003`), Markdown notes (`PROD-004`), calendar/agenda (`PROD-001`), Daily Briefings (`PROD-006`), Focus Mode routines (`PROD-007`), and optional email triage/drafting (`PROD-002`).
- **Inputs:** Schedule/task/note/email context and user productivity request.
- **Outputs:** Task/note CRUD results, briefing digests, Focus Mode triggers, or approval-gated email send payloads (`SCR-071`–`SCR-076`).
- **Scoped Tools:** `productivity.tasks_*`, `productivity.notes_*`, `productivity.calendar_read`, `productivity.focus_mode`, `productivity.email_triage`, `productivity.email_send` (`Critical`, `POL-12`).
- **Permission / Risk Ceiling:** `Critical` (strictly for outbound email `POL-12`; `Low`/`Medium` for local tasks/notes).
- **Failure Handling:** Marks email body HTML as untrusted (`SEC-007`, plain-text sanitized); never dispatches outbound mail if approval is rejected or expires.

#### 13. `file_agent`
- **Responsibilities:** Searches, inspects, tags, moves, renames, archives, and cleans up files strictly inside approved filesystem roots (`DESKTOP-008`, `SEC-004`).
- **Inputs:** Root-scoped directory/glob query, move/rename/archive/delete operation.
- **Outputs:** File listings, archive reports, or `High` deletion approval requests (`POL-07`).
- **Scoped Tools:** `file.search`, `file.read_metadata`, `file.move_rename` (`Medium`), `file.archive` (`Medium`), `file.delete` (`High`, `POL-07`).
- **Permission / Risk Ceiling:** `High` (`POL-07`; `POL-03` hard `Deny` outside approved roots).
- **Failure Handling:** `PathGuard` rejects traversal (`..`) or escaping symlinks with `ERR_SEC_PATH_OUTSIDE_ROOT`; reports exact blocked path without leaking restricted directory contents.

#### 14. `browser_agent`
- **Responsibilities:** Opens approved URLs and performs permissioned Playwright web inspection/automation (`DESKTOP-003`) while isolating retrieved web DOM/text against prompt injection (`SEC-007`).
- **Inputs:** Target URL (`https://` / `http://localhost`), extraction or navigation goal.
- **Outputs:** Sanitized `<untrusted_context>` page text/metadata or Playwright action trace.
- **Scoped Tools:** `browser.open_url` (`Medium`), `browser.fetch_extract` (`Low` read-only with untrusted taint), `browser.automate_step` (`High`, `POL-10`).
- **Permission / Risk Ceiling:** `High` (interactive DOM click/form submit gated). Blocks `file://` local exfiltration URLs.
- **Failure Handling:** Enforces strict page load timeouts (`30s`), closes headless browser context on cancellation, and propagates `untrusted_taint=True`.

#### 15. `security_agent`
- **Responsibilities:** Evaluates security posture, inspects `audit_logs` (`SEC-012`), reviews `approval_requests`, checks plugin/MCP permission manifests (`PLUG-001`), and scans local files/diffs for leaked secrets (`DEV-010`).
- **Inputs:** Audit filter criteria, diff/manifest payload, security posture query.
- **Outputs:** Security findings, redacted audit summaries, manifest risk breakdown (`SCR-077`–`SCR-081`).
- **Scoped Tools:** `security.get_posture`, `security.query_audit`, `security.scan_secrets`, `security.inspect_manifest` (read-only).
- **Permission / Risk Ceiling:** `Low` (`POL-01`). **Invariant:** Cannot weaken policies, approve its own requests, or disable Emergency Stop.
- **Failure Handling:** Fail-closed on corrupt/unparseable plugin manifests (`ERR_VAL_INVALID_INPUT`), recommending rejection.

#### 16. `workflow_agent`
- **Responsibilities:** Translates natural language descriptions into validated Automation DAG schemas (`AUTO-001`, `SCR-039`), inspects run logs (`AUTO-009`), and triggers or cancels saved workflows (`AUTO-005`, `AUTO-010`).
- **Inputs:** Natural language automation goal, `workflow_id`, run parameters/idempotency key.
- **Outputs:** Drafted `workflow_versions.dag_json` preview (never auto-activated without save), run status summaries (`SCR-037`–`SCR-043`).
- **Scoped Tools:** `workflow.validate_dag`, `workflow.save_draft` (`Medium`), `workflow.trigger_run` (`High` if DAG contains `High+` steps), `workflow.get_run_status`.
- **Permission / Risk Ceiling:** `High` (DAGs with `ApprovalStep` nodes still pause at runtime via `AUTO-006`).
- **Failure Handling:** Rejects cyclic graphs or invalid node schemas before persistence; enforces idempotency keys on retries.

#### 17. `verification_agent`
- **Responsibilities:** Executes deterministic and model-assisted post-checks on code patches, structured JSON outputs, tool side effects, and RAG citations before final user delivery.
- **Inputs:** Proposed final output, executed tool results, modified file diffs, test outputs.
- **Outputs:** Structured `VerificationResult` (`passed: bool`, `issues: list[str]`, `recommended_fix: str`).
- **Scoped Tools:** `dev.read_file`, `dev.git_read`, `dev.run_tests` (read-only verification / test execution only).
- **Permission / Risk Ceiling:** `Low` (`POL-01`/`POL-02`). Cannot write code or mutate state.
- **Failure Handling:** Flags unverified claims, failing test assertions, or schema violations back to the specialist (up to `max_verification_retries = 2`) or appends an explicit caveat to the user.

## 5. Data Flow

```mermaid
flowchart TB
    Sup["1. supervisor_agent"] --> Plan["2. planner_agent"]
    Sup --> Conv["3. conversation_agent"]
    Sup --> Mod["Modalities:\n4. voice_agent | 5. vision_agent"]
    Sup --> OS["OS & Files:\n6. desktop_agent | 7. system_agent | 13. file_agent | 14. browser_agent"]
    Sup --> Dev["Engineering & Auto:\n8. developer_agent | 16. workflow_agent"]
    Sup --> Know["Knowledge & Life:\n9. research_agent | 10. tech_intel_agent | 11. memory_agent | 12. personal_agent"]
    Sup --> Gov["Governance:\n15. security_agent"]
    Dev & OS & Know --> Ver["17. verification_agent"]
    Ver --> Sup
```

## 6. Error Handling

- **Tool Out-of-Scope Attempt:** If an LLM hallucinates a tool outside its `AgentProfile.allowed_tools`, `ToolRegistry` rejects the call with `ERR_SEC_POLICY_DENIED` and logs an audit warning without executing.
- **Ceiling Violation:** Even if a tool exists in `ToolRegistry`, an agent's configured `max_risk_tier` (tightenable in `SCR-034`) blocks escalation and forces handoff or explicit user approval.

## 7. Security & Performance Considerations

- **Immutable Hard-Coded Security Invariants:** Neither `SCR-034` configuration nor prompt instructions can grant `POL-03` (outside FS root) or `POL-04` (raw shell) to any of the 17 agents.
- **Schema Token Efficiency:** Passing only the 3–10 scoped tools of the active `AgentProfile` (rather than all 50+ tools) dramatically reduces prompt token overhead and improves local 7B–14B tool-calling accuracy (`ADR-004`).

## 8. Edge Cases

- **Voice Request Requiring Critical Action:** `voice_agent` hands off to `desktop_agent` / `personal_agent`, which suspends execution at `ApprovalEngine` (`SCR-090`) rather than completing blindly over audio.
- **Multi-Workspace Developer Task:** `developer_agent` requires explicit `workspace_id` resolution when multiple `dev_workspaces` exist so patches never hit the wrong repository.

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-AI-01`–`AC-AI-03`, `AC-DEV-01`–`AC-DEV-02`, `AC-VISION-01`–`AC-VISION-02` in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **UI & Traceability:** Verified in `SCR-031`–`SCR-035` ([SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md)) and `TEST-004` / `TEST-005` ([NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md)).

## 10. Related Documents

- [AGENT-ARCHITECTURE.md](AGENT-ARCHITECTURE.md) | [TOOL-REGISTRY.md](TOOL-REGISTRY.md) | [MODEL-ROUTING.md](MODEL-ROUTING.md) | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md)
