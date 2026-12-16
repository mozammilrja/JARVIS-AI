# Cross-Platform Strategy — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define how JARVIS AI keeps its core (agents, memory, API, UI, security policy) OS-independent. All OS-specific behavior is isolated behind the capability-driven `PlatformDesktopAdapter` ports selected in [ADR-007](../15-decisions/ADR-007-CROSS-PLATFORM.md). This document also lays out the adapter plan for other Linux desktops, Windows 11, and macOS 14+. Ubuntu 24.04 LTS GNOME (Wayland/X11) remains the only Tier-1 target for 1.0. Every future port must keep the same security invariants (`SEC-001`, `SEC-003`, `SEC-004`, `SEC-006`, `SEC-013`).

---

## 2. Scope

### In Scope
- Platform support tiers and the promotion criteria between them.
- Port interface inventory and per-OS implementation mapping.
- Capability-flag contract consumed by agents and UI.
- Packaging, autostart, secrets, path-safety, and CI differences per OS.
- Repository layout for adapters (Python + Rust `cfg` gating).

### Out of Scope
- Mobile (Android/iOS) and web-hosted deployments (contradicts [ADR-001](../15-decisions/ADR-001-LOCAL-FIRST.md)).
- Implementing any non-Ubuntu adapter before Ubuntu 1.0 is `VERIFIED` (see [IMPLEMENTATION-ROADMAP.md](../14-roadmap/IMPLEMENTATION-ROADMAP.md)).

---

## 3. Dependencies

| Dependency | Purpose | Reference |
| :--- | :--- | :--- |
| **Architecture Decision** | Capability-driven `PlatformDesktopAdapter`, Wayland primary, X11 parity | [ADR-007-CROSS-PLATFORM.md](../15-decisions/ADR-007-CROSS-PLATFORM.md) |
| **Port Definitions** | `WindowControlPort`, `ScreenCapturePort`, `InputAutomationPort`, `AudioDevicePort`, `SystemControlPort` | [COMPUTER-CONTROL.md](COMPUTER-CONTROL.md) |
| **Linux Adapters** | Wayland portal adapter, X11 adapter, shared D-Bus layer | [WAYLAND-INTEGRATION.md](WAYLAND-INTEGRATION.md), [X11-INTEGRATION.md](X11-INTEGRATION.md), [LINUX-INTEGRATION.md](LINUX-INTEGRATION.md) |
| **Desktop Shell** | Tauri 2 (WebKitGTK / WebView2 / WKWebView) | [ADR-002-TAURI.md](../15-decisions/ADR-002-TAURI.md), [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) |
| **Product Scope** | Future Windows 11, macOS 14+, Fedora/Arch | [PRODUCT-SCOPE.md](../01-product/PRODUCT-SCOPE.md) |

---

## 4. Platform Support Tiers

| Tier | Platforms | Commitment | CI |
| :--- | :--- | :--- | :--- |
| **Tier 1 (1.0)** | Ubuntu 24.04 LTS `amd64`, GNOME 46, Wayland + X11 | Full feature set. Every acceptance criterion must pass. Packaged as `.deb` + `.AppImage`. | Every PR (`ubuntu-24.04` runners) + Phase 0/10 hardware validation |
| **Tier 2 (best-effort Linux)** | Fedora Workstation 40+ (GNOME), Debian 12/13 (GNOME), Ubuntu 24.04 derivatives (Pop!_OS, Zorin), KDE Plasma 6 Wayland, wlroots compositors (Sway, Hyprland) | Core chat, memory, voice, files, and monitoring. Desktop control is governed by runtime capability flags. Community-reported issues accepted. | Nightly smoke in containers (no compositor), manual compositor checks |
| **Tier 3 (future ports)** | Windows 11 (`x64`, `arm64`), macOS 14+ (Apple Silicon) | Planned after the Ubuntu 1.0 release, as separate roadmap phases | Added per port (`windows-latest`, `macos-14`) |

**Promotion criteria (Tier 2 → Tier 1, Tier 3 → Tier 2):** All `SEC-*` and `TEST-004` adversarial suites pass on that OS. Capability flags must be truthful, verified by a matrix test. Packaging must be signed. A Phase 0-style POC must have run on real hardware.

---

## 5. Port Interfaces & Per-OS Implementation Map

