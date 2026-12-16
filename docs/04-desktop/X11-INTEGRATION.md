# X11 Integration — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify JARVIS AI's full-parity Linux desktop backend for **Ubuntu 24.04 X11 (`Xorg`) sessions** (`ADR-007`), covering EWMH (`_NET_WM_*`) window management, multi-monitor RandR geometry, native screenshot capture, X11 global hotkey grabs, active-window metadata inspection, and consent-gated GUI input automation (`DESKTOP-002`, `DESKTOP-006`, `DESKTOP-012`, `DESKTOP-013`, `VISION-004`, `VISION-009`, `VISION-010`).

---

## 2. Scope

### In Scope
- `X11DesktopAdapter` implementing `PlatformDesktopAdapter` when `XDG_SESSION_TYPE=x11` (and `DISPLAY` is active).
- Full EWMH window enumeration, focus, move, resize, minimize, maximize, tile, and virtual workspace switching (`DESKTOP-002`).
- Accurate active window `WM_CLASS`, `_NET_WM_PID`, and `_NET_WM_NAME` inspection for `AppExclusionGuard` (`VISION-004`, `VISION-010`).
- Multi-monitor layout & DPI/scaling inspection via `XRandR` / `python-xlib` (`DESKTOP-012`).
- Fullscreen, window, and region screenshot capture via X11 `XGetImage` / `mss` or `ImageMagick`/`scrot` fallback (`DESKTOP-006`), gated by `POL-09` and excluded-app checks.
- Global keyboard shortcut grabs (`Ctrl+Space`, `Ctrl+K`, `Ctrl+Shift+Escape`) via Tauri / X11 `XGrabKey` (`DESKTOP-013`).
- Consent-gated mouse/keyboard automation (`XTest` / `xdotool` allowlisted with `shell=False`) strictly behind `POL-10` (`High` approval) (`VISION-009`).

### Out of Scope
- Running X11 tools (`xdotool`, `xprop`, `wmctrl`) against non-XWayland native Wayland windows when `XDG_SESSION_TYPE=wayland` (routed instead to [WAYLAND-INTEGRATION.md](WAYLAND-INTEGRATION.md)).
- Keylogging or capturing global keyboard input outside explicitly registered hotkeys (`SEC-013`).

---

## 3. Dependencies

| Dependency | Package / Interface | Purpose | Reference |
| :--- | :--- | :--- | :--- |
| **X11 Python Bindings** | `python-xlib` (EWMH, RandR, XTest) | Pure-Python X11 protocol client without shell-out overhead | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) |
| **Optional CLI Fallbacks** | `/usr/bin/xdotool`, `/usr/bin/wmctrl` (allowlisted, `shell=False`) | Verified fallback if EWMH atom edge cases occur | [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md) |
| **Accessibility** | `pyatspi` (AT-SPI2) | UI element bounding boxes & labels (`VISION-005`) | [LINUX-INTEGRATION.md](LINUX-INTEGRATION.md) |
| **Tauri X11 Shell** | `global-hotkey` / `tauri-plugin-global-shortcut` | Native X11 `XGrabKey` shortcut registration & transparent orb | [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) |
| **Policies & Security** | `POL-05`, `POL-09`, `POL-10`, `SEC-003`, `SEC-013` | Risk tiers, `shell=False`, consent boundaries | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) |

---

## 4. Component Responsibilities

### 4.1 `X11DesktopAdapter` (`apps/backend/src/jarvis/desktop/x11/adapter.py`)
Selected by `DisplayServerDetector` when `XDG_SESSION_TYPE=x11`. Exposes full runtime `DesktopCapabilities`:
- `display_server = "x11"`
- `supports_portal_screenshot = False` (uses native X11 capture with in-app consent & `VISION-010` enforcement)
- `supports_remote_input = True` (via XTest + mandatory `POL-10` `ApprovalEngine` gate)
- `supports_display_geometry = True`
- `supports_window_reposition = True`
- `supports_active_window_metadata = True`
- `supports_global_shortcuts = True`

