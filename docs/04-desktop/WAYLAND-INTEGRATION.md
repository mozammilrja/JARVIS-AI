# Wayland Integration — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify JARVIS AI's primary Linux desktop backend for **Ubuntu 24.04 LTS GNOME 46 on Wayland** (`ADR-007`, `POC-03`). This document defines exact XDG Desktop Portal protocols, consent flows, `RestoreToken` persistence, and honest compositor security boundaries—ensuring JARVIS respects Wayland isolation (`SEC-013`) and never attempts undocumented hacks or portal bypasses.

---

## 2. Scope

### In Scope
- XDG Desktop Portal integration (`org.freedesktop.portal.Desktop`) for:
  - `org.freedesktop.portal.Screenshot` (`DESKTOP-006`, `POL-09`)
  - `org.freedesktop.portal.ScreenCast` (`RestoreToken` session persistence, `VISION-001`)
  - `org.freedesktop.portal.RemoteDesktop` (`NotifyPointer*`, `NotifyKeyboard*`, `VISION-009`, `POL-10`)
  - `org.freedesktop.portal.GlobalShortcuts` (`Ctrl+Space`, `Ctrl+K`, `Ctrl+Shift+Escape`, `DESKTOP-013`)
- Display geometry & DPI scale detection via `org.gnome.Mutter.DisplayConfig` (read-only Session D-Bus) (`DESKTOP-012`).
- Wayland window/overlay behavior for Tauri 2 (`voice-orb` `SCR-087`, `approval-hud` `SCR-090`) (`POC-01`).
- Explicit documentation of unsupported cross-app window manipulation on stock GNOME Wayland (`DESKTOP-002`, `VISION-004`).

### Out of Scope
- Any portal bypass technique (e.g., enabling GNOME `unsafe-mode`, calling `org.gnome.Shell.Eval`, writing directly to `/dev/uinput` as root, or LD_PRELOAD injection).
- Non-portal `wlroots`-only protocols (`wlr-screencopy`, `wlr-foreign-toplevel-management`) as primary dependencies, because Ubuntu 24.04 GNOME Mutter does **not** implement `wlr-*` protocols.

---

## 3. Dependencies

| Dependency | Interface / Crate / Package | Purpose | Reference |
| :--- | :--- | :--- | :--- |
| **Portal Daemons** | `xdg-desktop-portal` + `xdg-desktop-portal-gnome` | Standard Ubuntu 24.04 GNOME portal implementation | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) |
| **Rust Portal Client** | `ashpd` (via Tauri `src-tauri`) | Native window-handle-bound portal requests & GlobalShortcuts | [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) |
| **Python D-Bus Client** | `dbus-next` | Backend portal session orchestration, Mutter DisplayConfig read | [LINUX-INTEGRATION.md](LINUX-INTEGRATION.md) |
| **Media Pipeline** | PipeWire + GStreamer / `pipewire-python` | Consuming `ScreenCast` PipeWire node stream frames | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) |
| **Phase 0 Gate** | `POC-01`, `POC-03` | Empirically validates transparent orb & portal tokens on GNOME 46 | [ADR-007-CROSS-PLATFORM.md](../15-decisions/ADR-007-CROSS-PLATFORM.md) |

---

## 4. GNOME 46 Wayland Security Boundaries (Honest Capability Matrix)

Wayland enforces strict process isolation: applications cannot inspect arbitrary windows, warp the cursor, read global keystrokes, or capture pixels silently without compositor/portal consent.

| Capability | Requirement | Stock GNOME 46 Wayland Reality | JARVIS Behavior |
| :--- | :--- | :--- | :--- |
| **Fullscreen / Window / Region Screenshot** | `DESKTOP-006` | Supported via `portal.Screenshot` (interactive picker or consent dialog) or `ScreenCast` PipeWire stream with `RestoreToken`. | Invokes `Screenshot` portal; handles user cancellation via `ERR_OS_PORTAL_DENIED`. |
| **GUI Click / Type Automation** | `VISION-009` | Supported **only** after user grants `RemoteDesktop` + `ScreenCast` portal consent session (`SelectDevices`). | Prompts portal consent + per-step/batch `ApprovalEngine` (`POL-10`). |
| **Global Shortcuts (`Ctrl+Space`, `Ctrl+Shift+Escape`)** | `DESKTOP-013` | `GlobalShortcuts` portal (`v1`) requires `xdg-desktop-portal-gnome` support; on GNOME 46, portal support may be partial or require GNOME Settings shortcut fallback. | Registers via `ashpd::desktop::global_shortcuts`; if unsupported by portal backend, guides user in `SCR-083` to bind custom GNOME shortcut invoking `jarvis-cli trigger` / local IPC. |
| **Multi-Monitor Geometry & DPI Scaling** | `DESKTOP-012` | Supported read-only via `org.gnome.Mutter.DisplayConfig.GetCurrentState()`. | Accurately returns monitor names, logical coordinates, scale factors, and primary display. |
| **List / Focus / Move / Resize Third-Party Windows** | `DESKTOP-002` | **Intentionally restricted** on stock GNOME Wayland. Applications cannot enumerate, move, resize, or tile other apps' windows via standard Wayland protocols. | `supports_window_reposition = False`. Returns `ERR_OS_CAPABILITY_UNSUPPORTED` honestly (`ADR-007`) unless user explicitly installs an optional, opt-in GNOME Shell extension. |
| **Active Window Title / App ID Introspection** | `VISION-004` | **Restricted** for third-party windows on stock GNOME Wayland (except own windows or accessible apps exposing AT-SPI2 focus events). | Reads AT-SPI2 focus where accessible; if unavailable, `AppExclusionGuard` (`VISION-010`) prompts explicit user window selection in Portal rather than guessing. |
| **Always-on-Top Floating Orb (`SCR-087`)** | `UI-002` | Wayland clients cannot programmatically set global screen coordinates (`x, y`) or force always-on-top over all apps via standard `xdg-shell` (`POC-01`). | Validates Tauri window behavior in `POC-01`; supports user-positioned window or GNOME window rules, and falls back gracefully if compositor constrains placement. |

