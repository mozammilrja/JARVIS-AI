# Installation Guide — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Provide clear, verified end-user installation, first-run onboarding, Ollama model provisioning, and clean uninstallation procedures for **JARVIS AI** on **Ubuntu 24.04 LTS (GNOME, Wayland & X11)**.

---

## 2. Scope

- **In Scope:**
  - Pre-flight platform verification (desktop session, PipeWire, GNOME Keyring, `xdg-desktop-portal-gnome`).
  - Installing via official `.deb` package (recommended for Ubuntu 24.04) or portable `.AppImage`.
  - Installing and verifying Ollama + baseline local models.
  - XDG user data/config/cache directory initialization and Onboarding Wizard (`SCR-001`–`SCR-006`) checks.
  - Safe uninstallation and optional data/keyring purge.
- **Out of Scope:**
  - Building from source ([LOCAL-DEVELOPMENT.md](LOCAL-DEVELOPMENT.md)).
  - Configuring optional background autostart ([SYSTEMD-INTEGRATION.md](SYSTEMD-INTEGRATION.md)).

---

## 3. Dependencies

| Dependency | Requirement | Reference |
| :--- | :--- | :--- |
| **Supported OS** | Ubuntu 24.04 LTS (`amd64`), GNOME 46 (Wayland or X11) | [HARDWARE-REQUIREMENTS.md](HARDWARE-REQUIREMENTS.md) |
| **Desktop Services** | `pipewire-pulse`, `gnome-keyring` (`libsecret`), `xdg-desktop-portal-gnome` | [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) |
| **Distribution Artifacts** | Signed `.deb` or `.AppImage` + `SHA256SUMS` | [UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md) |
| **Local AI Daemon** | Ollama (`127.0.0.1:11434`) | [ADR-001-LOCAL-FIRST.md](../15-decisions/ADR-001-LOCAL-FIRST.md) |

---

## 4. Installation Flow & Procedures

### 4.1 End-to-End Installation Flow

```mermaid
flowchart TD
    Pre["1. Verify Ubuntu 24.04 + Checksums"] --> Pkg{"Choose Artifact"}
    Pkg -->|".deb (Recommended)"| Deb["sudo apt install ./jarvis-ai_*.deb"]
    Pkg -->|".AppImage"| AppImg["Install libfuse2t64 + chmod +x .AppImage"]
    Deb --> Ollama["2. Install Ollama & Pull Baseline Models"]
    AppImg --> Ollama
    Ollama --> Launch["3. Launch as Unprivileged User (jarvis-ai)"]
    Launch --> Onboard["4. Complete Onboarding Wizard (SCR-001..SCR-006)\nHardware | Portals | Keyring | Models | Mic"]
    Onboard --> Ready["Ready (Command Center + Voice Orb + Tray)"]
```

### 4.2 Step 1 — Pre-Flight Verification

Run as your normal unprivileged desktop user:

```bash
lsb_release -ds                      # Expect: Ubuntu 24.04.x LTS
echo "Session: $XDG_SESSION_TYPE"    # Expect: wayland or x11
systemctl --user is-active pipewire pipewire-pulse xdg-desktop-portal
```

Verify artifact integrity before installing:

```bash
sha256sum -c SHA256SUMS --ignore-missing
# Optional GPG signature verification against project release key:
gpg --verify SHA256SUMS.asc SHA256SUMS
```

### 4.3 Step 2A — Install via `.deb` Package (Recommended)

`apt` automatically resolves system runtime dependencies (`libwebkit2gtk-4.1-0`, `libsecret-1-0`, `libayatana-appindicator3-1`, `pipewire-pulse`, `ffmpeg`, `xdg-desktop-portal-gnome`):

```bash
sudo apt-get update
sudo apt-get install -y ./jarvis-ai_1.0.0_amd64.deb
```

If GNOME Shell does not yet show system tray icons (`SCR-089`), ensure the Ubuntu AppIndicator extension is installed and enabled:

```bash
sudo apt-get install -y gnome-shell-extension-appindicator
gnome-extensions enable ubuntu-appindicators@ubuntu.com || true
```

### 4.4 Step 2B — Install via Portable `.AppImage`

Ubuntu 24.04 ships `fuse3` by default without `libfuse2`, which AppImage Type-2 runtimes require unless extracted:

```bash
sudo apt-get update && sudo apt-get install -y libfuse2t64 pipewire-pulse ffmpeg
mkdir -p ~/.local/bin
mv jarvis-ai_1.0.0_amd64.AppImage ~/.local/bin/jarvis-ai.AppImage
chmod +x ~/.local/bin/jarvis-ai.AppImage
```

*(Optional desktop menu entry for AppImage)* Create `~/.local/share/applications/jarvis-ai.desktop` pointing `Exec=%h/.local/bin/jarvis-ai.AppImage` and `StartupWMClass=jarvis-ai`.

### 4.5 Step 3 — Install Ollama & Provision Local Models

```bash
curl -fsSL https://ollama.com/install.sh | sh
systemctl is-active ollama

# Baseline recommended models (adjust for 8 GB vs 16+ GB RAM per HARDWARE-REQUIREMENTS.md)
ollama pull qwen2.5:7b          # Use qwen2.5:3b on 8 GB CPU-only laptops
ollama pull nomic-embed-text    # Required for local RAG & memory vector indexing
```

