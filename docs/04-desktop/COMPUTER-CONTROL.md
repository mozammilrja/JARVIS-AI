# Computer Control — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the unified desktop control subsystem (`apps/backend/src/jarvis/desktop/` and `apps/desktop/src-tauri/`) that enables JARVIS AI to observe and interact with the user's Ubuntu 24.04 LTS desktop safely, deterministically, and transparently (`DESKTOP-001`–`DESKTOP-014`, `VISION-009`, `VISION-010`). All desktop operations pass through `ToolRegistry`, `PolicyEngine`, `ApprovalEngine`, and the capability-driven `PlatformDesktopAdapter` (`ADR-007`).

---

## 2. Scope

### In Scope
- Unified desktop control orchestration for applications (`DESKTOP-001`, `DESKTOP-009`), windows and workspaces (`DESKTOP-002`), audio/brightness (`DESKTOP-004`), clipboard (`DESKTOP-005`), screenshots (`DESKTOP-006`), desktop notifications (`DESKTOP-007`), GNOME settings (`DESKTOP-010`), power management (`DESKTOP-011`), display geometry (`DESKTOP-012`), global shortcuts (`DESKTOP-013`), and system tray integration (`DESKTOP-014`).
- Capability probing via `DisplayServerDetector` to route actions across Wayland (`WAYLAND-INTEGRATION.md`) and X11 (`X11-INTEGRATION.md`) without crashing on compositor restrictions (`POC-03`).
- Consent-gated GUI input automation (`VISION-009`, `POL-10`) and sensitive application exclusion checks (`VISION-010`, `ERR_SEC_APP_EXCLUDED`).
- Integration with `EmergencyStopCoordinator` (`SEC-011`) to immediately abort active GUI, clipboard, audio, or subprocess actions.

### Out of Scope
- Unrestricted raw shell execution (`bash -c` or arbitrary command strings — permanently `Deny` per `POL-04`, `SEC-003`).
- Bypassing Wayland XDG Desktop Portal consent prompts, reading arbitrary window pixels silently, or injecting synthetic input without explicit user consent (`SEC-013`).
- Kernel-level driver modifications or root-privileged daemon execution (`SEC-001`).

---

## 3. Dependencies

| Dependency | Purpose / Contract | Reference |
| :--- | :--- | :--- |
| **Functional Requirements** | `DESKTOP-001`–`DESKTOP-014`, `VISION-004`, `VISION-009`, `VISION-010` | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) |
| **Security & Policy** | `SEC-001`–`SEC-015`, `POL-05`, `POL-08`, `POL-09`, `POL-10` | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) |
| **Desktop Shell** | Tauri 2 Rust shell, tray (`SCR-089`), Voice Orb (`SCR-087`), `ashpd` portal bridge | [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) |
| **Backend Contracts** | `ToolRegistry`, `PlatformDesktopAdapter`, `EventBus`, `ApprovalEngine` | [LOW-LEVEL-DESIGN.md](../02-architecture/LOW-LEVEL-DESIGN.md) |
| **Database Entities** | `approved_applications`, `screen_captures`, `approval_requests`, `audit_logs`, `app_settings` | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) |
| **Platform Decision** | Capability-driven adapter routing for Wayland, X11, and future OS ports | [ADR-007-CROSS-PLATFORM.md](../15-decisions/ADR-007-CROSS-PLATFORM.md) |

---

## 4. Component Responsibilities

### 4.1 `DesktopControlService` (`apps/backend/src/jarvis/desktop/service.py`)
- Acts as the single domain entry point invoked by typed desktop tools in `ToolRegistry` (`SEC-002`).
- Queries `DisplayServerDetector` at startup and on session change to expose `DesktopCapabilities` flags (e.g., `supports_window_reposition`, `supports_active_window_metadata`, `supports_portal_screenshot`, `supports_remote_input`, `supports_global_shortcuts`).
- Enforces `EmergencyStopCoordinator.is_locked_down()` before dispatching any mutating desktop tool (`ERR_SEC_EMERGENCY_STOP_ACTIVE`).

