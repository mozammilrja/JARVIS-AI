# Linux Integration — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify all Ubuntu 24.04 LTS (GNOME 46) OS-level integrations shared across Wayland and X11 sessions, including D-Bus service bindings, PipeWire/PulseAudio audio controls, display brightness, notifications, GNOME settings, OS keyring, `systemd` user/system interactions, and power management (`DESKTOP-004`, `DESKTOP-005`, `DESKTOP-007`, `DESKTOP-010`, `DESKTOP-011`, `SEC-006`).

---

## 2. Scope

### In Scope
- Session and system D-Bus communication via `dbus-next` (async Python) and `zbus`/`ashpd` (Tauri Rust).
- Audio volume/mute/device routing via PipeWire (`wpctl` / `pactl` / `pipewire-pulse`) (`DESKTOP-004`).
- Display backlight brightness control via `org.gnome.SettingsDaemon.Power.Screen` D-Bus and `/sys/class/backlight/*` fallback (`DESKTOP-004`).
- Native desktop notifications via `org.freedesktop.Notifications` (`DESKTOP-007`).
- Safe GNOME/Ubuntu settings via `gsettings` / `gio` (`DESKTOP-010`).
- OS keyring credential storage via GNOME Keyring / `libsecret` (`SEC-006`).
- Lock screen (`org.gnome.ScreenSaver` / `logind`) and power management (`org.freedesktop.login1.Manager`) (`DESKTOP-011`).
- Accessibility tree read-only inspection via AT-SPI2 (`pyatspi` / `org.a11y.Bus`) (`VISION-004`, `VISION-005`).

### Out of Scope
- Display-server-specific window geometry and portal capture flows (covered in [WAYLAND-INTEGRATION.md](WAYLAND-INTEGRATION.md) and [X11-INTEGRATION.md](X11-INTEGRATION.md)).
- Polkit policy overrides, `sudo` escalation, or writing `/etc/sudoers` (`SEC-001`, `POL-04`).
- Non-Ubuntu distributions or custom tiling compositors as Tier-1 supported baselines (tracked as best-effort compatibility).

---

## 3. Dependencies

| Dependency | Type | Purpose | Reference |
| :--- | :--- | :--- | :--- |
| **OS Baseline** | Ubuntu 24.04 LTS | GNOME 46, PipeWire 1.0, systemd 255, `xdg-desktop-portal` | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) |
| **Python Libraries** | `dbus-next`, `SecretStorage`, `pyatspi` | Async D-Bus client, OS keyring, AT-SPI inspection | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) |
| **CLI Binaries (Allowlisted)** | `/usr/bin/wpctl`, `/usr/bin/pactl`, `/usr/bin/gsettings`, `/usr/bin/notify-send` | Parameterized `shell=False` execution (`SEC-003`) | [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md) |
| **Rust Crates** | `keyring`, `ashpd`, `tauri-plugin-notification` | Native keyring & desktop portal integration | [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) |
| **Requirements** | `DESKTOP-004`, `005`, `007`, `010`, `011`, `SEC-001`, `SEC-006` | Functional and security baselines | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) |

---

## 4. Component Responsibilities

### 4.1 `LinuxDBusManager` (`apps/backend/src/jarvis/desktop/linux/dbus_manager.py`)
Maintains lazily initialized, auto-reconnecting `dbus_next.aio.MessageBus` connections for both `BusType.SESSION` and `BusType.SYSTEM`. All D-Bus calls enforce a `5.0s` default timeout (`SEC-009`).

### 4.2 Audio Control (`PipeWireAudioAdapter`, `DESKTOP-004`)
- **Primary Mechanism:** Executes allowlisted `/usr/bin/wpctl` (WirePlumber CLI) with `shell=False` for PipeWire native sinks/sources (`wpctl get-volume @DEFAULT_AUDIO_SINK@`, `wpctl set-volume @DEFAULT_AUDIO_SINK@ <0.00..1.00>`, `wpctl set-mute @DEFAULT_AUDIO_SINK@ 1|0`), plus `/usr/bin/pactl` (`pipewire-pulse` compatibility) for enumerating sink/source device descriptions (`VOICE-011`).
- **Bounds:** Volume clamped strictly to `0`–`100%` (never over-amplifies past `1.0` unless explicitly configured, preventing hardware speaker clipping).

### 4.3 Display Brightness (`LinuxBrightnessAdapter`, `DESKTOP-004`)
- **Primary Mechanism:** Calls GNOME Settings Daemon D-Bus interface `org.gnome.SettingsDaemon.Power` (`/org/gnome/SettingsDaemon/Power`, interface `org.gnome.SettingsDaemon.Power.Screen`, property `Brightness`, integer `0`–`100`).
- **Fallback:** Reads `/sys/class/backlight/*/brightness` and `max_brightness` (read-only status if D-Bus unavailable; writes only via `org.freedesktop.login1.Session.SetBrightness` on system D-Bus, which Ubuntu `systemd-logind` grants to the active local seat user without root!).
- **Desktop Monitors (External DDC/CI):** If no internal backlight exists (e.g., desktop PC without laptop panel), reports `supports_brightness = False` honestly (`ERR_OS_CAPABILITY_UNSUPPORTED`) rather than failing silently.