### 4.6 Step 4 — First Launch & XDG Directory Layout

Launch JARVIS AI from the GNOME Applications grid or terminal as your **normal user** (`NEVER sudo`):

```bash
jarvis-ai
```

On first launch, JARVIS AI initializes strictly user-owned XDG paths:

| XDG Path | Purpose | Permissions |
| :--- | :--- | :--- |
| `~/.local/share/jarvis-ai/jarvis.db` | Primary SQLite WAL + FTS5 + `sqlite-vec` DB | `0700` dir / `0600` file |
| `~/.local/share/jarvis-ai/backups/` | Pre-migration & user-triggered snapshots | `0700` dir |
| `~/.local/share/jarvis-ai/models/` | Downloaded Whisper, Piper/Kokoro, RapidOCR weights | `0750` dir |
| `~/.config/jarvis-ai/` | Non-secret UI/workspace configuration (`settings.json`) | `0700` dir |
| `~/.cache/jarvis-ai/` | Temporary logs, staged update downloads, transient caches | `0700` dir |

Complete the **Onboarding Wizard (`SCR-001`–`SCR-006`)**:
1. **System & Display Check (`SCR-002`):** Confirms non-root user, Wayland/X11 adapter mode, RAM/GPU profile.
2. **AI & Ollama Check (`SCR-003`):** Verifies `127.0.0.1:11434` connectivity and model availability (or configures optional API keys in GNOME Keyring).
3. **Voice & Audio Check (`SCR-004`):** Verifies PipeWire microphone capture, Silero VAD signal level, and TTS playback.
4. **Desktop & Portal Permissions (`SCR-005`):** Grants optional XDG Desktop Portal consent for screen capture / global shortcuts.
5. **Privacy & Workspace Roots (`SCR-006`):** Defines approved filesystem boundaries (`PathGuard`, `SEC-004`).

### 4.7 Clean Uninstallation

- **Remove binary only (preserve user memories, DB, and backups):**
  ```bash
  sudo apt-get remove -y jarvis-ai
  ```
- **Full removal including user data & keyring secrets:**
  ```bash
  systemctl --user disable --now jarvis-ai.service 2>/dev/null || true
  sudo apt-get purge -y jarvis-ai
  rm -rf ~/.local/share/jarvis-ai ~/.config/jarvis-ai ~/.cache/jarvis-ai
  # Optional: remove stored credentials from GNOME Keyring using Seahorse ("Passwords and Keys") or secret-tool
  ```

---

## 5. Security & Performance Notes

- **Privileges Boundary (`SEC-001`):** `sudo` is used **only** for `apt-get install`. Launching `sudo jarvis-ai` or running the backend as `root` aborts immediately with exit code `1`.
- **Verified Provenance:** Always verify `SHA256SUMS` and GPG signatures before running `dpkg`/`apt` or executing an `.AppImage`.
- **Keyring Readiness (`SEC-006`):** Cloud LLM keys and MCP tokens are stored exclusively in GNOME Keyring (`service="jarvis-ai"`), never in `~/.config/jarvis-ai/` JSON files.
- **Cold Start Target (`PERF-001`):** `.deb` installation uses an unpacked `onedir` Python sidecar in `/usr/lib/jarvis-ai/sidecar/` to meet the `< 3.0s` interactive startup target without self-extraction lag.

---

## 6. Edge Cases

| Edge Case | Symptom | Resolution |
| :--- | :--- | :--- |
| **AppImage fails with `dlopen(): error loading libfuse.so.2`** | Fresh Ubuntu 24.04 lacks `libfuse2t64` | Install `sudo apt-get install -y libfuse2t64` or extract once via `./jarvis-ai.AppImage --appimage-extract-and-run`. |
| **AppImage sandbox blocked by Ubuntu 24.04 AppArmor** | Unprivileged user namespace creation denied | Prefer the `.deb` package, or review Ubuntu 24.04 AppArmor userns profile guidance in [TROUBLESHOOTING.md](TROUBLESHOOTING.md). |
| **System Tray Icon Invisible on GNOME 46** | Main window closes or hides with no top-bar icon | Install/enable `gnome-shell-extension-appindicator` and log out/in once, or disable "Close to Tray" in Settings. |
| **Offline-Only Installation (`ADR-001`)** | Workstation has no internet at runtime | Pre-stage `.deb`, Ollama binary/models, and Piper/Whisper weights on USB; skip optional cloud keys in `SCR-003`. |
| **User Home Encrypted or `noexec` `/tmp`** | AppImage or Python temp extraction fails | Export `TMPDIR="$HOME/.cache/jarvis-ai/tmp"` before launch and prefer `.deb` installation. |

---

## 7. Related Documents

- [HARDWARE-REQUIREMENTS.md](HARDWARE-REQUIREMENTS.md) | [UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md) | [SYSTEMD-INTEGRATION.md](SYSTEMD-INTEGRATION.md) | [UPDATE-STRATEGY.md](UPDATE-STRATEGY.md) | [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) | [SECRET-MANAGEMENT.md](../09-security/SECRET-MANAGEMENT.md) | [DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md)
