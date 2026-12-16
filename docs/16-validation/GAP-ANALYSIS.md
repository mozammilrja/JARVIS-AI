# Gap Analysis — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

List concrete gaps and inconsistencies found while completing the documentation set: missing test coverage, contradictory statements between documents, requirements whose dependency graph or phase assignment is inconsistent, and security or design details that requirements demand but no document specifies. Each gap has a severity, an owner role (see [RISK-REGISTER.md](RISK-REGISTER.md) §2), and the phase by which it must be closed.

## 2. Method

1. Requirement IDs, priorities, phases, and dependencies were extracted programmatically from [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) and [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) (178 IDs).
2. Test coverage was computed by scanning every `TC-*` row in `docs/12-testing/` for requirement IDs and ID ranges (results in [REQUIREMENTS-TRACEABILITY.md](REQUIREMENTS-TRACEABILITY.md) §4).
3. Dependency consistency was checked by comparing each requirement's phase with the phases of its listed dependencies, and by detecting mutual (two-node) dependency cycles.
4. Cross-document statements (ports, shortcuts, paths, phases, thresholds) were compared with `grep` across all documents.

**Severity:** `S1` blocks a phase gate or creates a security/privacy defect · `S2` causes rework or ambiguity for implementers · `S3` editorial/consistency.

## 3. Gap Summary

| Category | S1 | S2 | S3 | Total |
| :--- | :-: | :-: | :-: | :-: |
| Test coverage | 1 | 2 | 0 | 3 |
| Requirements consistency | 0 | 4 | 1 | 5 |
| Security design | 3 | 2 | 0 | 5 |
| Cross-document inconsistencies | 0 | 3 | 3 | 6 |
| Unspecified thresholds / design details | 0 | 4 | 0 | 4 |
| **Total** | **4** | **15** | **4** | **23** |

## 4. Test Coverage Gaps

| Gap ID | Severity | Finding | Recommendation | Owner | Close By |
| :--- | :-: | :--- | :--- | :--- | :--- |
| `GAP-01` | S1 | **52 of 178 requirements (29.2%) have no test case** in any test plan; functional coverage is 74/125 (59.2%) versus 52/53 (98.1%) for NFRs. Weakest families: `SYSTEM` (1/8), `PROD` (2/7), `VISION` (4/11), `NEWS` (4/10), `MEMORY` (6/13). | Add domain test cases (e.g., `TC-INT-17+` for desktop/system/news/productivity adapters, `TC-E2E-15+` for tray and vision screens) before each owning phase starts. | QA Owner | Before each owning phase (4–9) |
| `GAP-02` | S2 | **20 P0 requirements have no test case:** `DESKTOP-001`, `DESKTOP-004`, `DESKTOP-007`, `DESKTOP-009`, `DESKTOP-011`, `VISION-001`, `MEMORY-001`, `MEMORY-003`, `MEMORY-005`, `MEMORY-006`, `MEMORY-007`, `DEV-003`, `DEV-004`, `DEV-014`, `SYSTEM-004`, `AUTO-003`, `AUTO-007`, `NEWS-009`, `PROD-003`, `UI-003`. Several have acceptance criteria but no test (`AC-DESKTOP-01` → `DESKTOP-001`, `AC-DESKTOP-02` → `DESKTOP-011`). | Prioritize P0 test cases; acceptance criteria should each cite at least one `TC-*`. | QA Owner | Phase 4 (desktop) / Phase 5 (memory) / Phase 7–9 |
| `GAP-03` | S2 | [PRD.md](../01-product/PRD.md) §8 states "All 178 requirements map to explicit acceptance criteria", but [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) defines 25 family-level criteria (`AC-*`), not per-requirement criteria. | Either soften the PRD claim or add per-requirement acceptance criteria (the traceability matrix now provides the per-ID test link). | Product Owner | Phase 1 |

## 5. Requirements Consistency Gaps

