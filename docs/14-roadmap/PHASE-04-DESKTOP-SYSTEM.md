# Phase 4 — Desktop Control & System Monitoring — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)  
**Phase ID:** `PHASE-04` | **Nominal Duration:** 5 weeks | **Task Effort:** 43 engineer-days | **Exit Gate:** `GATE-P04`

---

## 1. Objective

Deliver permission-gated desktop control through the capability-driven `PlatformDesktopAdapter` (Wayland portals primary, X11 fallback), plus local system telemetry, alerts and safe remediation — including system-wide shortcuts and the tray.

### 1.1 Goals

1. Approved-registry app management, windows, media, clipboard, screenshots, notifications, files and power actions (`DESKTOP-001`–`DESKTOP-012`).
2. System-wide shortcuts and tray (`DESKTOP-013`, `DESKTOP-014`, `UI-003`), closing the Phase 1 in-app-only gap for `UI-004`/`SEC-011`.
3. Telemetry, history, alerts, diagnostics and remediation (`SYSTEM-001`–`SYSTEM-008`).

## 2. Scope

### 2.1 In Scope

- `desktop` and `system` backend domains; Tauri native commands for tray/shortcuts.
- Screens `SCR-053`–`SCR-058`, `SCR-080`, `SCR-089`, dashboard `SCR-007`, `SCR-009`, `SCR-010`.
- Wayland/X11 manual verification checklist for portal dialogs (not automatable in CI).

### 2.2 Out of Scope

- Vision analysis and GUI click/type automation (Phase 6).
- Windows/macOS adapters ([CROSS-PLATFORM-STRATEGY.md](../04-desktop/CROSS-PLATFORM-STRATEGY.md)).

## 3. Dependencies & Entry Criteria

| Dependency | Required State | Reference |
| :--- | :--- | :--- |
| **Phase 1 gate** | `ToolRegistry`, `PathGuard`, `ApprovalEngine` | [PHASE-01-FOUNDATION.md](PHASE-01-FOUNDATION.md) |
| **Phase 2 gate** | LLM for `SYSTEM-007` diagnostics and NL desktop commands | [PHASE-02-AI-CORE.md](PHASE-02-AI-CORE.md) |
| **`POC-03`** | Portal capability matrix on GNOME 46 | [PHASE-00-POC.md](PHASE-00-POC.md) |

## 4. Requirements Covered

Requirements whose target phase is **Phase 4** in the requirement catalogs (23 total). Requirements from other phases touched by a task are listed in §4.2.

### 4.1 Owned Requirements

