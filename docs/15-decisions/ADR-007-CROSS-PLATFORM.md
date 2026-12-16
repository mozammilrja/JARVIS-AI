# ADR-007: Cross-Platform Adapter Strategy & Wayland/X11 Dual Support

**Version:** 1.0.0 | **Status:** Accepted | **Date:** 2026-12-16

---

## 1. Context

Ubuntu 24.04 LTS defaults to GNOME on **Wayland**, which isolates windows, restricts global input injection, and requires **XDG Desktop Portals** for screenshots, screencasts, and remote input—unlike **X11**, which permits direct window/root access. Additionally, JARVIS AI must support future **Windows** and **macOS** ports without rewriting core logic.

## 2. Alternatives Considered

- **X11-Only Assumption:** Fails for the majority of Ubuntu 24.04 GNOME users running Wayland; forcing users onto X11 degrades UX and security.
- **Wayland-Only Hardcoding:** Breaks users on X11 sessions (e.g., legacy NVIDIA setups or multi-monitor X11 preferences) and couples core services to Linux D-Bus types.
- **Capability-Driven `PlatformDesktopAdapter` Interface:** Core agents invoke OS-agnostic interfaces (`WindowControlPort`, `ScreenCapturePort`, `InputAutomationPort`, `AudioDevicePort`, `KeyringPort`). At startup, `DisplayServerDetector` selects the Wayland (`XDG Portal + D-Bus + AT-SPI`), X11 (`EWMH/xdotool/Xlib + AT-SPI`), or future Windows/macOS implementation.

## 3. Selected Approach

Implement a **Capability-Driven `PlatformDesktopAdapter`** with **Wayland XDG Desktop Portal** as primary Linux backend, **X11** as full parity fallback, and strict compliance with OS consent boundaries (`SEC-013`).

## 4. Rationale

- Respects Wayland's security guarantees cleanly—never attempting undocumented hacks or privilege escalation (`VISION-010`, `SEC-013`).
- Surfaces exact runtime capability flags to agents and UI (e.g., if GNOME Wayland denies silent window repositioning without a shell extension, `DesktopAgent` reports the exact limitation honestly instead of crashing).
- Keeps 90%+ of Python/React code completely OS-independent for future Windows/macOS expansion.

## 5. Trade-offs & Risks

- **Risk (`POC-03`):** On stock GNOME 46 Wayland, programmatic window move/resize and cross-app active-window introspection are intentionally restricted without user portal consent or an optional GNOME Shell helper.
- **Mitigation:** Document exact Wayland vs. X11 capability matrices ([WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md), [X11-INTEGRATION.md](../04-desktop/X11-INTEGRATION.md)) and validate portal restore tokens (`RestoreToken`) in Phase 0 (`PHASE-00-POC.md`).

## 6. Future Migration Strategy

Adding Windows 11 (`WinRT`/`UIAutomation`/`CredentialManager`) or macOS (`Accessibility API`/`ScreenCaptureKit`/`Keychain`) requires implementing only the platform adapter package (`apps/backend/adapters/platform/{win32,darwin}`) and Tauri platform features.

## 7. Related Documents

- [CROSS-PLATFORM-STRATEGY.md](../04-desktop/CROSS-PLATFORM-STRATEGY.md) | [WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md) | [X11-INTEGRATION.md](../04-desktop/X11-INTEGRATION.md)