| Gap ID | Severity | Finding | Recommendation | Owner | Close By |
| :--- | :-: | :--- | :--- | :--- | :--- |
| `GAP-04` | S2 | **Phase inversions** — a requirement depends on another scheduled in a later phase (10 cases): `UI-004` (P1) → `DESKTOP-013` (P4); `SEC-011` (P1) → `SEC-010` (P2); `TEST-004` (P1) → `SEC-007` (P2); `PERF-009` (P1) → `PERF-003` (P10); `UI-012` (P1) → `PERF-003` (P10); `PERF-008` (P2) → `PERF-002` (P10); `SEC-013` (P3) → `VISION-010` (P6); `SYSTEM-001` (P4) → `PERF-003` (P10); `DESKTOP-005` (P4) → `SEC-014` (P5); `DEV-012` (P7) → `PLUG-001` (P8). | Distinguish "depends on" from "constrained by" (targets such as `PERF-003` are constraints, not prerequisites); move `SEC-010` to Phase 1 (E-Stop cannot work without cancellation); move `SEC-007` baseline to Phase 1 or `TEST-004` prompt-injection part to Phase 2. | Product Owner | Phase 1 |
| `GAP-05` | S2 | **Mutual dependency cycles** (9 pairs): `VOICE-001`↔`PERF-006`, `VOICE-015`↔`SEC-013`, `VOICE-015`↔`UI-002`, `DESKTOP-013`↔`UI-004`, `DESKTOP-014`↔`UI-003`, `MEMORY-008`↔`PERF-010`, `MEMORY-012`↔`SEC-014`, `PERF-002`↔`PERF-008`, `PERF-003`↔`PERF-009`. | Make the dependency column a DAG (backlog tooling and `TASK-BACKLOG.md` ordering rely on it); express the reverse relationships as "related". | Product Owner | Phase 1 |
| `GAP-06` | S2 | `SEC-011` Emergency Stop is Phase 1 and `UI-011` (E-Stop HUD) is Phase 1, but the global hotkey depends on `DESKTOP-013` (Phase 4) and the tray on `DESKTOP-014`/`UI-003` (Phase 4). Phase 1 E-Stop is therefore HUD/API-only. | State explicitly that Phase 1 delivers HUD + API E-Stop; hotkey and tray triggers arrive in Phase 4. | Product Owner | Phase 1 |
| `GAP-07` | S2 | `TEST-003` (E2E) is assigned to Phase 10, while [TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md) runs E2E "every PR" and [E2E-TEST-PLAN.md](../12-testing/E2E-TEST-PLAN.md) covers Phase 1–3 screens. Similarly `PERF-001`–`PERF-003` are Phase 10 although Phase 0 must produce feasibility measurements. | Set `TEST-003` to Phase 1 (harness) with incremental coverage; note Phase 0 feasibility measurement for `PERF-001`–`PERF-003`. | QA Owner | Phase 1 |
| `GAP-08` | S3 | No requirement is assigned to Phase 0, although the README defines Phase 0 as the mandatory technical POC. Phase 0 outcomes (`POC-01`–`POC-07`) are not requirement IDs and thus not traceable. | Keep `POC-*` IDs as Phase 0 exit criteria in [PHASE-00-POC.md](../14-roadmap/PHASE-00-POC.md) and reference them from the traceability matrix (done in §3 there). | Tech Lead | Phase 0 |

## 6. Security Design Gaps