| Requirement | Description | Priority | Tasks |
| :--- | :--- | :---: | :--- |
| `DESKTOP-001` | Launch and gracefully close applications strictly from the user-approved application registry. | P0 | `P04-T002` |
| `DESKTOP-002` | Manage windows (focus, move, resize, minimize, maximize, tile) and GNOME workspaces via Wayland/X11 adapters. | P1 | `P04-T001`, `P04-T003` |
| `DESKTOP-003` | Open URLs and perform permissioned browser navigation/automation via Playwright or default browser. | P1 | `P04-T017` |
| `DESKTOP-004` | Read and adjust system audio volume/mute (PipeWire/PulseAudio) and display brightness (sysfs/D-Bus). | P0 | `P04-T004` |
| `DESKTOP-005` | Read and write clipboard text/images with sensitive-content redaction options and user visibility. | P1 | `P04-T005` |
| `DESKTOP-006` | Capture desktop/window/region screenshots via XDG Desktop Portal (Wayland) or native X11 adapter. | P0 | `P04-T006` |
| `DESKTOP-007` | Send native desktop notifications via `org.freedesktop.Notifications` D-Bus interface. | P0 | `P04-T007` |
| `DESKTOP-008` | Search and organize files (move, rename, tag, archive) strictly within approved filesystem roots. | P0 | `P04-T008` |
| `DESKTOP-009` | Discover installed `.desktop` applications and populate/sync the allowlist registry for user approval. | P0 | `P04-T002`, `P04-T018` |
| `DESKTOP-010` | Integrate with safe GNOME/Ubuntu settings (theme dark/light, Do Not Disturb, Wi-Fi status read). | P2 | `P04-T009` |
| `DESKTOP-011` | Trigger lock screen, suspend, reboot, or shutdown strictly with explicit `Critical` approval confirmation. | P0 | `P04-T010` |
| `DESKTOP-012` | Detect multi-monitor layouts, active display geometry, and DPI scaling across Wayland and X11. | P1 | `P04-T001`, `P04-T003` |
| `DESKTOP-013` | Register global keyboard shortcuts (Push-to-Talk, Command Palette, Emergency Stop) respecting Wayland GlobalShortcuts portal / X11 grabs. | P0 | `P04-T011` |
| `DESKTOP-014` | Provide a persistent system tray icon with status, quick chat, mic mute, and Emergency Stop controls. | P0 | `P04-T012` |
| `SYSTEM-001` | Collect real-time CPU, RAM, swap, disk I/O, and network throughput metrics via `psutil`. | P0 | `P04-T013`, `P04-T018` |
| `SYSTEM-002` | Monitor GPU utilization, VRAM, and thermals (NVIDIA `nvidia-smi`/NVML, AMD/Intel sysfs/drm fallback). | P1 | `P04-T013` |
| `SYSTEM-003` | Track battery charge/discharge rate, AC state, hardware temperatures, and system uptime. | P1 | `P04-T013` |
| `SYSTEM-004` | List top resource-consuming processes, systemd user/system service states, and Docker container metrics. | P0 | `P04-T014` |
| `SYSTEM-005` | Persist downsampled resource history in SQLite with configurable retention window. | P1 | `P04-T015` |
| `SYSTEM-006` | Trigger configurable threshold alerts (high CPU, low disk, thermal throttling, low battery) via Event Bus & notifications. | P1 | `P04-T015` |
| `SYSTEM-007` | Generate AI-assisted diagnostic recommendations correlating resource spikes with running processes or logs. | P2 | `P04-T016` |
| `SYSTEM-008` | Expose user-approved safe process/service remediation actions (e.g., restart specific Docker container with approval). | P1 | `P04-T016` |
| `UI-003` | Integrate a native system tray menu (`SCR-089`) with quick status, window toggle, mic mute, and Emergency Stop. | P0 | `P04-T012` |

### 4.2 Cross-Phase Requirements Touched

| Requirement | Owning Phase | Contribution in This Phase | Tasks |
| :--- | :---: | :--- | :--- |
| `UI-004` | [Phase 1](PHASE-01-FOUNDATION.md) | Re-verification / extension | `P04-T011` |
| `SEC-011` | [Phase 1](PHASE-01-FOUNDATION.md) | Re-verification / extension | `P04-T011` |
| `TEST-002` | [Phase 1](PHASE-01-FOUNDATION.md) | Re-verification / extension | `P04-T019` |

## 5. Task Breakdown

Estimates are ideal engineer-days (`d`) for one engineer and exclude review latency. All statuses start at `NOT_STARTED`; live status is maintained only in [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md).