### 4.4 Desktop Notifications (`FreedesktopNotificationAdapter`, `DESKTOP-007`)
- Calls `org.freedesktop.Notifications` (`/org/freedesktop/Notifications`, method `Notify`) over Session D-Bus.
- Integrates with `Focus Mode` (`PROD-007`): suppresses non-critical notifications when Focus Mode DND is enabled while preserving `Critical` security alerts and `ApprovalEngine` notifications.
- Maps notification urgency (`0=low`, `1=normal`, `2=critical`) and sets `desktop-entry="jarvis-ai"`.

### 4.5 Safe GNOME Settings (`GnomeSettingsAdapter`, `DESKTOP-010`)
- Executes `/usr/bin/gsettings` (`shell=False`) strictly against an immutable key allowlist:

| Key / Domain | Schema & Key | Allowed Values / Access | Policy |
| :--- | :--- | :--- | :---: |
| **Dark / Light Theme** | `org.gnome.desktop.interface color-scheme` | `'prefer-dark'`, `'prefer-light'`, `'default'` | `POL-05` |
| **Do Not Disturb** | `org.gnome.desktop.notifications show-banners` | `true`, `false` | `POL-05` |
| **Night Light** | `org.gnome.settings-daemon.plugins.color night-light-enabled` | `true`, `false` | `POL-05` |
| **Wi-Fi Status** | `org.freedesktop.NetworkManager` (System D-Bus) | **Read-only** (`State`, active SSID, signal) | `POL-01` |

- Arbitrary `gsettings` keys outside this allowlist are rejected with `ERR_SEC_POLICY_DENIED`.

### 4.6 Power Management & Lock Screen (`LinuxPowerAdapter`, `DESKTOP-011`)
- **Lock Screen:** Calls `org.gnome.ScreenSaver.Lock()` on Session D-Bus (or `org.freedesktop.login1.Session.Lock()` fallback). Requires `High`/`Critical` confirmation per user preference, default `Critical` under `POL-08` for power transitions.
- **Suspend / Reboot / Shutdown:** Calls `org.freedesktop.login1.Manager` (`Suspend(False)`, `Reboot(False)`, `PowerOff(False)`) on System D-Bus **only** after `ApprovalEngine` resolves a `Critical` (`POL-08`) modal confirmation (`SCR-090`).
- **Pre-Power Cleanup:** Before invoking `Reboot`/`PowerOff`, backend flushes SQLite WAL checkpoint (`PRAGMA wal_checkpoint(TRUNCATE)`) and writes the audit record (`audit_logs`) synchronously so the approval decision is persisted before OS shutdown.

### 4.7 OS Keyring & AT-SPI2 Bridge (`SEC-006`, `VISION-004`, `VISION-005`)
- **Keyring (`libsecret`):** Both Rust (`keyring` crate) and Python (`SecretStorage` over `org.freedesktop.secrets`) store/retrieve provider API keys, OAuth tokens, and portal `RestoreToken` handles in the unlocked GNOME login keyring.
- **AT-SPI2 (`pyatspi`):** Read-only accessibility bus inspection (`org.a11y.Bus`) retrieves focused widget roles, labels, and bounding coordinates for assistive context when enabled in GNOME Accessibility settings (`VISION-005`).

---

## 5. Data Flow

```mermaid
flowchart LR
    Tool["Desktop Tool (Validated Args)"] -->|"D-Bus / Allowlisted CLI"| Linux["LinuxIntegration Layer"]
    Linux -->|"Session D-Bus"| Notify["org.freedesktop.Notifications"]
    Linux -->|"Session D-Bus"| GSD["org.gnome.SettingsDaemon.Power"]
    Linux -->|"Session D-Bus"| Keyring["org.freedesktop.secrets (GNOME Keyring)"]
    Linux -->|"System D-Bus"| Logind["org.freedesktop.login1 (Power / Brightness)"]
    Linux -->|"System D-Bus (Read-Only)"| NM["org.freedesktop.NetworkManager"]
    Linux -->|"shell=False"| WP["/usr/bin/wpctl & /usr/bin/pactl (PipeWire)"]
    Linux -->|"shell=False (Allowlisted Keys)"| GS["/usr/bin/gsettings (GNOME Theme/DND)"]
```

---

## 6. Error Handling