### 4.2 EWMH Window & Workspace Control (`DESKTOP-002`)
Uses `python-xlib` (`Xlib.display.Display`, EWMH atoms) to perform deterministic window operations:
- **List Windows:** Queries `_NET_CLIENT_LIST`, resolving each window's `window_id` (hex XID), `_NET_WM_NAME` / `WM_NAME`, `WM_CLASS` (`instance`, `class`), `_NET_WM_PID`, `_NET_WM_DESKTOP`, geometry `(x, y, width, height)`, and state (`_NET_WM_STATE_HIDDEN`, `_NET_WM_STATE_MAXIMIZED_VERT/HORZ`).
- **Focus Window:** Sends `_NET_ACTIVE_WINDOW` client message to the root window with `source_indication=2` (pager/assistant) and raises the window.
- **Move / Resize / Tile:** Computes target coordinates inside the active monitor's `_NET_WORKAREA` (respecting GNOME top bar and dock insets!), clears maximized flags if necessary via `_NET_WM_STATE`, and sends `_NET_MOVERESIZE_WINDOW` for left/right/quadrant tiling.
- **Minimize / Maximize:** Sends `WM_CHANGE_STATE` (`IconicState`) to minimize, or `_NET_WM_STATE` toggle for `_NET_WM_STATE_MAXIMIZED_VERT` + `_NET_WM_STATE_MAXIMIZED_HORZ`.
- **Switch Workspace:** Queries `_NET_NUMBER_OF_DESKTOPS` and sends `_NET_CURRENT_DESKTOP` client message to root window.

### 4.3 Active App Metadata & Exclusion Guard (`VISION-004`, `VISION-010`)
- Reads `_NET_ACTIVE_WINDOW` -> resolves `WM_CLASS`, `_NET_WM_NAME`, and `/proc/<_NET_WM_PID>/comm` (read-only).
- Before **any** X11 screenshot (`DESKTOP-006`), `AppExclusionGuard` checks both the active window and (for fullscreen captures) all visible un-minimized windows on the current workspace (`_NET_CLIENT_LIST`) against `approved_applications.is_vision_excluded = 1` and configured browser title exclusion patterns (e.g., banking tabs, KeePassXC, private/incognito windows).
- If any excluded window is visible/active, capture aborts immediately with `ERR_SEC_APP_EXCLUDED` (`403`).

### 4.4 X11 Screenshot Capture (`DESKTOP-006`, `POL-09`)
- **Fullscreen / Region:** Captures root window pixel buffer via X11 `SHM` / `XGetImage` (or `mss`), cropping cleanly to the validated `(x, y, w, h)` bounds inside virtual screen geometry.
- **Specific Window:** Reads target window bounding box (including frame extents `_NET_FRAME_EXTENTS`) and captures that rectangle, failing cleanly if the window is minimized (`IsViewable` check).
- **Visibility Guarantee (`SEC-013`):** Even though X11 lacks Wayland's OS portal dialog, JARVIS never silently captures screenshots in the background; captures occur only on explicit user action/chat request, show a visible capture flash/toast indicator, and honor `VISION-010` exclusions.

### 4.5 Multi-Monitor & DPI Geometry (`DESKTOP-012`)
- Queries `XRandR` (`Xlib.ext.randr.get_screen_resources_current` + `get_output_info` + `get_crtc_info`) for connected monitors, resolutions, offsets, primary output, and physical dimensions (`mm_width`/`mm_height`), combined with `Xft.dpi` from `RESOURCE_MANAGER` and GNOME `text-scaling-factor` to compute effective scale.

### 4.6 Global Shortcuts & Input Automation (`DESKTOP-013`, `VISION-009`)
- **Global Shortcuts:** Tauri registers `Ctrl+Space`, `Ctrl+K`, and `Ctrl+Shift+Escape` via X11 `XGrabKey` (ignoring `LockMask`/`NumLock` permutations cleanly).
- **GUI Input Automation (`XTest`):** `InputAutomationPort` uses `Xlib.ext.xtest.fake_input` (`MotionNotify`, `ButtonPress`/`Release`, `KeyPress`/`Release`) strictly **after** `ApprovalEngine` (`POL-10`, `High`) approves the exact coordinate/text step in `SCR-090`.

---

## 5. Data Flow

```mermaid
sequenceDiagram
    participant Agent as Agent / ToolRegistry
    participant Guard as AppExclusionGuard (VISION-010)
    participant X11 as X11DesktopAdapter (python-xlib)
    participant XServer as Xorg Display Server

    Agent->>X11: capture_screenshot(mode="fullscreen")
    X11->>XServer: Query _NET_CLIENT_LIST & _NET_ACTIVE_WINDOW
    XServer-->>X11: Window IDs, WM_CLASS, _NET_WM_NAME
    X11->>Guard: Check visible windows against is_vision_excluded
    alt Excluded App Visible (e.g. KeePassXC)
        Guard-->>Agent: ERR_SEC_APP_EXCLUDED (403) + AuditLog
    else Safe Workspace
        X11->>XServer: XGetImage / SHM Capture
        XServer-->>X11: Raw RGBA Frame
        X11-->>Agent: Saved Capture Path + Window Metadata
    end
```