### 4.2 `PlatformDesktopAdapter` & Port Interfaces
Defined in `apps/backend/src/jarvis/desktop/ports.py` and implemented per platform (`CROSS-PLATFORM-STRATEGY.md`):
- **`WindowControlPort`:** `list_windows()`, `focus_window(window_id)`, `move_resize_window(window_id, geometry)`, `minimize_window()`, `maximize_window()`, `tile_window()`, `switch_workspace(index)`, `get_active_app()`, `get_display_layout()`.
- **`ScreenCapturePort`:** `capture_fullscreen()`, `capture_window()`, `capture_region()` — returns temporary PNG path, dimensions, and portal restore token metadata if issued.
- **`InputAutomationPort`:** `click(x, y, button)`, `type_text(text)`, `press_hotkey(keys)` — locked behind `POL-10` (`High`, per-step/batch `ApprovalEngine` confirmation) and Wayland `RemoteDesktop` portal session consent (`VISION-009`).
- **`AudioDevicePort`:** `get_volume()`, `set_volume(percent)`, `set_mute(muted)`, `list_sinks_sources()` via PipeWire/PulseAudio (`DESKTOP-004`).
- **`SystemControlPort`:** `get_brightness()`, `set_brightness(percent)`, `read_clipboard()`, `write_clipboard()`, `send_notification()`, `trigger_power_action(action)`, `get_safe_gnome_setting()`, `set_safe_gnome_setting()`.

### 4.3 `DesktopToolSet` (`ToolRegistry` Bindings & Risk Tiers)

| Tool Name | Requirement | Risk Tier | Policy ID | Scope / Guardrail |
| :--- | :--- | :---: | :---: | :--- |
| `desktop.list_apps` | `DESKTOP-009` | Low | `POL-01` | Reads `approved_applications` |
| `desktop.launch_app` / `desktop.close_app` | `DESKTOP-001` | Medium | `POL-05` | Must exist in `approved_applications` with `is_allowed=1` |
| `desktop.manage_window` | `DESKTOP-002` | Medium | `POL-05` | Capability-checked; returns `ERR_OS_CAPABILITY_UNSUPPORTED` if compositor restricts |
| `desktop.get_displays` | `DESKTOP-012` | Low | `POL-01` | Read-only geometry/DPI probe |
| `desktop.audio_control` / `desktop.brightness_control` | `DESKTOP-004` | Medium | `POL-05` | Bounded `0`–`100` integer range |
| `desktop.clipboard_read` / `desktop.clipboard_write` | `DESKTOP-005` | Medium | `POL-05` | Optional sensitive-pattern redaction + UI visibility badge |
| `desktop.capture_screenshot` | `DESKTOP-006` | Medium | `POL-09` | Excluded-app guard (`VISION-010`) + Portal consent |
| `desktop.notify` | `DESKTOP-007` | Low | `POL-01` | `org.freedesktop.Notifications` D-Bus; respects Focus Mode DND (`PROD-007`) |
| `desktop.gnome_setting` | `DESKTOP-010` | Medium | `POL-05` | Strict allowlist (`color-scheme`, DND, read-only Wi-Fi status) |
| `desktop.gui_input` | `VISION-009` | High | `POL-10` | RemoteDesktop portal + per-step/batch `ApprovalEngine` gate |
| `desktop.power_action` | `DESKTOP-011` | Critical | `POL-08` | `lock`, `suspend`, `reboot`, `shutdown` via explicit modal (`SCR-090`) |

### 4.4 Tauri 2 Native Responsibilities (`apps/desktop/src-tauri/`)
- **System Tray (`SCR-089`, `DESKTOP-014`):** Persistent `StatusNotifierItem` / AppIndicator menu showing live state, mic mute toggle, Voice Orb toggle, Offline Lock toggle, and `EMERGENCY STOP`.
- **Global Shortcuts (`DESKTOP-013`, `UI-004`):** Registers `Ctrl+Space` (Push-to-Talk), `Ctrl+K` (Command Palette `SCR-088`), and `Ctrl+Shift+Escape` (Emergency Stop `SEC-011`) via `ashpd` GlobalShortcuts portal on Wayland or X11 key grabs.
- **Native Portal Bridge:** Invokes `org.freedesktop.portal.*` where window handles (`parent_window` XDG activation/export) are required by GNOME Shell.