---

## 5. Component Responsibilities & Portal Flows

### 5.1 `WaylandDesktopAdapter` (`apps/backend/src/jarvis/desktop/wayland/adapter.py`)
Implements `PlatformDesktopAdapter` (`CROSS-PLATFORM-STRATEGY.md`) with exact runtime `DesktopCapabilities` flags:
- `display_server = "wayland"`
- `supports_portal_screenshot = True`
- `supports_screencast_restore_token = True`
- `supports_remote_input = True` (subject to active `RemoteDesktop` portal grant)
- `supports_display_geometry = True`
- `supports_window_reposition = False` (unless verified optional GNOME Shell helper is installed & enabled)
- `supports_active_window_metadata = False` (partial via AT-SPI2 only)

### 5.2 XDG Portal Screenshot & ScreenCast (`DESKTOP-006`, `SEC-013`)
1. **Single-Shot Screenshot (`org.freedesktop.portal.Screenshot`):**
   - Backend (or Tauri `ashpd` with parent window handle `wayland:<exported_handle>`) calls `Screenshot(parent_window, options={"interactive": True/False, "modal": True})`.
   - Portal shows GNOME's native screenshot/permission prompt; user approves or cancels.
   - On `response == 0`, portal returns a `file://` URI in `/run/user/$UID/` or `~/Pictures/`; JARVIS reads and copies it into managed app capture storage (if opt-in `screen_captures` is enabled) or RAM buffer for one-shot analysis (`VISION-001`).
   - On `response == 1` (cancelled) or `2` (other failure), adapter raises `PortalDeniedError` -> `ERR_OS_PORTAL_DENIED`.
2. **Persistent ScreenCast Session (`RestoreToken`):**
   - Calls `CreateSession` -> `SelectSources(types=MONITOR|WINDOW, persist_mode=2)` -> `Start(parent_window)`.
   - Portal issues a `restore_token` string upon user consent.
   - JARVIS stores `restore_token` securely in GNOME Keyring (`SEC-006`)—never plaintext SQLite—so subsequent user-initiated captures within the same desktop session avoid repeated picker dialogs while remaining revocable at any time in `SCR-030` or GNOME Privacy Settings.

### 5.3 RemoteDesktop Input Automation (`VISION-009`, `POL-10`)
- Opens a combined `RemoteDesktop` + `ScreenCast` portal session (`SelectDevices(KEYBOARD | POINTER)` -> `Start`).
- Every individual or batched click/key action still passes through `ApprovalEngine` (`POL-10`, `High`, `SCR-090`) **in addition** to the OS portal session.
- Closing the portal session handle or triggering `EmergencyStop` (`Ctrl+Shift+Escape`) immediately terminates `RemoteDesktop` session permissions (`Close()`).

### 5.4 Wayland vs. X11 Capability Routing Diagram

```mermaid
flowchart TD
    Req["Desktop Action Request"] --> Detect["DisplayServerDetector"]
    Detect -->|"Wayland"| CapCheck{"Check Wayland Capabilities"}
    Detect -->|"X11"| X11Flow["Route to X11DesktopAdapter (EWMH/Xlib)"]

    CapCheck -->|"Screenshot / ScreenCast"| PortalShot["XDG Portal Screenshot / ScreenCast"]
    PortalShot -->|"Consent Granted + RestoreToken"| Success["Return Image + Store Token in Keyring"]
    PortalShot -->|"User Cancelled"| Denied["ERR_OS_PORTAL_DENIED (403)"]

    CapCheck -->|"GUI Click / Type"| PortalRD["XDG RemoteDesktop Portal + POL-10 Approval"]
    CapCheck -->|"Display Layout"| Mutter["org.gnome.Mutter.DisplayConfig (Read-Only)"]
    CapCheck -->|"Move/Resize Other App Window"| HonestDeny["ERR_OS_CAPABILITY_UNSUPPORTED (501)<br/>Report GNOME Wayland Restriction"]
```

