# Troubleshooting Guide — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Provide symptom-driven diagnosis and safe remediation for the most likely runtime failures of JARVIS AI on **Ubuntu 24.04 LTS (GNOME 46, Wayland/X11)**. Areas covered: Wayland portals, WebKitGTK rendering, PipeWire audio, Ollama, `sqlite-vec`, GNOME Keyring, GPU acceleration, AppImage/AppArmor, systemd, and startup/security refusals. Every fix runs as the normal user unless it is an explicit OS package installation (`SEC-001`).

---

## 2. Scope

- **In Scope:** End-user and developer runtime issues, diagnostic commands, canonical error codes, and the diagnostics bundle (`SCR-086`).
- **Out of Scope:** Build-from-source toolchain setup ([LOCAL-DEVELOPMENT.md](LOCAL-DEVELOPMENT.md)) and CI runner failures ([CI-CD.md](CI-CD.md)).
- **Never recommended:** Running JARVIS with `sudo`, disabling AppArmor globally, passing `--no-sandbox` to browsers, enabling GNOME `unsafe-mode`, or storing API keys in plain files.

---

## 3. Dependencies

| Dependency | Reference |
| :--- | :--- |
| Error taxonomy (`ERR_OS_*`, `ERR_SEC_*`, `ERR_AI_*`, `ERR_RES_*`) | [ERROR-HANDLING.md](../02-architecture/ERROR-HANDLING.md), [API-ERROR-CATALOG.md](../07-api/API-ERROR-CATALOG.md) |
| Readiness probe (`GET /api/v1/ready`, `API-006`) | [REST-API-SPECIFICATION.md](../07-api/REST-API-SPECIFICATION.md) |
| Portal behavior | [WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md) |
| Audio, keyring, D-Bus | [LINUX-INTEGRATION.md](../04-desktop/LINUX-INTEGRATION.md) |
| Packaging and install | [UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md), [INSTALLATION-GUIDE.md](INSTALLATION-GUIDE.md) |

---

## 4. Diagnostic Procedures

### 4.1 First Steps (Always)

```bash
jarvis-ai --version
echo "Session: $XDG_SESSION_TYPE  Desktop: $XDG_CURRENT_DESKTOP"
systemctl --user is-active pipewire pipewire-pulse wireplumber xdg-desktop-portal xdg-desktop-portal-gnome
systemctl is-active ollama
journalctl --user -u jarvis-ai.service -n 200 --no-pager   # if started via systemd
ls ~/.cache/jarvis-ai/logs/                                 # structured JSON logs (secret-redacted)
```

In the app, open **`SCR-086` → Export Diagnostics**. This produces a secret-redacted zip containing versions (app, schema, `sqlite-vec`, Ollama, WebKitGTK, portal), `GET /api/v1/ready` output, capability flags, and the last 1,000 log lines. API keys, tokens, and keyring values are never included (`SEC-006`).

### 4.2 Wayland & XDG Desktop Portals

| Symptom | Diagnosis | Resolution |
| :--- | :--- | :--- |
| Screenshot fails with `ERR_OS_PORTAL_DENIED` and no dialog appeared | `systemctl --user status xdg-desktop-portal-gnome`; `busctl --user introspect org.freedesktop.portal.Desktop /org/freedesktop/portal/desktop \| grep -i screenshot` | `sudo apt install xdg-desktop-portal-gnome`, then `systemctl --user restart xdg-desktop-portal`. Log out and back in if the portal was just installed. |
| Dialog appears but capture is always denied | GNOME Settings → Privacy → Screen sharing / Apps | Re-grant permission. Clear a stale `RestoreToken` in `SCR-030` ("Reset portal sessions"). |
| Global shortcut `Ctrl+Space` does nothing on Wayland | `SCR-083` shows "GlobalShortcuts portal unsupported" | Bind a GNOME custom shortcut (Settings → Keyboard → Custom Shortcuts) to `jarvis-cli trigger push-to-talk` ([WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md) §4) |
| "Move/resize window" requests return `ERR_OS_CAPABILITY_UNSUPPORTED` | Expected on stock GNOME Wayland (`supports_window_reposition=False`) | Not a bug. Use an X11 session if this capability is essential ([ADR-007](../15-decisions/ADR-007-CROSS-PLATFORM.md)). |
| GUI automation not available | RemoteDesktop portal consent not granted, or session restarted | Re-run the consent prompt from `SCR-030`. Each login session requires fresh consent. |
| Portal calls time out (`ERR_RES_TIMEOUT`) | Started outside the graphical session (SSH, `systemd` without env) | `systemctl --user show-environment \| grep -E 'WAYLAND_DISPLAY\|DISPLAY'`. If missing: `dbus-update-activation-environment --systemd WAYLAND_DISPLAY DISPLAY XDG_CURRENT_DESKTOP` ([SYSTEMD-INTEGRATION.md](SYSTEMD-INTEGRATION.md)). |

