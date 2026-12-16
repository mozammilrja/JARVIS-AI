# Phase 7 — Developer Intelligence & MCP Client — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)  
**Phase ID:** `PHASE-07` | **Nominal Duration:** 5 weeks | **Task Effort:** 40 engineer-days | **Exit Gate:** `GATE-P07`

---

## 1. Objective

Deliver the Developer Agent and provider-independent `DevToolAdapter` layer (Git, GitHub, Docker, tests, builds, external AI coding tools) together with the MCP client that imports namespaced, risk-classified tools into `ToolRegistry`.

### 1.1 Goals

1. Repository intelligence, code review/generation with diff previews, debugging, tests and builds (`DEV-001`–`DEV-006`).
2. Dependency, API/DB inspection, Docker and static analysis (`DEV-007`–`DEV-011`).
3. Adapter framework and adapters with honest capability detection (`DEV-012`–`DEV-014`).
4. MCP client and tool import (`PLUG-004`, `PLUG-005`).

## 2. Scope

### 2.1 In Scope

- `developer` and `plugins` (MCP client part) backend domains; screens `SCR-044`–`SCR-052`, MCP section of `SCR-084`.
- Re-run of `POC-07` CLI probes against current tool versions.

### 2.2 Out of Scope

- Assuming undocumented IPC of Claude Code, Codex, Cursor or Antigravity (`Unverified / Do Not Assume` in [05-developer](../05-developer/DEVELOPER-AGENT.md)).
- Plugin registry/lifecycle (`PLUG-001`–`PLUG-003`, Phase 8).

## 3. Dependencies & Entry Criteria

| Dependency | Required State | Reference |
| :--- | :--- | :--- |
| **Phase 5 gate** | Project knowledge profiles (`MEMORY-007`) | [PHASE-05-MEMORY-RAG.md](PHASE-05-MEMORY-RAG.md) |
| **Phase 4 gate** | Process/Docker metrics (`SYSTEM-004`) | [PHASE-04-DESKTOP-SYSTEM.md](PHASE-04-DESKTOP-SYSTEM.md) |
| **MCP spec** | Transports, namespacing | [MCP-ARCHITECTURE.md](../03-ai/MCP-ARCHITECTURE.md) |

## 4. Requirements Covered

Requirements whose target phase is **Phase 7** in the requirement catalogs (16 total). Requirements from other phases touched by a task are listed in §4.2.

### 4.1 Owned Requirements

| Requirement | Description | Priority | Tasks |
| :--- | :--- | :---: | :--- |
| `DEV-001` | Index and analyze local repositories (tree structure, language breakdown, dependency graph, symbol map). | P0 | `P07-T002`, `P07-T017` |
| `DEV-002` | Generate, explain, and review code changes with explicit diff previews prior to writing files. | P0 | `P07-T004` |
| `DEV-003` | Assist root-cause debugging by correlating stack traces, logs, recent commits, and source files. | P0 | `P07-T005` |
| `DEV-004` | Integrate with Git (`status`, `diff`, `log`, branch creation/switch, commit drafting with approval). | P0 | `P07-T003` |
| `DEV-005` | Generate unit/integration tests and execute approved project test runners (`pytest`, `vitest`, `cargo test`) with parsed output. | P0 | `P07-T006` |
| `DEV-006` | Execute and monitor local build pipelines with streaming stdout/stderr and error extraction. | P1 | `P07-T007` |
| `DEV-007` | Inspect package manifests (`package.json`, `pyproject.toml`, `Cargo.toml`) for outdated or vulnerable dependencies. | P1 | `P07-T008` |
| `DEV-008` | Support local HTTP API endpoint testing and read-only SQLite/local database schema inspection. | P1 | `P07-T009` |
| `DEV-009` | Monitor and manage local Docker containers, images, logs, and Compose stacks via Docker Engine socket/CLI with risk-tiered approvals. | P0 | `P07-T010` |
| `DEV-010` | Perform static code security/quality analysis (secrets scan, Ruff/ESLint integration) and performance hotspot guidance. | P1 | `P07-T011` |
| `DEV-011` | Generate architecture summaries and technical documentation synchronized with repository structure. | P2 | `P07-T012` |
| `DEV-012` | Implement a provider-independent `DevToolAdapter` interface with runtime capability detection (`detect_capabilities`). | P0 | `P07-T001` |
| `DEV-013` | Provide documented adapters for Claude Code, Cursor, Codex CLI, Antigravity, and VS Code with explicit fallbacks when no official automation API exists. | P1 | `P07-T013`, `P07-T017` |
| `DEV-014` | Provide safe adapters for Git, GitHub (`gh`/API), Docker, Postman (collection/CLI `newman`), and interactive/captured Terminal sessions. | P0 | `P07-T014` |
| `PLUG-004` | Implement an MCP (Model Context Protocol) client supporting `stdio` and local `SSE/Streamable HTTP` servers. | P0 | `P07-T015`, `P07-T017` |
| `PLUG-005` | Discover, validate JSON schemas, and namespace-prefix MCP tools into `ToolRegistry` with risk classification. | P0 | `P07-T016` |

### 4.2 Cross-Phase Requirements Touched

None.

## 5. Task Breakdown