---

## 5. Data Flow & Capability Routing

```mermaid
flowchart TD
    Agent["AgentOrchestrator / UI"] -->|"Tool Call (Pydantic Args)"| Registry["ToolRegistry (SEC-002)"]
    Registry -->|"Check Lockdown"| EStop{"Emergency Stop Active?"}
    EStop -->|"Yes"| ErrLock["ERR_SEC_EMERGENCY_STOP_ACTIVE (409)"]
    EStop -->|"No"| Policy["PolicyEngine (PERMISSION-MATRIX)"]
    Policy -->|"High / Critical"| Approval["ApprovalEngine + SCR-090 Modal"]
    Approval -->|"Rejected / Expired"| ErrDenied["ERR_SEC_APPROVAL_REQUIRED / Denied"]
    Approval -->|"Approved"| Detector["DisplayServerDetector"]
    Policy -->|"Low / Medium Allowed"| Detector
    Detector -->|"XDG_SESSION_TYPE=wayland"| Wayland["WaylandPortalAdapter (XDG Portal + D-Bus + AT-SPI)"]
    Detector -->|"XDG_SESSION_TYPE=x11"| X11["X11DesktopAdapter (python-xlib/EWMH + AT-SPI)"]
    Wayland -->|"Unsupported Op (e.g. silent move)"| Unsupported["ERR_OS_CAPABILITY_UNSUPPORTED (501)"]
    Wayland -->|"Portal Cancelled"| PortalDenied["ERR_OS_PORTAL_DENIED (403)"]
    Wayland -->|"Success"| Audit["AuditLogger (audit_logs)"]
    X11 -->|"Success"| Audit
```

---

## 6. Error Handling

Every desktop failure maps to a canonical envelope from [API-ERROR-CATALOG.md](../07-api/API-ERROR-CATALOG.md):
- **`ERR_OS_PORTAL_DENIED` (`403`, recoverable):** User dismissed or cancelled an XDG Desktop Portal consent dialog (`Screenshot`, `ScreenCast`, `RemoteDesktop`, `GlobalShortcuts`). Surfaces a clear non-blocking permission card (`UI-008`) without retrying in a tight loop.
- **`ERR_OS_CAPABILITY_UNSUPPORTED` (`501`, recoverable):** Current display server or desktop environment lacks the requested primitive (e.g., silent cross-app window repositioning on stock GNOME 46 Wayland). The agent receives exact capability flags so it informs the user truthfully instead of fabricating success.
- **`ERR_SEC_APP_EXCLUDED` (`403`, recoverable):** Active or target application matches `approved_applications.is_vision_excluded = 1` (`VISION-010`). Capture and vision inference abort immediately.
- **`ERR_SEC_APPROVAL_REQUIRED` (`403`, recoverable) / `ERR_SEC_POLICY_DENIED` (`403`, non-recoverable):** Action gated by `POL-05`/`POL-08`/`POL-10` or explicitly prohibited (`POL-04`).
- **`ERR_RES_TIMEOUT` (`408`, recoverable):** Portal dialog or D-Bus call exceeded its bounded timeout (`30s` default per `SEC-009`).

---

## 7. Security & Performance Considerations

### Security
- **Non-Root Enforcement (`SEC-001`):** Backend and Tauri refuse startup if `euid == 0`; all D-Bus calls target the user session bus (`DBUS_SESSION_BUS_ADDRESS`) or safe unprivileged `org.freedesktop.login1` / `UPower` system bus interfaces.
- **No Portal Bypasses (`SEC-013`):** Never manipulates compositor private sockets, `GNOME Shell Eval` D-Bus (`org.gnome.Shell.Eval` is locked down in modern GNOME), or `/dev/uinput` without explicit user-granted portal sessions.
- **Clipboard Privacy (`DESKTOP-005`, `SEC-014`):** `desktop.clipboard_read` runs secret-pattern detection (API keys, private key headers, JWTs) and redacts or warns before inserting into LLM context; UI displays a transient indicator when JARVIS reads/writes the clipboard.
- **Audit Trail (`SEC-012`):** Every app launch/close, screenshot, clipboard write, GUI input step, and power action appends an entry to `audit_logs` with redacted arguments and correlation ID.