| Task ID | Task | Module | Requirement IDs | Priority | Estimate |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `P04-T001` | `DisplayServerDetector` + `PlatformDesktopAdapter` capability matrix (Wayland portal / X11) | `desktop` | `DESKTOP-002`, `DESKTOP-012` | P1 | 3 d |
| `P04-T002` | `.desktop` discovery, approved-application registry sync, launch/close via allowlist (`POL-05`) | `desktop` | `DESKTOP-009`, `DESKTOP-001` | P0 | 3 d |
| `P04-T003` | Window/workspace management and multi-monitor/DPI geometry within compositor limits | `desktop` | `DESKTOP-002`, `DESKTOP-012` | P1 | 3 d |
| `P04-T004` | Volume/mute (PipeWire) and brightness (sysfs/D-Bus) tools | `desktop` | `DESKTOP-004` | P0 | 2 d |
| `P04-T005` | Clipboard read/write with sensitive-content redaction and visibility | `desktop` | `DESKTOP-005` | P1 | 1.5 d |
| `P04-T006` | Screenshot capture via `org.freedesktop.portal.Screenshot` / X11 adapter with denial handling | `desktop` | `DESKTOP-006` | P0 | 2 d |
| `P04-T007` | D-Bus `org.freedesktop.Notifications` notifications | `desktop` | `DESKTOP-007` | P0 | 1 d |
| `P04-T008` | File search/organise (move, rename, tag, archive) inside approved roots; deletes via `POL-07` | `desktop` | `DESKTOP-008` | P0 | 3 d |
| `P04-T009` | Safe GNOME settings (theme, Do Not Disturb, Wi-Fi status read) | `desktop` | `DESKTOP-010` | P2 | 1.5 d |
| `P04-T010` | Lock/suspend/reboot/shutdown behind `Critical` approval (`POL-08`) | `desktop` | `DESKTOP-011` | P0 | 1 d |
| `P04-T011` | System-wide shortcuts (Push-to-Talk, Command Palette, Emergency Stop) via `GlobalShortcuts` portal / X11 grabs with fallbacks | `tauri` | `DESKTOP-013`, `UI-004`, `SEC-011` | P0 | 2 d |
| `P04-T012` | System tray `SCR-089`: status, window toggle, mic mute, Emergency Stop | `tauri` | `DESKTOP-014`, `UI-003` | P0 | 2 d |
| `P04-T013` | Telemetry collectors: CPU/RAM/swap/disk/net (`psutil`), GPU/VRAM/thermals, battery/uptime | `system` | `SYSTEM-001`, `SYSTEM-002`, `SYSTEM-003` | P0 | 3 d |
| `P04-T014` | Top processes, systemd service states, Docker container metrics | `system` | `SYSTEM-004` | P0 | 2 d |
| `P04-T015` | Downsampled metric history with retention + threshold alerts via EventBus/notifications | `system` | `SYSTEM-005`, `SYSTEM-006` | P1 | 2 d |
| `P04-T016` | AI diagnostic recommendations and approval-gated remediation actions | `system` | `SYSTEM-007`, `SYSTEM-008` | P1 | 2 d |
| `P04-T017` | Open URLs in default browser and permissioned Playwright navigation/automation (isolated profile, untrusted page content) | `desktop` | `DESKTOP-003` | P1 | 3 d |
| `P04-T018` | System UI `SCR-053`–`SCR-058`, sandbox/allowlist `SCR-080`, dashboard `SCR-007`, `SCR-009`, `SCR-010` | `frontend` | `SYSTEM-001`, `DESKTOP-009` | P0 | 4 d |
| `P04-T019` | Wayland + X11 manual verification checklist and adapter integration tests (mocked portals in CI) | `testing` | `TEST-002` | P0 | 2 d |

## 6. Deliverables

1. Desktop tool set registered in `ToolRegistry` with risk tiers per [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md).
2. Tray, global shortcuts and system monitoring dashboards.
3. Signed-off Wayland and X11 manual verification checklist.

## 7. Acceptance & Exit Gate (`GATE-P04`)

The phase exits only when **every** check below is satisfied and evidenced (CI run link, benchmark log, or signed checklist). Statuses follow the Definition of Done in [CLAUDE.md](../../CLAUDE.md) §8.

| Check | Criterion |
| :--- | :--- |
| `G04-01` | `AC-DESKTOP-01` – `AC-DESKTOP-03` and `AC-SYSTEM-01` pass ([ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md)). |
| `G04-02` | Emergency Stop reachable system-wide on both session types (or documented portal fallback accepted at gate review). |
| `G04-03` | Idle telemetry collector CPU measured and recorded against `< 2%` target. |
| `G04-04` | All Phase 4 tasks `VERIFIED` in the tracker. |

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| GNOME Wayland blocks window move/resize & active-window introspection | `DESKTOP-002` partially available | Capability flags + honest UI messaging ([WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md)) |
| GPU telemetry differs per vendor | Missing metrics on AMD/Intel | sysfs/drm fallbacks, `unavailable` states in UI |
| File organisation mistakes | Data loss | Dry-run previews, approvals for deletes, audit trail |

## 9. Related Documents

- [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) | [TASK-BACKLOG.md](TASK-BACKLOG.md) | [IMPLEMENTATION-TRACKER.md](IMPLEMENTATION-TRACKER.md) | Previous: [PHASE-03-VOICE.md](PHASE-03-VOICE.md) | Next: [PHASE-05-MEMORY-RAG.md](PHASE-05-MEMORY-RAG.md)
- [COMPUTER-CONTROL.md](../04-desktop/COMPUTER-CONTROL.md) | [APPLICATION-MANAGEMENT.md](../04-desktop/APPLICATION-MANAGEMENT.md) | [FILE-MANAGEMENT.md](../04-desktop/FILE-MANAGEMENT.md) | [SYSTEM-MONITORING.md](../04-desktop/SYSTEM-MONITORING.md) | [LINUX-INTEGRATION.md](../04-desktop/LINUX-INTEGRATION.md) | [X11-INTEGRATION.md](../04-desktop/X11-INTEGRATION.md)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
