# Desktop Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify the Tauri 2 Rust shell architecture, multi-window management, system tray, global shortcut orchestration, OS keyring integration, and Linux GNOME Wayland/X11 native boundaries.

## 2. Tauri 2 Window & Shell Topology

| Window ID | Route / Entry | Behavior & Capabilities | Mapped Screen |
| :--- | :--- | :--- | :--- |
| `main` | `index.html` (`/` routes) | Primary resizable desktop window (`1280x800` default, `1024x700` min), close-to-tray option | `SCR-001`–`SCR-086`, `SCR-088` |
| `voice-orb` | `orb.html` | Compact floating always-on-top frameless widget (`96x96` idle, expands for waveform/transcript); click-through idle margin | `SCR-087` |
| `approval-hud` | `approval.html` (or overlay modal) | Urgent modal focus window triggered on `High`/`Critical` approval requests when main window is minimized | `SCR-090` |

## 3. Rust Native Capabilities (`src-tauri`)

```mermaid
flowchart LR
    React["React UI"] -->|"Tauri IPC invoke()"| Rust["Tauri 2 Rust Core"]
    Rust --> Keyring["keyring / libsecret (OS Keyring)"]
    Rust --> Tray["System Tray (StatusNotifierItem / AppIndicator)"]
    Rust --> Hotkey["Global Shortcuts (Portal / X11)"]
    Rust --> Sidecar["Python FastAPI Sidecar Supervisor"]
    Rust --> Portal["ashpd (XDG Desktop Portal Bridge)"]
```

- **Sidecar Supervision:** Launches Python backend, receives `{"port": N}` readiness line over stdout, injects 256-bit session token via stdin pipe, and delivers session credentials to the frontend strictly in memory via `get_backend_connection()` Tauri command.
- **Tauri v2 Capabilities ACL:** Restricts window origins strictly to `tauri://localhost` (or Vite dev server) and scopes filesystem/shell plugins to zero arbitrary shell commands (`SEC-003`).
- **Wayland vs. X11 Fallback:** Uses `ashpd` (Rust XDG Portal client) for GlobalShortcuts and ScreenCast tokens where GNOME Wayland restricts X11-style grabs; falls back to X11 shortcut/window calls when `XDG_SESSION_TYPE=x11`.

## 4. Error Handling, Performance & Edge Cases

- **WebKitGTK DMA-BUF Edge Case:** On Linux NVIDIA/Wayland configurations experiencing blank WebKitGTK rendering, startup wrapper checks environment flags and documents `WEBKIT_DISABLE_DMABUF_RENDERER=1` fallback (`TROUBLESHOOTING.md`), validated in Phase 0 (`POC-01`).
- **Tray Missing on GNOME:** Ubuntu 24.04 includes `gnome-shell-extension-appindicator`; if disabled, Tauri surfaces non-blocking notice and provides in-app taskbar controls.

## 5. Related Documents

- [ADR-002-TAURI.md](../15-decisions/ADR-002-TAURI.md) | [WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md) | [X11-INTEGRATION.md](../04-desktop/X11-INTEGRATION.md) | [VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md)
