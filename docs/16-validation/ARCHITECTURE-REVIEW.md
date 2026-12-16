# Architecture Review — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Provide an independent, candid review of the JARVIS AI architecture as documented (no code exists yet): what is sound, what is risky or under-specified, and which questions must be answered before or during Phase 0 and Phase 1. This review covers the decisions in [ADR-001](../15-decisions/ADR-001-LOCAL-FIRST.md)–[ADR-007](../15-decisions/ADR-007-CROSS-PLATFORM.md), [SYSTEM-ARCHITECTURE.md](../02-architecture/SYSTEM-ARCHITECTURE.md), the security documents in `09-security/`, and the requirement baseline.

## 2. Review Scope & Method

- **Reviewed:** product requirements and acceptance criteria, architecture (`02-architecture/`), AI and agent design (`03-ai/`), desktop integration (`04-desktop/`), database and API contracts (`06-database/`, `07-api/`), security (`09-security/`), testing (`12-testing/`), deployment (`13-deployment/`), and ADRs (`15-decisions/`).
- **Method:** document reading, programmatic cross-checks of requirement IDs/dependencies/phases, and grep-based consistency checks across documents. Findings are cross-referenced to [RISK-REGISTER.md](RISK-REGISTER.md) (`RISK-*`) and [GAP-ANALYSIS.md](GAP-ANALYSIS.md) (`GAP-*`).
- **Limitations:** No prototype exists, so all performance and compatibility statements remain hypotheses until Phase 0. This review does not replace a security penetration test.

## 3. Overall Assessment

The architecture is **coherent and appropriately conservative for a local-first, single-user desktop assistant**. The core choices (Tauri 2, Python modular monolith, SQLite + `sqlite-vec`, Ollama-first hybrid AI, typed tool registry with risk-tiered approvals, capability-driven Wayland/X11 adapters) are mutually consistent and well justified in the ADRs. The main weaknesses are **scope breadth relative to delivery capacity**, a **policy gap that permits unapproved code execution through test/build runners**, **thin margins on the idle-memory target**, and **reliance on Wayland capabilities that GNOME 46 may not provide**. None of these invalidates the architecture; all are addressable before or during Phase 1.

| Dimension | Rating | Summary |
| :--- | :---: | :--- |
| Decision quality (ADRs) | Strong | Alternatives, trade-offs, and migration paths documented for all 11 evaluation topics |
| Security model | Good, with one critical gap | Defense in depth and zero-raw-shell are sound; test-runner execution chain and audit tamper-evidence need fixes (`GAP-09`, `GAP-10`) |
| Platform feasibility | Uncertain | Depends on `POC-01`–`POC-07`; Wayland limits are acknowledged honestly |
| Performance feasibility | Uncertain / tight | `< 300 MB` idle budget leaves little margin (`RISK-007`) |
| Testability | Good | Layered test strategy, deterministic CI, hardware tagging; 29% of requirements still lack test cases (`GAP-01`) |
| Scope / deliverability | Weak | 178 requirements, 90 screens, 17 agent roles for v1.0 (`RISK-016`) |
| Documentation consistency | Fair | 23 gaps found, mostly S2/S3 (`GAP-*`) |

## 4. Strengths

1. **Local-first with consent-gated cloud** ([ADR-001](../15-decisions/ADR-001-LOCAL-FIRST.md), [ADR-004](../15-decisions/ADR-004-HYBRID-AI.md)): privacy and offline operation are designed in, not bolted on. The `LLMProviderAdapter` abstraction isolates provider churn.
2. **Zero raw shell + typed tools + four risk tiers** ([ADR-006](../15-decisions/ADR-006-TOOL-PERMISSIONS.md), [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md)): the strongest structural defense against prompt injection is that the LLM cannot compose shell strings and cannot change policy. Policy is computed from static metadata, not from model output.
3. **Modular monolith with a single orchestrator** ([ADR-005](../15-decisions/ADR-005-MODULAR-MONOLITH.md)): avoids per-agent processes and interpreter bloat; the 17 "agents" are routing profiles with scoped tool groups, which is the right granularity for a laptop.
4. **SQLite + `sqlite-vec` in one file** ([ADR-003](../15-decisions/ADR-003-SQLITE.md)): transactional deletion of relational rows and vectors (`MEMORY-011`) is a real privacy benefit over an external vector DB, and backup is trivially a single file plus manifest.
5. **Honest platform modeling** ([ADR-007](../15-decisions/ADR-007-CROSS-PLATFORM.md), [WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md)): capability flags instead of hacks; Wayland restrictions are surfaced to the user rather than circumvented.
6. **Contract-first API** (OpenAPI 3.1 + generated TS types + error catalog + WS event catalog): enables backend testing without the desktop shell and prevents frontend/backend drift (`TC-STRAT-07`).
7. **Explicit human override** (Emergency Stop on HUD, tray, hotkey, API) and visible capture indicators (`VOICE-015`, `SEC-013`).
8. **Honest labeling of targets**: [TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md) and the NFRs explicitly mark performance numbers as unverified targets.