### 4.3 WebKitGTK Rendering, Tray & AppImage

| Symptom | Diagnosis | Resolution |
| :--- | :--- | :--- |
| Blank, black, or transparent main window (often NVIDIA + Wayland) | WebKitGTK DMA-BUF renderer issue (`POC-01`) | Launch with `WEBKIT_DISABLE_DMABUF_RENDERER=1 jarvis-ai`. If that fixes it, enable "Compatibility rendering" in `SCR-082`, which persists the flag. Last resort: `WEBKIT_DISABLE_COMPOSITING_MODE=1`. |
| Voice Orb has an opaque square background | Compositor/WebKit alpha unsupported | Expected fallback to the solid `#0E1522` pill ([VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md)) |
| No tray icon | `gnome-extensions info ubuntu-appindicators@ubuntu.com` | `sudo apt install gnome-shell-extension-appindicator && gnome-extensions enable ubuntu-appindicators@ubuntu.com`, then log out and in |
| AppImage: `dlopen(): error loading libfuse.so.2` | Ubuntu 24.04 ships FUSE 3 only | `sudo apt install libfuse2t64` or run `./jarvis-ai.AppImage --appimage-extract-and-run` |
| AppImage or Playwright Chromium: "No usable sandbox" / userns denied | `sysctl kernel.apparmor_restrict_unprivileged_userns` → `1`; `sudo dmesg \| grep -i 'apparmor.*userns'` | Preferred: install the `.deb`. Otherwise an administrator adds a targeted AppArmor profile granting `userns` to that exact binary path (`/etc/apparmor.d/jarvis-ai-appimage`, then `sudo apparmor_parser -r`). Do **not** set the sysctl to `0` globally, and never use `--no-sandbox`. |

### 4.4 PipeWire Audio & Microphone

| Symptom | Diagnosis | Resolution |
| :--- | :--- | :--- |
| Mic level flat in `SCR-005`/`SCR-022` | `wpctl status` (check the default Source `*`); `pw-record --rate 16000 --channels 1 /tmp/t.wav` then `pw-play /tmp/t.wav` | Select the correct source in `SCR-022` or `wpctl set-default <id>`. Unmute: `wpctl set-mute @DEFAULT_AUDIO_SOURCE@ 0`. |
| Mic blocked for the app | GNOME Settings → Privacy → Microphone | Enable microphone access. JARVIS never bypasses this (`SEC-013`). |
| Bluetooth headset: mic missing or audio choppy | Headset in A2DP (playback only) profile | Switch to HFP/HSP (`pactl set-card-profile <card> headset-head-unit`). Expect 16 kHz mono, which is fine for STT. |
| `ERR_RES_NOT_FOUND` "no default audio sink" after suspend | WirePlumber restarted | `systemctl --user restart wireplumber pipewire pipewire-pulse`. JARVIS re-enumerates devices automatically. |
| Wake word triggers rarely or too often | Gain/noise; threshold | Recalibrate in `SCR-020`. Enable noise suppression (`VOICE-010`). See [VOICE-ENGINE.md](../03-ai/VOICE-ENGINE.md). |
| TTS silent while STT works | `wpctl status` default Sink; `ffmpeg -version` | Fix the default sink. Ensure `ffmpeg` is installed (required `.deb` dependency). |