Estimates are ideal engineer-days (`d`) for one engineer and exclude review latency. All statuses start at `NOT_STARTED`; live status is maintained only in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md).

| Task ID | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `P07-T001` | `DevToolAdapter` interface + `detect_capabilities()` (uses an internal adapter manifest until `PLUG-001` lands in Phase 8) | `developer` | `DEV-012` | P0 | 2 d |
| `P07-T002` | Repository indexer: tree, language breakdown, dependency graph, symbol map | `developer` | `DEV-001` | P0 | 3 d |
| `P07-T003` | Git integration: status/diff/log, branch create/switch, commit drafting with approval | `developer` | `DEV-004` | P0 | 2 d |
| `P07-T004` | Code generation/explanation/review with mandatory diff preview before writes (`POL-06`) | `developer` | `DEV-002` | P0 | 3 d |
| `P07-T005` | Root-cause debugging assistant correlating traces, logs, commits, sources | `developer` | `DEV-003` | P0 | 2 d |
| `P07-T006` | Test generation and approved test-runner execution (`pytest`, `vitest`, `cargo test`) with parsed results | `developer` | `DEV-005` | P0 | 2 d |
| `P07-T007` | Build pipeline execution with streamed output and error extraction | `developer` | `DEV-006` | P1 | 2 d |
| `P07-T008` | Manifest inspection for outdated/vulnerable dependencies | `developer` | `DEV-007` | P1 | 1.5 d |
| `P07-T009` | Local HTTP API tester and read-only SQLite schema explorer | `developer` | `DEV-008` | P1 | 2 d |
| `P07-T010` | Docker containers/images/logs/Compose with risk-tiered approvals | `developer` | `DEV-009` | P0 | 2 d |
| `P07-T011` | Static security/quality analysis (secret scan, Ruff/ESLint) and hotspot guidance | `developer` | `DEV-010` | P1 | 2 d |
| `P07-T012` | Architecture summary and documentation generation | `developer` | `DEV-011` | P2 | 1.5 d |
| `P07-T013` | External AI tool adapters: Claude Code, Cursor, Codex CLI, Antigravity, VS Code (CLI/MCP/fallback modes) | `developer` | `DEV-013` | P1 | 3 d |
| `P07-T014` | Safe adapters: Git, GitHub (`gh`/API), Docker, Postman/`newman`, Terminal sessions | `developer` | `DEV-014` | P0 | 3 d |
| `P07-T015` | MCP client: `stdio` and local SSE/Streamable HTTP transports, lifecycle, timeouts | `plugins` | `PLUG-004` | P0 | 3 d |
| `P07-T016` | MCP tool discovery, schema validation, namespace prefixing, risk classification, untrusted-output handling | `plugins` | `PLUG-005` | P0 | 2 d |
| `P07-T017` | Developer UI `SCR-044`–`SCR-052` and MCP settings in `SCR-084` | `frontend` | `DEV-001`, `DEV-013`, `PLUG-004` | P0 | 4 d |

## 6. Deliverables

1. Developer Agent with adapter capability report (`SCR-052`).
2. MCP client importing tools safely into `ToolRegistry`.
3. Updated adapter capability matrix from re-run probes.

## 7. Acceptance & Exit Gate (`GATE-P07`)

The phase exits only when **every** check below is satisfied and evidenced (CI run link, benchmark log, or signed checklist). Statuses follow the Definition of Done in [CLAUDE.md](../../CLAUDE.md) §8.

| Check | Criterion |
| :--- | :--- |
| `G07-01` | `AC-DEV-01`, `AC-DEV-02` and `AC-PLUG-01` pass. |
| `G07-02` | No adapter executes a capability not confirmed by `detect_capabilities()`. |
| `G07-03` | All write/exec developer actions follow `POL-02`, `POL-06`, `POL-07` approvals in tests. |
| `G07-04` | All Phase 7 tasks `VERIFIED` in the tracker. |

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| Third-party CLI flags change | Adapter breakage | Probe `--help` at runtime, downgrade to `fallback_only` |
| MCP servers return injection payloads | Privilege escalation | `SEC-007` quarantine, namespaced tools default `High` until classified |
| `DEV-012` declared dependency on Phase 8 `PLUG-001` | Ordering conflict | Internal manifest now; migrate to plugin registry in Phase 8 (task `P08-T013`) |

## 9. Related Documents

- [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) | [TASK-BACKLOG.md](TASK-BACKLOG.md) | [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) | Previous: [PHASE-06-VISION.md](PHASE-06-VISION.md) | Next: [PHASE-08-AUTOMATION-PLUGINS.md](PHASE-08-AUTOMATION-PLUGINS.md)
- [DEVELOPER-AGENT.md](../05-developer/DEVELOPER-AGENT.md) | [GIT-INTEGRATION.md](../05-developer/GIT-INTEGRATION.md) | [DOCKER-INTEGRATION.md](../05-developer/DOCKER-INTEGRATION.md) | [PROJECT-INTELLIGENCE.md](../05-developer/PROJECT-INTELLIGENCE.md) | [MCP-ARCHITECTURE.md](../03-ai/MCP-ARCHITECTURE.md) | [TOOL-REGISTRY.md](../03-ai/TOOL-REGISTRY.md)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