### Performance
- **Cached Capability Probes:** `DisplayServerDetector` caches static session capabilities at startup and updates monitor geometry only on D-Bus/RandR display-change signals (`PERF-003` idle CPU `< 2%`).
- **Bounded Buffers (`SEC-009`):** Clipboard image reads and screenshot transfers enforce maximum byte bounds (`10 MB` cap before resizing/compression) and avoid retaining raw uncompressed bitmaps in memory.
- **Async Non-Blocking I/O (`PERF-005`):** All `dbus-next` calls, `xdg-open`/subprocess invocations (`shell=False`), and PipeWire queries execute asynchronously on the FastAPI event loop or bounded worker threads (`PERF-009`).

---

## 8. Edge Cases

1. **Missing `XDG_SESSION_TYPE` or Nested Compositor:** When running inside a headless CI container or nested session (`WAYLAND_DISPLAY` + `DISPLAY` both set in XWayland), `DisplayServerDetector` checks `XDG_SESSION_TYPE` first, then `WAYLAND_DISPLAY`, then `DISPLAY`, falling back to `HeadlessNoopAdapter` in unit/integration tests (`TEST-002`).
2. **Wayland App Exclusion Verification:** If GNOME Wayland prevents reading the active third-party window title (`POC-03`), `AppExclusionGuard` fails safe on portal screen captures by warning the user or requiring explicit window selection in the portal picker rather than silently capturing excluded apps.
3. **Rapid Power Action Double-Trigger:** `ApprovalEngine` deduplicates concurrent `desktop.power_action` requests and enforces `SCR-090` modal confirmation (`POL-08`) with Emergency Stop preemption.
4. **DND / Focus Mode Interaction:** When `Focus Mode` (`PROD-007`, `SCR-076`) is active, low-priority `desktop.notify` calls are queued in `SCR-009` instead of popping GNOME banners, whereas `Critical` approval alerts (`SCR-090`) and `Emergency Stop` notices always surface.

---

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-DESKTOP-01`, `AC-DESKTOP-02`, `AC-DESKTOP-03`, `AC-VISION-01`, `AC-SEC-01` in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Test Coverage (`TEST-001`–`TEST-004`):**
  - Unit tests mocking `PlatformDesktopAdapter` ports verify `ToolRegistry` schema validation, `EmergencyStop` lockdown checks, and capability flag propagation.
  - Integration tests verify `PATCH /api/v1/desktop/apps/{app_id}`, `GET /api/v1/desktop/apps`, and `POST /api/v1/approvals/{approval_id}/decision` against temporary SQLite DBs.
  - Phase 0 `POC-03` validates GNOME 46 Wayland vs. X11 behaviors on target Ubuntu 24.04 hardware.

---

## 10. Related Documents

- [LINUX-INTEGRATION.md](LINUX-INTEGRATION.md) | [WAYLAND-INTEGRATION.md](WAYLAND-INTEGRATION.md) | [X11-INTEGRATION.md](X11-INTEGRATION.md) | [APPLICATION-MANAGEMENT.md](APPLICATION-MANAGEMENT.md) | [FILE-MANAGEMENT.md](FILE-MANAGEMENT.md) | [BROWSER-AUTOMATION.md](BROWSER-AUTOMATION.md) | [SYSTEM-MONITORING.md](SYSTEM-MONITORING.md) | [CROSS-PLATFORM-STRATEGY.md](CROSS-PLATFORM-STRATEGY.md)
- [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | [APPROVAL-ENGINE.md](../09-security/APPROVAL-ENGINE.md) | [ADR-007-CROSS-PLATFORM.md](../15-decisions/ADR-007-CROSS-PLATFORM.md)