| Failure Condition | Canonical Error Code | Recovery / User Feedback |
| :--- | :--- | :--- |
| Session/System D-Bus socket unavailable (e.g., headless SSH) | `ERR_OS_CAPABILITY_UNSUPPORTED` (`501`) | Report missing desktop D-Bus session; disable GUI actions gracefully |
| External monitor without sysfs/GSD backlight | `ERR_OS_CAPABILITY_UNSUPPORTED` (`501`) | Inform user hardware backlight is unavailable |
| GNOME Keyring locked or `SecretServiceNotAvailable` | `ERR_SYS_INTERNAL` / `ERR_AUTH_UNAUTHORIZED` | Surface actionable prompt in `SCR-085` to unlock login keyring |
| Unapproved `gsettings` key requested | `ERR_SEC_POLICY_DENIED` (`403`) | Hard reject and log to `audit_logs` |
| Power action invoked without `SCR-090` `Critical` approval | `ERR_SEC_APPROVAL_REQUIRED` (`403`) | Pause and enqueue `approval_requests` item |
| PipeWire daemon restarting / no default audio sink | `ERR_RES_NOT_FOUND` / `ERR_OS_CAPABILITY_UNSUPPORTED` | Fall back to `NoAudioSink` status in `SCR-022` |

---

## 7. Security & Performance Considerations

### Security
- **Zero `root` Privileges (`SEC-001`):** `logind.SetBrightness`, `Suspend`, `Reboot`, and `PowerOff` operate via standard Ubuntu active-seat Polkit grants for local desktop users; JARVIS never invokes `sudo` or `pkexec`.
- **Command Injection Immunity (`SEC-003`):** `/usr/bin/wpctl`, `/usr/bin/pactl`, and `/usr/bin/gsettings` are resolved by exact absolute path and called via `asyncio.create_subprocess_exec(..., shell=False)` with validated typed arguments.
- **Keyring Secret Hygiene (`SEC-006`):** Secrets retrieved from `org.freedesktop.secrets` are never written to SQLite, environment variables of child MCP servers, or log files (`SecretRedactor` masks tokens in `audit_logs`).

### Performance
- **Persistent Async D-Bus Connections:** Reusing single session and system `MessageBus` instances eliminates per-call D-Bus handshake overhead (`< 5 ms` round-trip, well within `PERF-005` `100 ms` API budget).
- **Event-Driven Updates:** NetworkManager, UPower, and PipeWire state changes can subscribe to D-Bus `PropertiesChanged` signals rather than tight polling loops (`PERF-003` `< 2%` idle CPU).

---

## 8. Edge Cases

1. **Dual-Session / Snap / Flatpak Sandboxed Apps:** If the user launches JARVIS inside a confined sandbox in the future, direct `/sys/class/backlight` or host `gsettings` may be restricted; `LinuxBrightnessAdapter` and `GnomeSettingsAdapter` probe permissions at startup and report exact capability flags.
2. **Wayland vs. X11 Clipboard Ownership:** Shared clipboard tools on Linux require an active GUI event loop owner; Tauri/GTK clipboard APIs handle selection ownership cleanly when the main window or hidden WebView lives in the tray, whereas headless CLI tools (`wl-copy`/`xclip`) are avoided when Tauri's native bridge is available.
3. **Locked GNOME Keyring After Auto-Login:** On Ubuntu auto-login configurations where GNOME Keyring is not unlocked by GDM password, `SecretStorage` raises `PromptDismissedException` or `LockedException`; `SCR-085` detects this at readiness probe (`GET /api/v1/ready`) and prompts the user to unlock the keyring.
4. **Virtual Machines (QEMU/VirtualBox):** Backlight sysfs and battery devices do not exist in VMs; adapters return `None` / `supports_brightness=False` cleanly without exceptions.

---

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-DESKTOP-02` (Power management `Critical` gate), `AC-SEC-01` (non-root enforcement) in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Test Strategy (`TEST-001`, `TEST-002`):**
  - Unit tests stub `dbus_next.aio.MessageBus` and subprocess executors to verify `gsettings` key allowlist rejection, volume clamping (`0`–`100`), and WAL flush before `logind.Reboot`.
  - Integration readiness check (`GET /api/v1/ready`) validates D-Bus session connectivity, PipeWire presence, and keyring unlock state on Ubuntu 24.04 runners.

---

## 10. Related Documents

- [COMPUTER-CONTROL.md](COMPUTER-CONTROL.md) | [WAYLAND-INTEGRATION.md](WAYLAND-INTEGRATION.md) | [X11-INTEGRATION.md](X11-INTEGRATION.md) | [SYSTEM-MONITORING.md](SYSTEM-MONITORING.md) | [CROSS-PLATFORM-STRATEGY.md](CROSS-PLATFORM-STRATEGY.md)
- [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md) | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md)

### Desktop shell controls (POC-01a, POC-06, SCR-087, SCR-089)
The main webview can invoke `show_orb`, `microphone_indicator(active)` and
`keyring_probe` over Tauri IPC. The optional compact webview receives a
boolean mic state only and can request return to the main window. It has
no backend session. The probe writes a new random disposable value to
Secret Service, checks equality and deletes that entry. It returns only
success or failure. The tray offers show/hide, microphone mute, Emergency
Stop and quit. Hidden startup requires a usable tray. On desktops where
the tray is unavailable, use the main window and in-app shortcuts.