### 4.5 Ollama (Local LLM Runtime)

| Symptom | Diagnosis | Resolution |
| :--- | :--- | :--- |
| `ERR_AI_PROVIDER_OFFLINE` | `systemctl status ollama`; `curl -s http://127.0.0.1:11434/api/version` | `sudo systemctl enable --now ollama` (Ollama's own system service, not JARVIS) |
| Model not found | `ollama list` | `ollama pull qwen2.5:7b` (or `qwen2.5:3b` on 8 GB RAM, per [HARDWARE-REQUIREMENTS.md](HARDWARE-REQUIREMENTS.md)) |
| Very slow responses / CPU at 100% with an NVIDIA GPU present | `journalctl -u ollama \| grep -iE 'cuda\|gpu'`; `ollama ps` (`PROCESSOR` column) | Install the NVIDIA proprietary driver (`sudo ubuntu-drivers install`), reboot, and restart Ollama. Use a smaller quantization if VRAM is insufficient (partial offload shows `x%/y% CPU/GPU`). |
| Out-of-memory / Ollama killed | `journalctl -k \| grep -i oom` | Use a smaller model, lower `num_ctx`, add swap/zram, and keep JARVIS idle unload enabled (`PERF-008`) |
| Ollama reachable from the LAN | `ss -tlnp \| grep 11434` shows `0.0.0.0` | Remove `OLLAMA_HOST=0.0.0.0` from `systemctl edit ollama`. JARVIS expects loopback only and warns in `SCR-077`. |

### 4.6 SQLite & `sqlite-vec`

| Symptom | Diagnosis | Resolution |
| :--- | :--- | :--- |
| Startup fails: `AttributeError: 'sqlite3.Connection' object has no attribute 'enable_load_extension'` | Custom Python built without extension loading (dev setups) | Use Ubuntu `python3.12` or `uv`-managed CPython. Packaged builds use the verified frozen sidecar (`POC-02`). |
| `no such module: vec0` / `vec0.so: cannot open shared object file` | `jarvis-backend --check` (`.deb`: `/usr/lib/jarvis-ai/sidecar/jarvis-backend --check`) | Reinstall the package. If it persists, report it as a packaging defect ([UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md) §6). |
| `GLIBC_2.xx not found` when loading `vec0.so` | Running on an older distro (Tier 2/3) | Unsupported on Ubuntu < 24.04. Use a build targeting that distro. |
| `database is locked` | Two backend instances (`pgrep -af jarvis-backend`) | Quit duplicates. The single-instance guard should prevent this, so report it if reproducible. |
| Startup halts with a migration checksum mismatch | `schema_migrations` tampered or downgraded binary | Restore from `~/.local/share/jarvis-ai/backups/pre-migrate-v*.db` through `SCR-086` ([UPDATE-STRATEGY.md](UPDATE-STRATEGY.md) §4.6) |
| Semantic search returns nothing after embedding model change | Vector dimension mismatch | Re-index in `SCR-061` ([VECTOR-SEARCH.md](../06-database/VECTOR-SEARCH.md)) |

### 4.7 GNOME Keyring / Secret Service

| Symptom | Diagnosis | Resolution |
| :--- | :--- | :--- |
| `SCR-085`: "Keyring locked" after auto-login | Auto-login does not unlock the login keyring | Unlock once via Seahorse ("Passwords and Keys"), or disable auto-login so GDM unlocks it. Local-only features keep working. |
| `org.freedesktop.secrets` not available | `busctl --user list \| grep secrets`; running over SSH/tmux without a session bus | Run inside the GNOME session. For headless dev: `dbus-run-session -- bash` + `gnome-keyring-daemon --unlock`. |
| Verify a stored credential exists (no value shown) | `secret-tool search --all service jarvis-ai 2>/dev/null \| grep -v secret` | If missing, re-enter the key in `SCR-085`. Never put keys in `.env` or `settings.json` (`SEC-006`). |
| Keys lost after restoring a backup on a new machine | Expected: backups exclude keyring secrets | Re-enter provider keys ([BACKUP-RESTORE.md](../06-database/BACKUP-RESTORE.md) §3) |

### 4.8 GPU Monitoring & Acceleration

| Symptom | Diagnosis | Resolution |
| :--- | :--- | :--- |
| `SCR-053` shows GPU `N/A` on NVIDIA | `nvidia-smi` fails / `lsmod \| grep nvidia` empty | Install the proprietary driver (`ubuntu-drivers devices`). Nouveau exposes no NVML. |
| GPU shows "suspended" on a hybrid laptop | Expected: dGPU in runtime power-save ([SYSTEM-MONITORING.md](../04-desktop/SYSTEM-MONITORING.md) §4.2) | No action needed. The value updates when the GPU wakes. |
| Intel GPU utilization `N/A` | Requires perf counters/root | By design. JARVIS does not run privileged collectors. |
| Faster Whisper ignores CUDA | `python -c "import ctranslate2; print(ctranslate2.get_cuda_device_count())"` | Requires a matching CUDA/cuDNN runtime. Otherwise use `int8` CPU models (default on Tier 1/2). |

### 4.9 Startup & Security Refusals

| Symptom | Cause | Resolution |
| :--- | :--- | :--- |
| Exits immediately with "refusing to run as root" (exit `1`) | Launched with `sudo` or as root (`SEC-001`) | Launch as your normal user |
| UI shows `401` / reconnect loop | Sidecar restarted and the session token rotated | Restart the app. Never set tokens manually. Standalone dev uses `python -m jarvis.cli dev-token`. |
| `ERR_SEC_EMERGENCY_STOP_ACTIVE` on every action | Emergency Stop lockdown still active | Reset explicitly in `SCR-081` |
| `ERR_SEC_PATH_OUTSIDE_ROOT` for a folder you expect to work | Folder not approved, symlink escapes, or root target changed | Add or re-confirm the root in `SCR-080` ([FILE-MANAGEMENT.md](../04-desktop/FILE-MANAGEMENT.md)) |

---

## 5. Security & Performance Notes

- Diagnostic commands in this guide are read-only, except package installs (`sudo apt`) and user-service restarts.
- Exported diagnostics pass through `SecretRedactor`. Users should still review the zip before sharing it publicly.
- When reporting performance problems, include `SCR-057` history exports and `ollama ps` output. Idle CPU/RAM targets are `PERF-002`/`PERF-003`.

---

## 6. Edge Cases

| Edge Case | Guidance |
| :--- | :--- |
| **Nested or remote sessions (VNC, RDP, `gnome-remote-desktop`)** | Portals may route consent dialogs to the remote screen. GUI automation is disabled while a remote session is active. |
| **Virtual machines** | No backlight, battery, or thermal sensors, and often no GPU. These report `N/A` as expected. Enable 3D acceleration for WebKitGTK. |
| **Encrypted home or `noexec` `/tmp`** | `export TMPDIR="$HOME/.cache/jarvis-ai/tmp"` before launch ([INSTALLATION-GUIDE.md](INSTALLATION-GUIDE.md)) |
| **Non-GNOME desktops** | Capabilities vary ([CROSS-PLATFORM-STRATEGY.md](../04-desktop/CROSS-PLATFORM-STRATEGY.md) Tier 2) |

---

## 7. Related Documents

- [INSTALLATION-GUIDE.md](INSTALLATION-GUIDE.md) | [LOCAL-DEVELOPMENT.md](LOCAL-DEVELOPMENT.md) | [HARDWARE-REQUIREMENTS.md](HARDWARE-REQUIREMENTS.md) | [SYSTEMD-INTEGRATION.md](SYSTEMD-INTEGRATION.md) | [UPDATE-STRATEGY.md](UPDATE-STRATEGY.md)
- [ERROR-HANDLING.md](../02-architecture/ERROR-HANDLING.md) | [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) | [WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md) | [LINUX-INTEGRATION.md](../04-desktop/LINUX-INTEGRATION.md) | [BROWSER-AUTOMATION.md](../04-desktop/BROWSER-AUTOMATION.md)