## 5. Concerns

### 5.1 Critical

| # | Concern | Evidence | Recommendation | Ref |
| :-: | :--- | :--- | :--- | :--- |
| C1 | **Write-then-run code execution bypasses approvals.** `POL-06` (agent edits in workspace) + `POL-02` (`pytest`/`vitest` at `Low`) together allow arbitrary code execution as the user. The "sandbox" is input validation, path jails, and rlimits — not process isolation. | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md), [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md) | Session-aware policy escalation to `High`; evaluate `bubblewrap`/Landlock for test/build tools; add `TC-SEC-13` to gates. | `RISK-009`, `GAP-09` |
| C2 | **Scope vs. capacity.** v1.0 spans 11 functional domains, 90 screens, 17 agent roles, 10 developer-tool adapters, 27+ intelligence domains, plugins and MCP. | [PRD.md](../01-product/PRD.md), [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md), [AGENT-REGISTRY.md](../03-ai/AGENT-REGISTRY.md) | Define an MVP release after Phase 5 (chat, voice, desktop basics, memory) and treat Phases 6–9 as subsequent releases. Reduce screen count for MVP. | `RISK-016` |

### 5.2 Major

| # | Concern | Evidence | Recommendation | Ref |
| :-: | :--- | :--- | :--- | :--- |
| M1 | Idle RAM `< 300 MB` budget is nearly consumed by the documented estimates; WebKitGTK multi-process overhead and the orb window's separate web process are not itemized. | [HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md) §4.3 | Measure in Phase 0; consider rendering the orb in the main webview or a native surface; define RSS vs PSS. | `RISK-007`, `GAP-23` |
| M2 | Sensitive-app exclusion and several desktop features rely on active-window knowledge that Wayland withholds. | [ADR-007](../15-decisions/ADR-007-CROSS-PLATFORM.md), [COMPUTER-CONTROL.md](../04-desktop/COMPUTER-CONTROL.md) | Make portal window/region selection the default on Wayland; never promise exclusion for full-screen captures. | `RISK-019`, `GAP-11` |
| M3 | Emergency Stop is routed through the backend event loop; a blocked loop (the very scenario E-Stop exists for) delays it. | [EMERGENCY-STOP.md](../09-security/EMERGENCY-STOP.md) | Add a Tauri-side watchdog that kills the sidecar process group and audio if the API does not acknowledge within a deadline. | `RISK-014` |
| M4 | Tool-calling reliability of 3B–7B local models is the single largest quality risk for the agent experience on Tier 1 hardware. | [ADR-004](../15-decisions/ADR-004-HYBRID-AI.md) | Limit tools per agent prompt, constrained decoding/JSON mode where Ollama supports it, evaluation gates. | `RISK-006` |
| M5 | Global shortcuts (`Ctrl+Space`, `Ctrl+K`) collide with IDEs and input methods — directly affecting the developer persona — and `UI-004` contradicts other docs. | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md), [SITEMAP.md](../08-ui-ux/SITEMAP.md) | Configurable, non-conflicting defaults; `Ctrl+K` in-app only. | `RISK-015`, `GAP-14` |
| M6 | Docker socket and plugin/MCP processes are privileged surfaces with incomplete policy (no `run`/`create` flag policy, no plugin signing spec). | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md), `PLUG-001` | Add policy rows and a signing decision before Phase 7. | `RISK-010`, `RISK-012` |

### 5.3 Minor

