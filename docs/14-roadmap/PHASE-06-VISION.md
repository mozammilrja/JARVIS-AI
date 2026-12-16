# Phase 6 — Vision Intelligence — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)  
**Phase ID:** `PHASE-06` | **Nominal Duration:** 3 weeks | **Task Effort:** 25.5 engineer-days | **Exit Gate:** `GATE-P06`

---

## 1. Objective

Deliver consent-based screen understanding: local VLM analysis, OCR, active-app context, error recognition, AT-SPI element detection, sensitive-app exclusions, capture history and per-step-approved GUI automation.

### 1.1 Goals

1. Local-first screenshot analysis and OCR (`VISION-001`–`VISION-003`).
2. Context and UI-element understanding (`VISION-004`, `VISION-005`, `VISION-006`).
3. Design comparison, annotations, GUI automation (`VISION-007`–`VISION-009`).
4. Privacy: exclusions and capture history (`VISION-010`, `VISION-011`).

## 2. Scope

### 2.1 In Scope

- `vision` backend domain; screens `SCR-025`–`SCR-030`.
- RemoteDesktop portal session handling for automation (X11 fallback).

### 2.2 Out of Scope

- Continuous background screen recording (explicitly forbidden, `SEC-013`).
- Cloud vision without `POL-11` approval.

## 3. Dependencies & Entry Criteria

| Dependency | Required State | Reference |
| :--- | :--- | :--- |
| **Phase 4 gate** | Portal screenshots (`DESKTOP-006`), window metadata (`DESKTOP-002`) | [PHASE-04-DESKTOP-SYSTEM.md](PHASE-04-DESKTOP-SYSTEM.md) |
| **Phase 5 gate** | Memory deletion/retention for capture history (`MEMORY-011`, `SEC-014`) | [PHASE-05-MEMORY-RAG.md](PHASE-05-MEMORY-RAG.md) |
| **`POC-03`** | RemoteDesktop/AT-SPI feasibility | [PHASE-00-POC.md](PHASE-00-POC.md) |

## 4. Requirements Covered

Requirements whose target phase is **Phase 6** in the requirement catalogs (11 total). Requirements from other phases touched by a task are listed in §4.2.

### 4.1 Owned Requirements

| Requirement | Description | Priority | Tasks |
| :--- | :--- | :---: | :--- |
| `VISION-001` | Analyze user-initiated or portal-permitted screenshots using local vision LLMs (e.g., Qwen2.5-VL/LLaVA) or approved cloud vision. | P0 | `P06-T001`, `P06-T011` |
| `VISION-002` | Perform local offline OCR on screenshots and images to extract selectable text and code snippets. | P0 | `P06-T002` |
| `VISION-003` | Summarize current screen content and infer active workflow context upon user request. | P1 | `P06-T005` |
| `VISION-004` | Detect active application metadata (window title/app ID via permitted D-Bus/AT-SPI/X11 interfaces). | P1 | `P06-T003` |
| `VISION-005` | Identify interactive UI elements via AT-SPI accessibility tree combined with visual bounding boxes. | P1 | `P06-T006` |
| `VISION-006` | Recognize compiler/terminal/UI error dialogs and trace them to actionable debugging suggestions. | P0 | `P06-T007` |
| `VISION-007` | Support visual debugging and side-by-side UI design comparison between reference mockups and rendered windows. | P2 | `P06-T008` |
| `VISION-008` | Render non-destructive screen annotations/overlays (bounding highlights, callouts) and analyze uploaded local images. | P2 | `P06-T008` |
| `VISION-009` | Execute permission-based GUI automation (click/type) only via authorized Wayland RemoteDesktop portal / X11 + per-step approval. | P1 | `P06-T009` |
| `VISION-010` | Enforce a configurable sensitive application exclusion list (password managers, banking, private tabs) that blocks capture & vision inference. | P0 | `P06-T004`, `P06-T011` |
| `VISION-011` | Store opt-in screen capture history locally with configurable auto-purge, thumbnail inspection, and instant wipe controls. | P1 | `P06-T010` |