| Gap ID | Severity | Finding | Recommendation | Owner | Close By |
| :--- | :-: | :--- | :--- | :--- | :--- |
| `GAP-09` | S1 | **Unapproved code execution via test runners.** [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) `POL-02` allows running `pytest`/`vitest` at `Low` (no approval) and `POL-06` allows agent writes in approved workspaces without approval. Test and build runners execute project code (`conftest.py`, npm lifecycle scripts, `build.rs`), so write-then-run yields arbitrary code execution as the user with zero approvals. [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md) provides schema/path/rlimit controls but no OS-level sandbox. | Reclassify project-code execution after agent edits (or in untrusted sessions) as `High`; evaluate `bubblewrap`/Landlock sandboxing for test/build tools; add `TC-SEC-13` to the Phase 7 gate (`RISK-009`). | Security Owner | Phase 1 (policy) / Phase 7 (sandbox) |
| `GAP-10` | S1 | `SEC-012` requires **tamper-evident** audit logs, but the `audit_logs` table in [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) has no hash chain/HMAC column and [AUDIT-LOGGING.md](../09-security/AUDIT-LOGGING.md) only describes application-level append-only behavior. | Add `prev_hash`/`row_hash` with a keyring-held HMAC key and a verification routine (`RISK-013`, `TC-SEC-16`). | Security Owner | Phase 1 |
| `GAP-11` | S1 | `VISION-010` sensitive-app exclusion relies on knowing the focused application, but [ADR-007](../15-decisions/ADR-007-CROSS-PLATFORM.md) and the Wayland docs state active-window introspection is restricted on GNOME Wayland. Full-screen portal captures can include excluded apps. | Make portal window/region selection mandatory on Wayland when exclusion is enabled, or require explicit confirmation; document residual risk (`RISK-019`). | Security Owner | Phase 0 / Phase 6 |
| `GAP-12` | S2 | `PLUG-001` requires "signed/verified" plugin manifests but no document defines the signing scheme, trust root, or key rotation. | Specify (e.g., minisign or Sigstore) or reword to checksum + explicit user approval (`RISK-012`). | Security Owner | Phase 7 |
| `GAP-13` | S2 | Docker socket access (`DEV-009`) is effectively root on default Ubuntu installs; [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) covers stop/prune but not `run`/`create` with privileged flags or host mounts. | Add a policy row for container create/run with flag allowlist (`RISK-010`, `TC-SEC-14`). | Security Owner | Phase 7 |

## 7. Cross-Document Inconsistencies

| Gap ID | Severity | Finding | Recommendation | Owner | Close By |
| :--- | :-: | :--- | :--- | :--- | :--- |
| `GAP-14` | S2 | **Shortcut conflict:** `UI-004` assigns `Ctrl+K` / `Ctrl+Space` to the Command Palette, while [PRD.md](../01-product/PRD.md), [COMPUTER-CONTROL.md](../04-desktop/COMPUTER-CONTROL.md), [SITEMAP.md](../08-ui-ux/SITEMAP.md), and [USE-CASES.md](../01-product/USE-CASES.md) assign `Ctrl+Space` to Push-to-Talk. Additionally, `Ctrl+Space` collides with IDE autocomplete and input-method switching (`RISK-015`). | Fix `UI-004` to `Ctrl+K` only (in-app); choose a non-conflicting global PTT default; make bindings configurable at onboarding. | Product Owner | Phase 1 |
| `GAP-15` | S2 | **Backend port:** [THREAT-MODEL.md](../09-security/THREAT-MODEL.md) `THR-04` and [OPENAPI.yaml](../07-api/OPENAPI.yaml) name `127.0.0.1:8765`; [API-SECURITY.md](../07-api/API-SECURITY.md), [ADR-001](../15-decisions/ADR-001-LOCAL-FIRST.md), and `TC-INT-16` specify an ephemeral port in production ([LOCAL-DEVELOPMENT.md](../13-deployment/LOCAL-DEVELOPMENT.md) reconciles: `8765` standalone dev, `0` under Tauri). | State in `THR-04` that `8765` is the dev default and production uses an ephemeral port; threat applies to both. | Security Owner | Phase 1 |
| `GAP-16` | S2 | **Backend source layout:** [ADR-007](../15-decisions/ADR-007-CROSS-PLATFORM.md) places platform adapters at `apps/backend/adapters/platform/{win32,darwin}`, while desktop docs use `apps/backend/src/jarvis/desktop/{wayland,x11}/adapter.py`. | Align on one package layout in [MONOREPO-ARCHITECTURE.md](../02-architecture/MONOREPO-ARCHITECTURE.md) and update ADR-007's migration note. | Tech Lead | Phase 1 |
| `GAP-17` | S3 | [THREAT-MODEL.md](../09-security/THREAT-MODEL.md) references `TC-SEC-01`, `02`, `04`–`10` but none of its threats maps to `TC-SEC-03`; approval bypass is not modelled as its own threat although it is a primary attack goal. | Add a `THR-10` (approval bypass / argument substitution) mapped to `TC-SEC-03` (defined in [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md)). | Security Owner | Phase 1 |
| `GAP-18` | S3 | **Unverified numbers stated as facts:** e.g., [UBUNTU-PACKAGING.md](../13-deployment/UBUNTU-PACKAGING.md) says the `onedir` sidecar starts "in `< 350 ms`"; [ADR-001](../15-decisions/ADR-001-LOCAL-FIRST.md) cites "sub-50 ms barge-in interrupts"; [ADR-002](../15-decisions/ADR-002-TAURI.md) cites Tauri idle memory ranges. None has been measured for this project. | Phrase as estimates/targets and link to [PERFORMANCE-TEST-PLAN.md](../12-testing/PERFORMANCE-TEST-PLAN.md). | QA Owner | Phase 0 |
| `GAP-19` | S3 | `NEWS-006` requires trending repositories via "official GitHub APIs/RSS feeds"; GitHub provides no official trending API or feed (`RISK-018`). | Reword to "GitHub Search API–based trending approximation" or allow documented scraping policy. | Product Owner | Phase 9 |

