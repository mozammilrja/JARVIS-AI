# Systemd Integration — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the optional **`systemd --user`** integration that starts JARVIS AI automatically with the user's graphical session and supervises it (restart on failure, journald logging, resource limits). JARVIS **never** installs, enables, or runs any system-level (root) unit (`SEC-001`). The `.deb` ships the user unit **disabled by default** ([UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md) §4.3).

---

## 2. Scope

- **In Scope:**
  - The `jarvis-ai.service` user unit (`/usr/lib/systemd/user/` for `.deb`, `~/.config/systemd/user/` for `.AppImage`).
  - Enable/disable through the "Start on login" toggle (`SCR-082`), which uses the user-bus `org.freedesktop.systemd1` API.
  - Graphical-session ordering, environment import, readiness notification, watchdog, hardening, and resource limits.
  - XDG autostart (`~/.config/autostart/jarvis-ai.desktop`) as the alternative when user units are unsuitable.
  - Read-only observation of system units for monitoring (`SYSTEM-004`).
- **Out of Scope:**
  - `/etc/systemd/system/*` units, `sudo systemctl`, polkit rules, `loginctl enable-linger` (JARVIS needs a desktop session and must not run without a logged-in user).
  - Managing the Ollama daemon. The Ollama installer creates its own system `ollama.service` (running as user `ollama`). JARVIS only reads its state (`systemctl is-active ollama` / `GET /api/v1/ready`).
  - Running the FastAPI backend as a separate unit. The Python sidecar is always supervised by the Tauri process ([DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) §3), which keeps a single per-boot session token over `stdin`.

---

## 3. Dependencies

| Dependency | Purpose | Reference |
| :--- | :--- | :--- |
| **systemd 255 (Ubuntu 24.04)** | User manager (`user@UID.service`), cgroup v2 delegation (`cpu memory pids`) | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) |
| **GNOME 46 session** | Starts `graphical-session.target` and imports `WAYLAND_DISPLAY`/`DISPLAY`/`XDG_*` into the user manager | [LINUX-INTEGRATION.md](../04-desktop/LINUX-INTEGRATION.md) |
| **Packaging** | Unit file location and mode (`0644`, disabled by default) | [UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md) |
| **Security** | `SEC-001` (no root), `SEC-008` (loopback + token), `SEC-009` (resource bounds) | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) |
| **Settings UI** | `SCR-082` startup-on-login toggle, `SCR-054` service explorer | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) |

---

## 4. Unit Design & Procedures

### 4.1 Process Topology

```mermaid
flowchart TD
    Login["GDM login (unprivileged user)"] --> UM["systemd --user (user@UID.service)"]
    UM --> GST["graphical-session.target (GNOME)"]
    GST --> Svc["jarvis-ai.service (Type=notify)"]
    Svc --> Tauri["/usr/bin/jarvis-ai --start-hidden (Tauri, tray only)"]
    Tauri -->|"spawn + stdin token"| Sidecar["jarvis-backend sidecar (127.0.0.1:ephemeral)"]
    Sidecar -->|"{port: N} ready line"| Tauri
    Tauri -->|"sd_notify READY=1 / WATCHDOG=1"| Svc
    Svc -.->|"stdout/stderr"| Journal["journald (user journal)"]
    SysOllama["ollama.service (system unit, user 'ollama')"] -.->|"read-only state"| Sidecar
```

### 4.2 Unit File (`jarvis-ai.service`)

```ini
[Unit]
Description=JARVIS AI desktop assistant (user session)
Documentation=file:///usr/share/doc/jarvis-ai/README.md
PartOf=graphical-session.target
After=graphical-session.target pipewire.service xdg-desktop-portal.service
Wants=xdg-desktop-portal.service
# Never run for root; require a graphical session environment
ConditionUser=!root
ConditionEnvironment=|WAYLAND_DISPLAY
ConditionEnvironment=|DISPLAY
StartLimitIntervalSec=300
StartLimitBurst=3

[Service]
Type=notify
NotifyAccess=main
ExecStart=/usr/bin/jarvis-ai --start-hidden
Restart=on-failure
RestartSec=5s
TimeoutStartSec=30s
TimeoutStopSec=15s
KillMode=mixed
WatchdogSec=60s
UMask=0077
# Hardening that works in unprivileged user managers
NoNewPrivileges=yes
RestrictSUIDSGID=yes
LockPersonality=yes
RestrictRealtime=no
# Resource bounds (cgroup v2, delegated to user@.service on Ubuntu 24.04)
MemoryHigh=1500M
MemoryMax=2500M
TasksMax=512
CPUWeight=90
Environment=JARVIS_LAUNCHED_BY=systemd

[Install]
WantedBy=graphical-session.target
```