---

## 6. Error Handling

- **`ERR_SEC_APP_EXCLUDED` (`403`, recoverable):** Raised whenever an excluded application (e.g., KeePassXC, banking window) is focused or visible in the target capture region.
- **`ERR_OS_CAPABILITY_UNSUPPORTED` (`501`, recoverable):** Raised if the X11 server disconnects (`DisplayConnectionError`), `XRandR` extension `< 1.2`, or `XTest` extension is disabled by Xorg config.
- **`ERR_RES_NOT_FOUND` (`404`, recoverable):** Target `window_id` closed before focus/move/capture executed (`BadWindow` caught cleanly without crashing Python process).
- **`ERR_VAL_INVALID_INPUT` (`422`, recoverable):** Out-of-bounds monitor coordinates, negative width/height, or invalid workspace index (`>= _NET_NUMBER_OF_DESKTOPS`).

---

## 7. Security & Performance Considerations

### Security
- **Full-Workspace Exclusion Check (`VISION-010`):** Unlike naive implementations that only check the focused window, `X11DesktopAdapter` inspects all mapped visible windows on the active workspace during fullscreen captures so an unfocused password manager window behind a terminal is never leaked to OCR/Vision LLMs.
- **No Background Keylogging (`SEC-013`):** Only explicitly configured hotkeys (`SCR-083`) are grabbed via `XGrabKey`; `XRecord` or `XInput2` raw keystroke sniffing is strictly forbidden.
- **Per-Step Input Gate (`POL-10`):** `XTest` synthetic input is classified `High` risk and paused at `ApprovalEngine` (`SCR-090`); Emergency Stop (`Ctrl+Shift+Escape`) cancels any queued input macro immediately (`SEC-011`).

### Performance
- **Persistent `Display` Handle & Event-Loop Offloading:** `python-xlib` socket I/O runs inside a dedicated bounded executor/thread (`asyncio.to_thread`) with a `5s` timeout (`SEC-009`) so X11 round-trips never block FastAPI's async loop (`PERF-005`).
- **Fast `XGetImage` Cropping:** Capturing only the requested window/region bounding rectangle reduces memory allocation and PNG compression latency compared to full-virtual-desktop captures on 4K multi-monitor setups.

---

## 8. Edge Cases

1. **X11 Grab Conflict (`BadAccess`):** If another application (e.g., GNOME Shell or a screen locker) holds an active `XGrabKeyboard` or grabs `Ctrl+Space`, `XGrabKey` fails with `BadAccess`. Tauri catches `BadAccess` gracefully, logs a warning, and displays the conflict in `SCR-083` so the user can rebind.
2. **CapsLock / NumLock / ScrollLock Modifiers on X11:** X11 treats `Mod2` (NumLock) and `Lock` (CapsLock) as distinct modifier masks; shortcut registration must register all 4 modifier mask combinations (`base`, `+Lock`, `+Mod2`, `+Lock+Mod2`) so hotkeys always trigger reliably.
3. **Window Closed Mid-Operation (`BadWindow`):** `python-xlib` raises `Xlib.error.BadWindow` asynchronously unless `display.sync()` is called; every mutating window call synchronizes errors cleanly and maps `BadWindow` to `ERR_RES_NOT_FOUND`.
4. **Minimized Window Capture:** On X11 without compositor redirection, `XGetImage` on a minimized/unmapped window fails with `BadMatch`. Adapter checks `map_state == IsViewable` first and returns an actionable error (`"Cannot capture minimized window"`).

---

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-VISION-01` (excluded app block), `AC-DESKTOP-01`, `AC-SEC-01` in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Test Strategy (`TEST-001`, `TEST-002`):**
  - Unit tests using mock `Xlib.display.Display` objects verify `_NET_WORKAREA` tiling math, `BadWindow`/`BadAccess` error mapping, and `AppExclusionGuard` multi-window checks.
  - Optional `Xvfb` (virtual framebuffer X server) headless integration test in CI validates real EWMH `python-xlib` window creation, listing, moving, and `XGetImage` capture without requiring physical hardware.

---

## 10. Related Documents

- [COMPUTER-CONTROL.md](COMPUTER-CONTROL.md) | [LINUX-INTEGRATION.md](LINUX-INTEGRATION.md) | [WAYLAND-INTEGRATION.md](WAYLAND-INTEGRATION.md) | [CROSS-PLATFORM-STRATEGY.md](CROSS-PLATFORM-STRATEGY.md)
- [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) | [ADR-007-CROSS-PLATFORM.md](../15-decisions/ADR-007-CROSS-PLATFORM.md) | [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md)
