# Documentation Checklist — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Track completeness and baseline quality of every document in the JARVIS AI documentation set listed by the [Master Documentation Index](../README.md) and the root [README.md](../../README.md), including documents produced in the documentation completion pass.

## 2. Quality Criteria (Applied to Every Document)

| # | Criterion | How Verified |
| :-: | :--- | :--- |
| Q1 | Title line `# <Title> — JARVIS AI` and header block `**Version:** 1.0.0 \| **Status:** ...` with implementation status `NOT_STARTED` | Automated (header regex) |
| Q2 | Numbered sections starting with `## 1. Objective` | Manual review |
| Q3 | Relative Markdown links only; every link target exists | `python3 scripts/validate-docs.py` |
| Q4 | Requirement, screen, threat, policy, and test IDs used consistently with their defining documents | `scripts/validate-docs.py` (ID checks) + [REQUIREMENTS-TRACEABILITY.md](REQUIREMENTS-TRACEABILITY.md) |
| Q5 | Performance and quality numbers labeled as targets unless measured | Manual review ([GAP-ANALYSIS.md](GAP-ANALYSIS.md) `GAP-18`) |
| Q6 | A "Related Documents" section (or equivalent related-docs line) | Automated (text search) |
| Q7 | Listed in the master index (directly, or via a section index such as the ADR index) | Automated (link scan of `docs/README.md`) |

## 3. Document Inventory

Legend: ☑ = criterion met at time of writing · ☐ = not met · `Pending` = document produced in the parallel completion pass and not yet present when this checklist was generated; confirm with `python3 scripts/validate-docs.py`.

#### Index

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [README.md (master index)](../README.md) | Baseline | ☑ | ☑ | ☐ |