| Directive | Rationale |
| :--- | :--- |
| `PartOf`/`WantedBy=graphical-session.target` | Starts after GNOME and stops on logout, so JARVIS never runs without a desktop session (portals, PipeWire, and keyring all need one) |
| `ConditionUser=!root` | Defense in depth for `SEC-001`. The binary also refuses `euid == 0`. |
| `Type=notify` + `WatchdogSec` | Tauri sends `READY=1` (via the `sd-notify` crate) only after the sidecar's `{"port": N}` readiness line, then `WATCHDOG=1` every `20s` while the supervisor loop is healthy. A hung UI/backend is restarted. |
| `KillMode=mixed` + `TimeoutStopSec=15s` | `SIGTERM` reaches Tauri first, which stops the sidecar gracefully (`PRAGMA wal_checkpoint(TRUNCATE)`). Remaining children are killed after the timeout. |
| `MemoryHigh`/`MemoryMax` | Covers the Tauri, WebKitGTK, and Python sidecar core plus on-demand STT/TTS/OCR models (`PERF-008`). Ollama models are in a separate cgroup, so they are not counted. |
| **Not used:** `MemoryDenyWriteExecute`, `PrivateTmp`, `ProtectSystem`, `ProtectHome` | MDWE breaks WebKit JIT and `onnxruntime`. The namespace-based options need unprivileged user namespaces, which Ubuntu 24.04's AppArmor restricts, so they fail in user managers. |

### 4.3 Enabling & Disabling

The user enables or disables the unit in `SCR-082` ("Start on login"). The backend calls the **user** bus with no privilege: `org.freedesktop.systemd1.Manager.EnableUnitFiles(["jarvis-ai.service"], false, false)`, then `Reload()`. The manual equivalents are:

```bash
systemctl --user enable jarvis-ai.service      # start on next login
systemctl --user enable --now jarvis-ai.service
systemctl --user status jarvis-ai.service
journalctl --user -u jarvis-ai.service -f       # structured JSON logs (secret-redacted)
systemctl --user disable --now jarvis-ai.service
```

**AppImage installs:** The toggle writes `~/.config/systemd/user/jarvis-ai.service` with `ExecStart=%h/.local/bin/jarvis-ai.AppImage --start-hidden`. It re-validates that path through `PathGuard` and refuses world-writable locations.

### 4.4 XDG Autostart Alternative

When `systemctl --user` is unavailable (some non-systemd Tier-2 distros or nested sessions), JARVIS writes `~/.config/autostart/jarvis-ai.desktop` with `Exec=jarvis-ai --start-hidden` and `X-GNOME-Autostart-enabled=true`. Only one mechanism is active at a time. Enabling one removes the other.

### 4.5 Read-Only System Unit Observation (`SYSTEM-004`)

The `SCR-054` Service Explorer lists units over the **system** bus (`ListUnits`, `GetUnit`, `ActiveState`) without privileges. Restarting is offered only for **user** units, with `High` approval ([SYSTEM-MONITORING.md](../04-desktop/SYSTEM-MONITORING.md) §4.6). Start, stop, or restart of system units is never attempted, because polkit would prompt for admin credentials.

---

## 5. Security & Performance Notes

- **Never root (`SEC-001`):** No unit has `User=`/`Group=` and none lives in `/etc/systemd/system`. `postinst` does not run `systemctl --global enable`, and nothing is enabled until the user opts in.
- **Single instance:** `tauri-plugin-single-instance` ensures that launching from the app grid while the service runs focuses the existing window instead of starting a second backend (which would compete for the SQLite WAL lock).
- **Token hygiene (`SEC-008`):** The session token is never placed in `Environment=` or `ExecStart=`, where `systemctl show` and `ps` could expose it.
- **Startup cost (`PERF-001`):** `--start-hidden` skips main-window creation (tray only). The idle footprint stays inside `PERF-002`.
- **Crash loops:** `StartLimitBurst=3` per `300s` stops restarts after repeated failures. The next manual launch shows the failure reason from the diagnostics bundle (`SCR-086`).

---

## 6. Edge Cases

| Edge Case | Symptom | Handling |
| :--- | :--- | :--- |
| **Session environment not imported** | Unit starts but cannot reach Wayland/D-Bus | GNOME 46 imports the environment automatically. Otherwise `dbus-update-activation-environment --systemd WAYLAND_DISPLAY DISPLAY XDG_CURRENT_DESKTOP`. See [TROUBLESHOOTING.md](TROUBLESHOOTING.md). |
| **Keyring still locked at autostart** (auto-login) | Cloud providers unavailable | Local features start. The `SCR-085` banner prompts to unlock. No retry storm. |
| **Ollama not yet started** | `ERR_AI_PROVIDER_OFFLINE` on first prompt | Readiness polls `127.0.0.1:11434` with backoff. JARVIS does not order itself against a system unit it does not own. |
| **User logs out with workflows running** | `SIGTERM` during a run | Workflow engine checkpoints, and the run resumes on next start ([FAILURE-RECOVERY.md](../10-automation/FAILURE-RECOVERY.md)) |
| **`MemoryMax` hit during large STT model load** | OOM kill → restart | Logged in the journal. `SCR-086` suggests a smaller Whisper model ([HARDWARE-REQUIREMENTS.md](HARDWARE-REQUIREMENTS.md)). |
| **Package upgrade while service running** | Old binary keeps running | See [UPDATE-STRATEGY.md](UPDATE-STRATEGY.md) §4.4. The app prompts a restart. `postinst` never restarts user services. |

---

## 7. Related Documents

- [INSTALLATION-GUIDE.md](INSTALLATION-GUIDE.md) | [UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md) | [UPDATE-STRATEGY.md](UPDATE-STRATEGY.md) | [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) | [LINUX-INTEGRATION.md](../04-desktop/LINUX-INTEGRATION.md) | [SYSTEM-MONITORING.md](../04-desktop/SYSTEM-MONITORING.md) | [SECURITY-ARCHITECTURE.md](../09-security/SECURITY-ARCHITECTURE.md)