| Port / Concern | Ubuntu GNOME Wayland (Tier 1) | X11 (Tier 1) | KDE / wlroots (Tier 2) | Windows 11 (Tier 3) | macOS 14+ (Tier 3) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`WindowControlPort`** | Restricted (`supports_window_reposition=False`) | EWMH via `python-xlib` | KWin D-Bus scripting (opt-in) / `wlr-foreign-toplevel` (read) | UI Automation + `SetWindowPos` | Accessibility API (`AXUIElement`), needs user AX permission |
| **`ScreenCapturePort`** | `portal.Screenshot` / `ScreenCast` + `RestoreToken` | `XGetImage` / XShm | `xdg-desktop-portal-kde` / `-wlr` / `-hyprland` | `Windows.Graphics.Capture` (yellow border consent) | `ScreenCaptureKit`, needs Screen Recording TCC permission |
| **`InputAutomationPort`** | `portal.RemoteDesktop` | XTest | RemoteDesktop portal (KDE) / not available (wlr) | `SendInput` (UIPI blocks elevated windows) | `CGEventPost`, needs Accessibility TCC |
| **`AudioDevicePort`** | PipeWire (`wpctl`/`pactl`) | PipeWire | PipeWire | WASAPI / `IAudioEndpointVolume` | CoreAudio |
| **`SystemControlPort`** | D-Bus (GSD, logind, Notifications, gsettings allowlist) | Same | KDE PowerDevil / logind | WinRT toast, `SetSuspendState` | `NSUserNotification`/`UNUserNotificationCenter`, `pmset`-free IOKit APIs |
| **`KeyringPort`** (per ADR-007) | `libsecret` / GNOME Keyring | Same | KWallet via Secret Service | Credential Manager (`wincred`) | Keychain |
| **Accessibility tree** | AT-SPI2 | AT-SPI2 | AT-SPI2 | UI Automation | `AXUIElement` |
| **Webview** | WebKitGTK 4.1 | WebKitGTK 4.1 | WebKitGTK 4.1 | WebView2 (Evergreen) | WKWebView |
| **Service/autostart** | `systemd --user` / XDG autostart | Same | Same | Task Scheduler (logon trigger, user) | `LaunchAgent` (`~/Library/LaunchAgents`) |
| **Packaging** | `.deb`, `.AppImage` | Same | `.AppImage`, `.rpm` (Fedora) | MSI/NSIS, Authenticode-signed | `.dmg`, Developer ID-signed + notarized |
| **GPU telemetry** | NVML / amdgpu sysfs | Same | Same | NVML / DXGI `QueryVideoMemoryInfo` | IOKit (no root `powermetrics`) |

Every port method is `async`. On an unsupported OS or session, it returns a capability flag of `False`, and calling it raises `ERR_OS_CAPABILITY_UNSUPPORTED`. Methods never silently no-op.

---

## 6. Capability Contract

```python
class DesktopCapabilities(BaseModel, frozen=True):
    platform: Literal["linux", "windows", "macos"]
    display_server: Literal["wayland", "x11", "win32", "quartz", "headless"]
    desktop_environment: str | None          # "GNOME", "KDE", "sway", ...
    supports_window_reposition: bool
    supports_active_window_metadata: bool
    supports_portal_screenshot: bool
    supports_screencast_restore_token: bool
    supports_remote_input: bool
    supports_global_shortcuts: bool
    supports_display_geometry: bool
    supports_brightness: bool
    supports_trash: bool
    keyring_backend: Literal["secret_service", "kwallet", "wincred", "keychain", "none"]
```

- Flags are published in `GET /api/v1/ready` and surfaced in `SCR-030` / `SCR-086`. They are also injected into the agent system context so the LLM states limitations honestly instead of fabricating success.
- `keyring_backend = "none"` is a **hard failure** for cloud-provider features (`SEC-006`). JARVIS never falls back to plaintext secret files.

### 6.1 Adapter Selection Flow

```mermaid
flowchart TD
    Start["Backend startup"] --> OS{"sys.platform"}
    OS -->|"linux"| Sess{"XDG_SESSION_TYPE / WAYLAND_DISPLAY / DISPLAY"}
    Sess -->|"wayland"| DE{"XDG_CURRENT_DESKTOP"}
    DE -->|"GNOME / ubuntu:GNOME"| GW["WaylandDesktopAdapter (Tier 1)"]
    DE -->|"KDE"| KW["KdeWaylandAdapter (Tier 2)"]
    DE -->|"sway / Hyprland / other"| WL["WlrootsAdapter (Tier 2, reduced flags)"]
    Sess -->|"x11"| X["X11DesktopAdapter (Tier 1)"]
    Sess -->|"none"| H["HeadlessNoopAdapter (tests / SSH)"]
    OS -->|"win32"| W["Win32DesktopAdapter (Tier 3)"]
    OS -->|"darwin"| M["DarwinDesktopAdapter (Tier 3)"]
    GW & KW & WL & X & H & W & M --> Caps["DesktopCapabilities published"]
```

---

## 7. Repository Layout & Build Gating

```text
apps/backend/src/jarvis/desktop/
├── ports.py                 # Port protocols + DesktopCapabilities (OS-agnostic)
├── service.py               # DesktopControlService (OS-agnostic)
├── linux/                   # Shared D-Bus, PipeWire, AT-SPI, libsecret
├── wayland/                 # GNOME portal adapter (Tier 1), kde.py / wlroots.py (Tier 2)
├── x11/                     # EWMH / XTest adapter
├── win32/                   # Future (Tier 3), imported only when sys.platform == "win32"
└── darwin/                  # Future (Tier 3), imported only when sys.platform == "darwin"
```