- Requirement dependency graph has 9 mutual cycles and 10 phase inversions (`GAP-04`, `GAP-05`); fix before generating the task backlog ordering from it.
- Tamper-evident audit logging is required but not designed (`GAP-10`).
- Several unmeasured numbers are stated as facts in ADRs/deployment docs (`GAP-18`).
- Source layout differs between ADR-007 and desktop docs (`GAP-16`); port `8765` vs ephemeral (`GAP-15`).
- Python-side "LangGraph or lightweight state graph" is left open; carrying both options into Phase 2 risks rework.

## 6. Open Questions

| # | Question | Why It Matters | Decide By |
| :-: | :--- | :--- | :--- |
| Q1 | Does Ubuntu 24.04's `xdg-desktop-portal-gnome` expose `GlobalShortcuts`, and is `RestoreToken` persistence reliable for `Screenshot`/`ScreenCast`/`RemoteDesktop`? | Determines hotkey UX, E-Stop hotkey, and GUI automation feasibility. | Phase 0 (`POC-03`) |
| Q2 | Will the orb be a separate Tauri window (second WebKit process) or rendered differently? | Memory budget and Wayland always-on-top behavior. | Phase 0 (`POC-01`) |
| Q3 | LangGraph or the custom lightweight state graph? | Checkpointing, cancellation semantics, dependency weight, startup time. | Phase 1 |
| Q4 | Which agent tool changes require approval when the session has ingested untrusted content — and how long does that "taint" last? | Core of prompt-injection defense for in-scope actions. | Phase 1 |
| Q5 | Will test/build execution run inside an OS sandbox, and which (bubblewrap, Landlock, systemd-run with restrictions)? | Closes C1 without crippling the developer agent. | Phase 1 decision, Phase 7 delivery |
| Q6 | Is the wake-word pipeline part of the `PERF-002` idle budget or measured separately? | Pass/fail of a P0 NFR. | Phase 0 |
| Q7 | What is the MVP release boundary? | Scope risk C2. | Phase 1 |
| Q8 | What Whisper decoding strategy handles Hinglish (forced `hi`, auto-detect, prompt biasing), and in which script are transcripts normalized? | STT accuracy and downstream intent parsing. | Phase 3 |
| Q9 | Are plugin manifests cryptographically signed, and by whom? | `PLUG-001` wording; supply-chain risk. | Phase 7 |
| Q10 | Does cloud fallback in `AI-008` require fresh consent per request or per chain? | Privacy expectations (`SEC-005`). | Phase 2 |

## 7. Recommendations (Prioritized)

1. **Before Phase 1:** fix the code-execution policy gap (C1), decide the MVP boundary (C2), resolve the shortcut conflict (M5), make the requirement dependency graph acyclic (`GAP-05`), and add audit hash chaining to the schema (`GAP-10`).
2. **In Phase 0:** answer Q1, Q2, Q6 with measurements; record prototype idle RSS/PSS, cold start breakdown, wake-word latency, and `sqlite-vec` loading in the frozen sidecar.
3. **Phase 1:** implement the Tauri-side E-Stop watchdog (M3) and the untrusted-session taint model (Q4).
4. **Phase 2:** baseline AI evaluation and ratify thresholds ([AI-EVALUATION-PLAN.md](../12-testing/AI-EVALUATION-PLAN.md)); constrain tool exposure per agent (M4).
5. **Before Phase 7:** Docker policy, plugin signing decision, sandbox implementation (M6, Q5, Q9).

## 8. Review Outcome

**Conditionally approved for Phase 0.** Phase 1 should not start until recommendation 1 items are resolved or formally risk-accepted in [RISK-REGISTER.md](RISK-REGISTER.md).

## 9. Related Documents

- [ADR Index](../15-decisions/README.md) | [SYSTEM-ARCHITECTURE.md](../02-architecture/SYSTEM-ARCHITECTURE.md) | [SECURITY-ARCHITECTURE.md](../09-security/SECURITY-ARCHITECTURE.md)
- [RISK-REGISTER.md](RISK-REGISTER.md) | [GAP-ANALYSIS.md](GAP-ANALYSIS.md) | [FINAL-VALIDATION-REPORT.md](FINAL-VALIDATION-REPORT.md) | [PHASE-00-POC.md](../14-roadmap/PHASE-00-POC.md)