---

## 6. Error Handling

- **Portal Cancellation (`response == 1`):** Mapped to `ERR_OS_PORTAL_DENIED` (`403`, recoverable). UI displays the standard Permission State (`UI-008`) explaining why GNOME denied capture and offers a `"Retry Consent"` button.
- **Invalidated `RestoreToken`:** GNOME invalidates restore tokens across certain upgrades, monitor topology changes, or user revocation. Adapter catches invalid token errors, deletes the stale token from GNOME Keyring, and transparently initiates a fresh interactive `Start()` prompt.
- **Unsupported Window Management (`DESKTOP-002`):** Returns `ERR_OS_CAPABILITY_UNSUPPORTED` (`501`) with `details: {"compositor": "gnome-wayland", "reason": "Cross-app window repositioning restricted by Wayland protocol"}` so the LLM never hallucinates that a window was moved.
- **Mutter D-Bus Timeout:** Falls back to `Gdk.Display` / Tauri monitor APIs (`app.available_monitors()`) if `org.gnome.Mutter.DisplayConfig` is unavailable.

---

## 7. Security & Performance Considerations

### Security
- **Zero Portal Bypasses (`SEC-013`):** No `unsafe-mode`, no `gdbus call --dest org.gnome.Shell`, no XWayland spoofing.
- **Keyring-Protected `RestoreToken` (`SEC-006`):** `ScreenCast` and `RemoteDesktop` restore tokens grant ongoing screen/input access once approved; therefore they are stored exclusively in GNOME Keyring (`libsecret`) and revocable with one click in `SCR-030`.
- **Excluded App Protection (`VISION-010`):** When GNOME Wayland prevents reliable background active-window identification, JARVIS notifies the user in `SCR-030` and enforces interactive window/region selection or explicit user confirmation before capturing, never silently snapping full desktops when an excluded app might be visible.

### Performance
- **Single-Frame PipeWire Drain:** When capturing a frame from an active `ScreenCast` PipeWire stream, GStreamer/PipeWire pulls one buffer on demand rather than encoding continuous 60 FPS video in the background, keeping idle CPU `< 2%` (`PERF-003`).
- **Native `ashpd` Handle Export:** Passing a valid `parent_window` XDG handle ensures GNOME attaches the consent dialog smoothly over the JARVIS window without focus-stealing glitches.

---

## 8. Edge Cases

1. **GNOME 46 `GlobalShortcuts` Portal Availability (`POC-03`):** If Ubuntu 24.04's `xdg-desktop-portal-gnome` version does not expose `org.freedesktop.portal.GlobalShortcuts` or rejects registration, `WaylandDesktopAdapter` sets `supports_global_shortcuts = False` and `SCR-083` displays step-by-step GNOME Keyboard Shortcut registration instructions (`Super`/`Ctrl` binding calling `jarvis-trigger --action ptt|palette|estop`).
2. **Fractional Scaling (`125%`, `150%`, `200%`):** `Mutter.DisplayConfig` reports logical vs. physical scale (`scale: float`); `WaylandDesktopAdapter` normalizes coordinates consistently before passing regions to `ScreenCapturePort` or `RemoteDesktop`.
3. **WebKitGTK DMA-BUF Blank Window on NVIDIA + Wayland (`POC-01`):** Tauri startup script checks NVIDIA Wayland environment and documents/applies `WEBKIT_DISABLE_DMABUF_RENDERER=1` fallback if WebKitGTK surface fails to composite (`DESKTOP-ARCHITECTURE.md`).
4. **Multiple Monitors with Different Scales:** `Mutter.DisplayConfig` per-monitor `logical_monitors` array is parsed instead of assuming uniform DPI (`DESKTOP-012`).

---

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-DESKTOP-03` (Wayland `org.freedesktop.portal.Screenshot` invocation and user-cancel handling) in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Phase 0 Proof-of-Concept (`POC-01`, `POC-03`):** Verify transparent Tauri orb behavior, `Screenshot`/`ScreenCast` `RestoreToken`, `RemoteDesktop` session, and `GlobalShortcuts` capability probe on Ubuntu 24.04 GNOME 46 Wayland before Phase 4 implementation.
- **Automated Tests (`TEST-001`, `TEST-002`):** Unit tests mock D-Bus portal responses (`response=0`, `response=1`, invalid `restore_token`, missing `GlobalShortcuts` interface) and verify exact error envelopes and Keyring storage calls.

---

## 10. Related Documents

- [COMPUTER-CONTROL.md](COMPUTER-CONTROL.md) | [LINUX-INTEGRATION.md](LINUX-INTEGRATION.md) | [X11-INTEGRATION.md](X11-INTEGRATION.md) | [CROSS-PLATFORM-STRATEGY.md](CROSS-PLATFORM-STRATEGY.md)
- [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) | [ADR-007-CROSS-PLATFORM.md](../15-decisions/ADR-007-CROSS-PLATFORM.md) | [DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md)