- **Python:** Platform packages are imported lazily inside `select_adapter()`. Platform-only wheels (`pywin32`, `pyobjc`, `dbus-next`) use PEP 508 markers (`; sys_platform == "linux"`) in `pyproject.toml`.
- **Rust (`src-tauri`):** Native bridges use `#[cfg(target_os = "linux")]`, `#[cfg(target_os = "windows")]`, and `#[cfg(target_os = "macos")]`. `ashpd`/`zbus` are Linux-only target dependencies in `Cargo.toml` (`[target.'cfg(target_os = "linux")'.dependencies]`).
- **Frontend:** No OS branching in React. The UI reads `DesktopCapabilities` only.

---

## 8. Cross-Platform Security Invariants

| Invariant | Linux | Windows | macOS |
| :--- | :--- | :--- | :--- |
| **Never elevated (`SEC-001`)** | Refuse `euid == 0` | Refuse when the process token is elevated (`TokenElevation`). Manifest `asInvoker`. | Refuse `euid == 0`. No privileged helper tools. |
| **Path safety (`SEC-004`)** | `realpath`, `O_NOFOLLOW`, `openat2` ([FILE-MANAGEMENT.md](FILE-MANAGEMENT.md)) | `GetFinalPathNameByHandleW`. Reject `\\?\`/`\\.\` device paths, UNC unless approved, alternate data streams (`:`), reparse points/junctions escaping roots, 8.3 short names. Case-insensitive containment. | `realpath` + case-insensitive (APFS default) containment. Firmlinks resolved. Reject `.app` bundle internals for writes. |
| **No shell (`SEC-003`)** | `create_subprocess_exec` | `CreateProcessW` with an argv list. Never `cmd /c` or PowerShell `-Command`. | `posix_spawn` argv |
| **Consent (`SEC-013`)** | XDG portals | Graphics Capture consent, UIPI respected | TCC prompts (Screen Recording, Accessibility, Microphone) never bypassed |
| **Secrets (`SEC-006`)** | Secret Service | Credential Manager (per-user) | Keychain (app-scoped access group) |

---

## 9. Edge Cases

1. **GNOME on non-Ubuntu (Fedora):** Same `xdg-desktop-portal-gnome` behavior. The main differences are package names (`webkit2gtk4.1`, `libsecret`) and SELinux contexts for `~/.local/share/jarvis-ai`, so expected capability parity is high.
2. **wlroots compositors without RemoteDesktop portal:** `supports_remote_input=False`. GUI automation (`VISION-009`) is unavailable, and `wlr-virtual-pointer` is not used because it lacks a consent model.
3. **XWayland apps on Wayland:** X11 calls must never be used to inspect X clients on a Wayland session. Doing so would give inconsistent and privacy-violating results, so the detector always prefers the session type.
4. **Windows Defender / SmartScreen:** Unsigned MSI builds are blocked or warned. Authenticode signing is mandatory before any Tier 3 release.
5. **macOS TCC resets after updates:** Permissions are re-probed on each launch and flags updated. Missing grants show a guided permission card.

---

## 10. Acceptance & Testing References

- **Capability truthfulness:** A matrix test runs each adapter against a mocked platform layer and asserts that every `False` flag maps to `ERR_OS_CAPABILITY_UNSUPPORTED` (`TEST-001`, `TEST-002`).
- **Phase 0 (`POC-03`):** GNOME 46 Wayland vs X11 validation ([PHASE-00-POC.md](../14-roadmap/PHASE-00-POC.md)).
- **Security parity:** Path-escape and no-shell suites from [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md) are parametrized per OS once a port starts.

---

## 11. Open Items

- [ADR-007](../15-decisions/ADR-007-CROSS-PLATFORM.md) §6 places future adapters at `apps/backend/adapters/platform/{win32,darwin}`, while [COMPUTER-CONTROL.md](COMPUTER-CONTROL.md) and this document use `apps/backend/src/jarvis/desktop/{win32,darwin}`. This document follows the `src/jarvis/desktop/` convention used by all other Linux adapter docs. ADR-007 should be amended.
- ADR-007 lists a `KeyringPort`, but the port list in [COMPUTER-CONTROL.md](COMPUTER-CONTROL.md) §4.2 omits it. The two should be reconciled in [LOW-LEVEL-DESIGN.md](../02-architecture/LOW-LEVEL-DESIGN.md).

---

## 12. Related Documents

- [ADR-007-CROSS-PLATFORM.md](../15-decisions/ADR-007-CROSS-PLATFORM.md) | [COMPUTER-CONTROL.md](COMPUTER-CONTROL.md) | [WAYLAND-INTEGRATION.md](WAYLAND-INTEGRATION.md) | [X11-INTEGRATION.md](X11-INTEGRATION.md) | [LINUX-INTEGRATION.md](LINUX-INTEGRATION.md)
- [PRODUCT-SCOPE.md](../01-product/PRODUCT-SCOPE.md) | [PRODUCT-VISION.md](../01-product/PRODUCT-VISION.md) | [UBUNTU-PACKAGING.md](../13-deployment/UBUNTU-PACKAGING.md) | [CI-CD.md](../13-deployment/CI-CD.md)