### 4.2 Cross-Phase Requirements Touched

None.

## 5. Task Breakdown

Estimates are ideal engineer-days (`d`) for one engineer and exclude review latency. All statuses start at `NOT_STARTED`; live status is maintained only in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md).

| Task ID | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `P06-T001` | Vision engine: Ollama VLM adapter, optional cloud vision with `POL-11` approval, on-demand load | `vision` | `VISION-001` | P0 | 2 d |
| `P06-T002` | Local OCR (`RapidOCR` primary, `Tesseract` fallback) with line/layout preservation | `vision` | `VISION-002` | P0 | 2 d |
| `P06-T003` | Active application metadata via D-Bus/AT-SPI/X11 where permitted | `vision` | `VISION-004` | P1 | 2 d |
| `P06-T004` | `AppExclusionGuard`: sensitive app/domain exclusion list, fail-safe on unknown window identity | `security` | `VISION-010` | P0 | 2 d |
| `P06-T005` | Screen summary and workflow-context inference on request | `vision` | `VISION-003` | P1 | 1.5 d |
| `P06-T006` | AT-SPI accessibility tree + bounding-box UI element identification | `vision` | `VISION-005` | P1 | 3 d |
| `P06-T007` | Error dialog/terminal recognition and structured handoff to `DeveloperAgent` | `vision` | `VISION-006` | P0 | 2 d |
| `P06-T008` | Design comparison split view, non-destructive annotations and local image analysis | `vision` | `VISION-007`, `VISION-008` | P2 | 3 d |
| `P06-T009` | GUI automation via RemoteDesktop portal / X11 with per-step approval (`POL-10`) and E-Stop | `vision` | `VISION-009` | P1 | 3 d |
| `P06-T010` | Opt-in capture history with auto-purge, thumbnails, instant wipe | `vision` | `VISION-011` | P1 | 2 d |
| `P06-T011` | Vision UI `SCR-025`–`SCR-030` | `frontend` | `VISION-001`, `VISION-010` | P0 | 3 d |

## 6. Deliverables

1. Vision tools registered with `POL-09`/`POL-10` policies.
2. Exclusion list enforced on every capture path.
3. Vision screens and manual portal checklist results.

## 7. Acceptance & Exit Gate (`GATE-P06`)

The phase exits only when **every** check below is satisfied and evidenced (CI run link, benchmark log, or signed checklist). Statuses follow the Definition of Done in [CLAUDE.md](../../CLAUDE.md) §8.

| Check | Criterion |
| :--- | :--- |
| `G06-01` | `AC-VISION-01` and `AC-VISION-02` pass. |
| `G06-02` | No capture path bypasses `AppExclusionGuard` (security test). |
| `G06-03` | GUI automation impossible without per-step approval and halts on E-Stop. |
| `G06-04` | All Phase 6 tasks `VERIFIED` in the tracker. |

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| Wayland hides active window identity | Exclusions cannot auto-detect | Fail-safe: warn + require explicit window selection in portal picker ([COMPUTER-CONTROL.md](../04-desktop/COMPUTER-CONTROL.md)) |
| VLM RAM pressure on Tier 1 | OOM / swapping | OCR-only mode, `moondream` small VLM, memory safety floor |

## 9. Related Documents

- [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) | [TASK-BACKLOG.md](TASK-BACKLOG.md) | [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) | Previous: [PHASE-05-MEMORY-RAG.md](PHASE-05-MEMORY-RAG.md) | Next: [PHASE-07-DEVELOPER-MCP.md](PHASE-07-DEVELOPER-MCP.md)
- [VISION-ENGINE.md](../03-ai/VISION-ENGINE.md) | [COMPUTER-CONTROL.md](../04-desktop/COMPUTER-CONTROL.md) | [WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md) | [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