## 8. Unspecified Thresholds & Design Details

| Gap ID | Severity | Finding | Recommendation | Owner | Close By |
| :--- | :-: | :--- | :--- | :--- | :--- |
| `GAP-20` | S2 | No NFR defines voice accuracy targets (WER/CER per language, wake-word FAR/FRR) although `TEST-006` requires measuring them. [VOICE-TEST-PLAN.md](../12-testing/VOICE-TEST-PLAN.md) proposes provisional values. | Ratify thresholds after Phase 0/3 baseline and add them to NFRs (e.g., new PERF NFRs numbered after the current PERF range, or `VOICE` acceptance criteria). | Voice Owner | Phase 3 |
| `GAP-21` | S2 | No NFR defines AI quality targets (tool-call accuracy, schema validity, RAG recall/faithfulness) although `TEST-005` requires harnesses. [AI-EVALUATION-PLAN.md](../12-testing/AI-EVALUATION-PLAN.md) proposes provisional values. | Ratify after Phase 2/5 baselines. | AI Owner | Phase 5 |
| `GAP-22` | S2 | Latency targets stated outside NFRs: Emergency Stop `< 100 ms` ([EMERGENCY-STOP.md](../09-security/EMERGENCY-STOP.md)) and barge-in `< 200 ms` (`AC-VOICE-02`) are not NFR IDs, so they are not traceable as requirements. | Promote to NFRs or reference them from `SEC-011` / `VOICE-008`. | Product Owner | Phase 1 |
| `GAP-23` | S2 | `PERF-002` measures idle memory as **RSS** across Tauri + FastAPI, but Tauri/WebKitGTK is multi-process (web, network, GPU processes, plus a second web process for the orb window). The NFR does not define the process set, wake-word state, or RSS vs PSS, so pass/fail is ambiguous. | Adopt the methodology in [PERFORMANCE-TEST-PLAN.md](../12-testing/PERFORMANCE-TEST-PLAN.md) §5.2 into the NFR text (`RISK-007`). | QA Owner | Phase 0 |

## 9. Gaps Closed by This Completion Pass

- Test plans referenced by existing documents now exist: [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md) (defines `TC-SEC-01`–`TC-SEC-24`, including all IDs cited by the threat model), [AI-EVALUATION-PLAN.md](../12-testing/AI-EVALUATION-PLAN.md), [VOICE-TEST-PLAN.md](../12-testing/VOICE-TEST-PLAN.md), [PERFORMANCE-TEST-PLAN.md](../12-testing/PERFORMANCE-TEST-PLAN.md).
- A per-requirement traceability matrix now exists for all 178 IDs ([REQUIREMENTS-TRACEABILITY.md](REQUIREMENTS-TRACEABILITY.md)).

## 10. Related Documents

- [REQUIREMENTS-TRACEABILITY.md](REQUIREMENTS-TRACEABILITY.md) | [RISK-REGISTER.md](RISK-REGISTER.md) | [ARCHITECTURE-REVIEW.md](ARCHITECTURE-REVIEW.md) | [FINAL-VALIDATION-REPORT.md](FINAL-VALIDATION-REPORT.md)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | [TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md)