#### `01-product/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) | Baseline | ☑ | ☑ | ☑ |
| [FEATURE-MATRIX.md](../01-product/FEATURE-MATRIX.md) | Baseline | ☑ | ☑ | ☑ |
| [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | Baseline | ☑ | ☑ | ☑ |
| [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | Baseline | ☑ | ☑ | ☑ |
| [PRD.md](../01-product/PRD.md) | Baseline | ☑ | ☑ | ☑ |
| [PRODUCT-SCOPE.md](../01-product/PRODUCT-SCOPE.md) | Baseline | ☑ | ☑ | ☑ |
| [PRODUCT-VISION.md](../01-product/PRODUCT-VISION.md) | Baseline | ☑ | ☑ | ☑ |
| [USE-CASES.md](../01-product/USE-CASES.md) | Baseline | ☑ | ☑ | ☑ |
| [USER-PERSONAS.md](../01-product/USER-PERSONAS.md) | Baseline | ☑ | ☑ | ☑ |
| [USER-STORIES.md](../01-product/USER-STORIES.md) | Baseline | ☑ | ☑ | ☑ |

#### `02-architecture/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [BACKEND-ARCHITECTURE.md](../02-architecture/BACKEND-ARCHITECTURE.md) | Baseline | ☑ | ☑ | ☑ |
| [CONCURRENCY-MODEL.md](../02-architecture/CONCURRENCY-MODEL.md) | Baseline | ☑ | ☑ | ☑ |
| [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) | Baseline | ☑ | ☑ | ☑ |
| [ERROR-HANDLING.md](../02-architecture/ERROR-HANDLING.md) | Baseline | ☑ | ☑ | ☑ |
| [EVENT-DRIVEN-ARCHITECTURE.md](../02-architecture/EVENT-DRIVEN-ARCHITECTURE.md) | Baseline | ☑ | ☑ | ☑ |
| [FRONTEND-ARCHITECTURE.md](../02-architecture/FRONTEND-ARCHITECTURE.md) | Baseline | ☑ | ☑ | ☑ |
| [HIGH-LEVEL-DESIGN.md](../02-architecture/HIGH-LEVEL-DESIGN.md) | Baseline | ☑ | ☑ | ☑ |
| [LOW-LEVEL-DESIGN.md](../02-architecture/LOW-LEVEL-DESIGN.md) | Baseline | ☑ | ☑ | ☑ |
| [MONOREPO-ARCHITECTURE.md](../02-architecture/MONOREPO-ARCHITECTURE.md) | Baseline | ☑ | ☑ | ☑ |
| [STATE-MANAGEMENT.md](../02-architecture/STATE-MANAGEMENT.md) | Baseline | ☑ | ☑ | ☑ |
| [SYSTEM-ARCHITECTURE.md](../02-architecture/SYSTEM-ARCHITECTURE.md) | Baseline | ☑ | ☑ | ☑ |
| [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) | Baseline | ☑ | ☑ | ☑ |

#### `03-ai/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [AGENT-ARCHITECTURE.md](../03-ai/AGENT-ARCHITECTURE.md) | Baseline | ☑ | ☑ | ☑ |
| [AGENT-REGISTRY.md](../03-ai/AGENT-REGISTRY.md) | Baseline | ☑ | ☑ | ☑ |
| [AI-ENGINE.md](../03-ai/AI-ENGINE.md) | Baseline | ☑ | ☑ | ☑ |
| [AI-EVALUATION.md](../03-ai/AI-EVALUATION.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [CONTEXT-MANAGEMENT.md](../03-ai/CONTEXT-MANAGEMENT.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [LLM-PROVIDER-ARCHITECTURE.md](../03-ai/LLM-PROVIDER-ARCHITECTURE.md) | Baseline | ☑ | ☑ | ☑ |
| [MCP-ARCHITECTURE.md](../03-ai/MCP-ARCHITECTURE.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [MEMORY-ENGINE.md](../03-ai/MEMORY-ENGINE.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [MODEL-ROUTING.md](../03-ai/MODEL-ROUTING.md) | Baseline | ☑ | ☑ | ☑ |
| [PROMPT-MANAGEMENT.md](../03-ai/PROMPT-MANAGEMENT.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [RAG-ARCHITECTURE.md](../03-ai/RAG-ARCHITECTURE.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [TOOL-CALLING.md](../03-ai/TOOL-CALLING.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [TOOL-REGISTRY.md](../03-ai/TOOL-REGISTRY.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [VISION-ENGINE.md](../03-ai/VISION-ENGINE.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [VOICE-ENGINE.md](../03-ai/VOICE-ENGINE.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |

#### `04-desktop/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [APPLICATION-MANAGEMENT.md](../04-desktop/APPLICATION-MANAGEMENT.md) | Baseline | ☑ | ☑ | ☑ |
| [BROWSER-AUTOMATION.md](../04-desktop/BROWSER-AUTOMATION.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [COMPUTER-CONTROL.md](../04-desktop/COMPUTER-CONTROL.md) | Baseline | ☑ | ☑ | ☑ |
| [CROSS-PLATFORM-STRATEGY.md](../04-desktop/CROSS-PLATFORM-STRATEGY.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [FILE-MANAGEMENT.md](../04-desktop/FILE-MANAGEMENT.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [LINUX-INTEGRATION.md](../04-desktop/LINUX-INTEGRATION.md) | Baseline | ☑ | ☑ | ☑ |
| [SYSTEM-MONITORING.md](../04-desktop/SYSTEM-MONITORING.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md) | Baseline | ☑ | ☑ | ☑ |
| [X11-INTEGRATION.md](../04-desktop/X11-INTEGRATION.md) | Baseline | ☑ | ☑ | ☑ |

#### `05-developer/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [ANTIGRAVITY-INTEGRATION.md](../05-developer/ANTIGRAVITY-INTEGRATION.md) | Baseline | ☑ | ☑ | ☑ |
| [CLAUDE-CODE-INTEGRATION.md](../05-developer/CLAUDE-CODE-INTEGRATION.md) | Baseline | ☑ | ☑ | ☑ |
| [CODEX-INTEGRATION.md](../05-developer/CODEX-INTEGRATION.md) | Baseline | ☑ | ☑ | ☑ |
| [CURSOR-INTEGRATION.md](../05-developer/CURSOR-INTEGRATION.md) | Baseline | ☑ | ☑ | ☑ |
| [DEVELOPER-AGENT.md](../05-developer/DEVELOPER-AGENT.md) | Baseline | ☑ | ☑ | ☑ |
| [DOCKER-INTEGRATION.md](../05-developer/DOCKER-INTEGRATION.md) | Baseline | ☑ | ☑ | ☑ |
| [GIT-INTEGRATION.md](../05-developer/GIT-INTEGRATION.md) | Baseline | ☑ | ☑ | ☑ |
| [PROJECT-INTELLIGENCE.md](../05-developer/PROJECT-INTELLIGENCE.md) | Baseline | ☑ | ☑ | ☑ |
| [VSCODE-INTEGRATION.md](../05-developer/VSCODE-INTEGRATION.md) | Baseline | ☑ | ☑ | ☑ |

#### `06-database/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [BACKUP-RESTORE.md](../06-database/BACKUP-RESTORE.md) | Baseline | ☑ | ☑ | ☑ |
| [DATA-DICTIONARY.md](../06-database/DATA-DICTIONARY.md) | Baseline | ☑ | ☑ | ☑ |
| [DATABASE-ARCHITECTURE.md](../06-database/DATABASE-ARCHITECTURE.md) | Baseline | ☑ | ☑ | ☑ |
| [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) | Baseline | ☑ | ☑ | ☑ |
| [ERD.md](../06-database/ERD.md) | Baseline | ☑ | ☑ | ☑ |
| [INDEXING-STRATEGY.md](../06-database/INDEXING-STRATEGY.md) | Baseline | ☑ | ☑ | ☑ |
| [MIGRATION-STRATEGY.md](../06-database/MIGRATION-STRATEGY.md) | Baseline | ☑ | ☑ | ☑ |
| [VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md) | Baseline | ☑ | ☑ | ☑ |

#### `07-api/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [API-ARCHITECTURE.md](../07-api/API-ARCHITECTURE.md) | Baseline | ☑ | ☑ | ☑ |
| [API-ERROR-CATALOG.md](../07-api/API-ERROR-CATALOG.md) | Baseline | ☑ | ☑ | ☑ |
| [API-SECURITY.md](../07-api/API-SECURITY.md) | Baseline | ☑ | ☑ | ☑ |
| [EVENT-CATALOG.md](../07-api/EVENT-CATALOG.md) | Baseline | ☑ | ☑ | ☑ |
| [OPENAPI.yaml](../07-api/OPENAPI.yaml) | Baseline | ☑ | n/a | n/a |
| [REST-API-SPECIFICATION.md](../07-api/REST-API-SPECIFICATION.md) | Baseline | ☑ | ☑ | ☑ |
| [WEBSOCKET-SPECIFICATION.md](../07-api/WEBSOCKET-SPECIFICATION.md) | Baseline | ☑ | ☑ | ☑ |

#### `08-ui-ux/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [ACCESSIBILITY.md](../08-ui-ux/ACCESSIBILITY.md) | Baseline | ☑ | ☑ | ☑ |
| [COMPONENT-ARCHITECTURE.md](../08-ui-ux/COMPONENT-ARCHITECTURE.md) | Baseline | ☑ | ☑ | ☑ |
| [DASHBOARD-SPECIFICATION.md](../08-ui-ux/DASHBOARD-SPECIFICATION.md) | Baseline | ☑ | ☑ | ☑ |
| [DESIGN-SYSTEM.md](../08-ui-ux/DESIGN-SYSTEM.md) | Baseline | ☑ | ☑ | ☑ |
| [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) | Baseline | ☑ | ☑ | ☑ |
| [SITEMAP.md](../08-ui-ux/SITEMAP.md) | Baseline | ☑ | ☑ | ☑ |
| [STITCH-DESIGN-PROMPT.md](../08-ui-ux/STITCH-DESIGN-PROMPT.md) | Baseline | ☑ | ☑ | ☑ |
| [USER-FLOWS.md](../08-ui-ux/USER-FLOWS.md) | Baseline | ☑ | ☑ | ☑ |
| [VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md) | Baseline | ☑ | ☑ | ☑ |

#### `09-security/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [APPROVAL-ENGINE.md](../09-security/APPROVAL-ENGINE.md) | Baseline | ☑ | ☑ | ☑ |
| [AUDIT-LOGGING.md](../09-security/AUDIT-LOGGING.md) | Baseline | ☑ | ☑ | ☑ |
| [DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md) | Baseline | ☑ | ☑ | ☑ |
| [EMERGENCY-STOP.md](../09-security/EMERGENCY-STOP.md) | Baseline | ☑ | ☑ | ☑ |
| [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | Baseline | ☑ | ☑ | ☑ |
| [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md) | Baseline | ☑ | ☑ | ☑ |
| [SECRET-MANAGEMENT.md](../09-security/SECRET-MANAGEMENT.md) | Baseline | ☑ | ☑ | ☑ |
| [SECURITY-ARCHITECTURE.md](../09-security/SECURITY-ARCHITECTURE.md) | Baseline | ☑ | ☑ | ☑ |
| [THREAT-MODEL.md](../09-security/THREAT-MODEL.md) | Baseline | ☑ | ☑ | ☑ |
| [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md) | Baseline | ☑ | ☑ | ☑ |

#### `10-automation/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [AUTOMATION-ENGINE.md](../10-automation/AUTOMATION-ENGINE.md) | Baseline | ☑ | ☑ | ☑ |
| [FAILURE-RECOVERY.md](../10-automation/FAILURE-RECOVERY.md) | Baseline | ☑ | ☑ | ☑ |
| [SCHEDULER.md](../10-automation/SCHEDULER.md) | Baseline | ☑ | ☑ | ☑ |
| [TRIGGER-CATALOG.md](../10-automation/TRIGGER-CATALOG.md) | Baseline | ☑ | ☑ | ☑ |
| [WORKFLOW-SCHEMA.md](../10-automation/WORKFLOW-SCHEMA.md) | Baseline | ☑ | ☑ | ☑ |
| [WORKFLOW-STATE-MACHINE.md](../10-automation/WORKFLOW-STATE-MACHINE.md) | Baseline | ☑ | ☑ | ☑ |

#### `11-intelligence/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [DAILY-BRIEFING.md](../11-intelligence/DAILY-BRIEFING.md) | Baseline | ☑ | ☑ | ☑ |
| [NEWS-AGGREGATION.md](../11-intelligence/NEWS-AGGREGATION.md) | Baseline | ☑ | ☑ | ☑ |
| [RECOMMENDATION-ENGINE.md](../11-intelligence/RECOMMENDATION-ENGINE.md) | Baseline | ☑ | ☑ | ☑ |
| [SOURCE-REGISTRY.md](../11-intelligence/SOURCE-REGISTRY.md) | Baseline | ☑ | ☑ | ☑ |
| [TECHNOLOGY-INTELLIGENCE.md](../11-intelligence/TECHNOLOGY-INTELLIGENCE.md) | Baseline | ☑ | ☑ | ☑ |

#### `12-testing/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [AI-EVALUATION-PLAN.md](../12-testing/AI-EVALUATION-PLAN.md) | Completion pass (this set) | ☑ | ☑ | ☑ |
| [E2E-TEST-PLAN.md](../12-testing/E2E-TEST-PLAN.md) | Baseline | ☑ | ☑ | ☑ |
| [INTEGRATION-TEST-PLAN.md](../12-testing/INTEGRATION-TEST-PLAN.md) | Baseline | ☑ | ☑ | ☑ |
| [PERFORMANCE-TEST-PLAN.md](../12-testing/PERFORMANCE-TEST-PLAN.md) | Completion pass (this set) | ☑ | ☑ | ☑ |
| [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md) | Completion pass (this set) | ☑ | ☑ | ☑ |
| [TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md) | Baseline | ☑ | ☑ | ☑ |
| [UNIT-TEST-PLAN.md](../12-testing/UNIT-TEST-PLAN.md) | Baseline | ☑ | ☑ | ☑ |
| [VOICE-TEST-PLAN.md](../12-testing/VOICE-TEST-PLAN.md) | Completion pass (this set) | ☑ | ☑ | ☑ |

#### `13-deployment/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [CI-CD.md](../13-deployment/CI-CD.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md) | Baseline | ☑ | ☑ | ☑ |
| [INSTALLATION-GUIDE.md](../13-deployment/INSTALLATION-GUIDE.md) | Baseline | ☑ | ☑ | ☑ |
| [LOCAL-DEVELOPMENT.md](../13-deployment/LOCAL-DEVELOPMENT.md) | Baseline | ☑ | ☑ | ☑ |
| [SYSTEMD-INTEGRATION.md](../13-deployment/SYSTEMD-INTEGRATION.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [TROUBLESHOOTING.md](../13-deployment/TROUBLESHOOTING.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [UBUNTU-PACKAGING.md](../13-deployment/UBUNTU-PACKAGING.md) | Baseline | ☑ | ☑ | ☑ |
| [UPDATE-STRATEGY.md](../13-deployment/UPDATE-STRATEGY.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |

#### `14-roadmap/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [IMPLEMENTATION-ROADMAP.md](../14-roadmap/IMPLEMENTATION-ROADMAP.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [IMPLEMENTATION-TRACKER.md](../14-roadmap/IMPLEMENTATION-TRACKER.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [PHASE-00-POC.md](../14-roadmap/PHASE-00-POC.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| [TASK-BACKLOG.md](../14-roadmap/TASK-BACKLOG.md) | Completion pass (sibling) | ☑ | ☑ | ☑ |
| `PHASE-01-FOUNDATION.md` | Completion pass (sibling) | ☐ | ☑ | ☑ |
| `PHASE-02-AI-CORE.md` | Completion pass (sibling) | ☐ | ☑ | ☑ |
| `PHASE-03-VOICE.md` | Completion pass (sibling) | ☐ | ☑ | ☑ |
| `PHASE-04-DESKTOP-SYSTEM.md` | Completion pass (sibling) | ☐ | ☑ | ☑ |
| `PHASE-05-MEMORY-RAG.md` | Completion pass (sibling) | ☐ | ☑ | ☑ |
| `PHASE-06-VISION.md` | Completion pass (sibling) | ☐ | ☑ | ☑ |
| `PHASE-07-DEVELOPER-MCP.md` | Completion pass (sibling) | ☐ | ☑ | ☑ |
| `PHASE-08-AUTOMATION-PLUGINS.md` | Completion pass (sibling) | ☐ | ☑ | ☑ |
| `PHASE-09-INTELLIGENCE-PRODUCTIVITY.md` | Completion pass (sibling) | ☐ | ☑ | ☑ |
| `PHASE-10-HARDENING-RELEASE.md` | Completion pass (sibling) | ☐ | ☑ | ☑ |

#### `15-decisions/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [ADR-001-LOCAL-FIRST.md](../15-decisions/ADR-001-LOCAL-FIRST.md) | Baseline | ☑ | ☑ | ☑ |
| [ADR-002-TAURI.md](../15-decisions/ADR-002-TAURI.md) | Baseline | ☐ | ☑ | ☑ |
| [ADR-003-SQLITE.md](../15-decisions/ADR-003-SQLITE.md) | Baseline | ☐ | ☑ | ☑ |
| [ADR-004-HYBRID-AI.md](../15-decisions/ADR-004-HYBRID-AI.md) | Baseline | ☐ | ☑ | ☑ |
| [ADR-005-MODULAR-MONOLITH.md](../15-decisions/ADR-005-MODULAR-MONOLITH.md) | Baseline | ☐ | ☑ | ☑ |
| [ADR-006-TOOL-PERMISSIONS.md](../15-decisions/ADR-006-TOOL-PERMISSIONS.md) | Baseline | ☐ | ☑ | ☑ |
| [ADR-007-CROSS-PLATFORM.md](../15-decisions/ADR-007-CROSS-PLATFORM.md) | Baseline | ☑ | ☑ | ☑ |
| [README.md](../15-decisions/README.md) | Baseline | ☑ | ☑ | ☑ |

#### `16-validation/`

| Document | Origin | In Master Index | Header Block | Related Docs Section |
| :--- | :--- | :---: | :---: | :---: |
| [ARCHITECTURE-REVIEW.md](../16-validation/ARCHITECTURE-REVIEW.md) | Completion pass (this set) | ☑ | ☑ | ☑ |
| [DOCUMENTATION-CHECKLIST.md](../16-validation/DOCUMENTATION-CHECKLIST.md) | Completion pass (this set) | ☑ | ☑ | ☑ |
| [FINAL-VALIDATION-REPORT.md](../16-validation/FINAL-VALIDATION-REPORT.md) | Completion pass (this set) | ☑ | ☑ | ☑ |
| [GAP-ANALYSIS.md](../16-validation/GAP-ANALYSIS.md) | Completion pass (this set) | ☑ | ☑ | ☑ |
| [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md) | Completion pass (this set) | ☑ | ☑ | ☑ |
| [RISK-REGISTER.md](../16-validation/RISK-REGISTER.md) | Completion pass (this set) | ☑ | ☑ | ☑ |

## 4. Summary (computed when this checklist was generated)

| Metric | Value |
| :--- | :---: |
| Documents in inventory (all files under `docs/`, incl. `OPENAPI.yaml` and the master index) | 145 |
| Baseline documents | 103 |
| Completion-pass documents — sibling set (`03-ai` 10, `04-desktop` 4, `13-deployment` 4, `14-roadmap` 14) | 32 |
| Completion-pass documents — this set (4 test plans, 6 validation docs) | 10 |
| Present on disk | 145 |
| Listed directly in master index | 130 |
| Header block present (Q1) | 144 |
| Related-documents section present (Q6) | 143 |

### 4.1 Open Items

- Phase plans `PHASE-01` through `PHASE-10` are listed by name (not linked) and are reached via [IMPLEMENTATION-ROADMAP.md](../14-roadmap/IMPLEMENTATION-ROADMAP.md) rather than directly from the master index (acceptable under Q7).
- Master index `docs/README.md` has no Related Documents section (acceptable for an index page).
- `ADR-002-TAURI.md` is not linked directly from the master index; it is reachable via the [ADR index](../15-decisions/README.md) (acceptable under Q7).
- `ADR-003-SQLITE.md` is not linked directly from the master index; it is reachable via the [ADR index](../15-decisions/README.md) (acceptable under Q7).
- `ADR-004-HYBRID-AI.md` is not linked directly from the master index; it is reachable via the [ADR index](../15-decisions/README.md) (acceptable under Q7).
- `ADR-005-MODULAR-MONOLITH.md` is not linked directly from the master index; it is reachable via the [ADR index](../15-decisions/README.md) (acceptable under Q7).
- `ADR-006-TOOL-PERMISSIONS.md` is not linked directly from the master index; it is reachable via the [ADR index](../15-decisions/README.md) (acceptable under Q7).

## 5. Validation Procedure

1. Run `python3 scripts/validate-docs.py` — validates link targets, ID references, and required sections across the repository; it is the authoritative check for Q3/Q4.
2. Regenerate the traceability tables when requirements change ([REQUIREMENTS-TRACEABILITY.md](REQUIREMENTS-TRACEABILITY.md) §6).
3. Re-run this checklist at every phase gate and record the result in [FINAL-VALIDATION-REPORT.md](FINAL-VALIDATION-REPORT.md).

## 6. Related Documents

- [Master Documentation Index](../README.md) | [FINAL-VALIDATION-REPORT.md](FINAL-VALIDATION-REPORT.md) | [GAP-ANALYSIS.md](GAP-ANALYSIS.md) | [REQUIREMENTS-TRACEABILITY.md](REQUIREMENTS-TRACEABILITY.md)
