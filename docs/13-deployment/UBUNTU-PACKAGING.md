# Ubuntu Packaging Specification (.deb & AppImage) — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the build, dependency bundling, desktop integration, and artifact verification architecture for packaging JARVIS AI as native **`.deb`** packages and portable **`.AppImage`** bundles on **Ubuntu 24.04 LTS (`amd64`)**.

---

## 2. Scope

- **In Scope:**
  - Bundling the Tauri 2 Rust binary, Vite/React static frontend, and Python 3.12 FastAPI sidecar (`sqlite-vec`, `onnxruntime`, voice/OCR libraries).
  - `.deb` control metadata, filesystem FHS layout, maintainer scripts, and runtime APT dependencies.
  - `.AppImage` `AppDir` structure, `linuxdeploy` integration, and Ubuntu 24.04 WebKitGTK/FUSE compatibility rules.
  - XDG `.desktop` entries, icons, AppStream metainfo, and SHA-256/GPG signing.
- **Out of Scope:**
  - Snap or Flatpak store sandboxing (deferred post-1.0 because strict Flatpak portals constrain local developer IDE/Git/Docker tool orchestration).
  - Windows `.msi`/`.exe` or macOS `.dmg` installers (future phase per [ADR-007](../15-decisions/ADR-007-CROSS-PLATFORM.md)).

---

## 3. Dependencies

| Dependency | Role | Reference |
| :--- | :--- | :--- |
| **Tauri 2 CLI & Bundler** | Compiles Rust shell & produces `.deb` / `.AppImage` | [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) |
| **Python Sidecar Runtime** | Relocatable Python 3.12 `onedir` bundle (`PyInstaller` / `python-build-standalone`) | [BACKEND-ARCHITECTURE.md](../02-architecture/BACKEND-ARCHITECTURE.md) |
| **Monorepo Build Pipeline** | Produces `packages/shared-types` and `apps/desktop/dist` | [MONOREPO-ARCHITECTURE.md](../02-architecture/MONOREPO-ARCHITECTURE.md) |
| **Release CI Pipeline** | Executes clean-room Ubuntu 24.04 builds & signing | [CI-CD.md](CI-CD.md) |

---

## 4. Packaging Architecture & Procedures

### 4.1 Build & Bundling Pipeline

```mermaid
flowchart LR
    Codegen["1. OpenAPI Codegen\npackages/shared-types"] --> Vite["2. Frontend Build\nVite dist/"]
    PySrc["apps/backend\nPython 3.12 + sqlite-vec"] --> Sidecar["3. Sidecar Freeze (onedir)\nbin/jarvis-backend + vec0.so"]
    Vite --> TauriBuild["4. cargo tauri build\n--bundles deb,appimage"]
    Sidecar -->|"externalBin / resources"| TauriBuild
    TauriBuild --> Deb["jarvis-ai_<ver>_amd64.deb"]
    TauriBuild --> AppImg["jarvis-ai_<ver>_amd64.AppImage"]
    Deb & AppImg --> Verify["5. Clean Ubuntu 24.04 Test\nlintian + smoke boot"]
    Verify --> Sign["6. SHA256SUMS + GPG Sign"]
```

### 4.2 Python Sidecar Bundling Strategy (`onedir` vs `onefile`)

- **Selected Strategy: `onedir` Relocatable Bundle** (never `onefile` self-extracting archives).
  - `onefile` extracts hundreds of megabytes of Python/ONNX shared objects into `/tmp` on every cold launch, violating the `< 3.0s` startup target (`PERF-001`) and failing on `noexec` `/tmp` mounts.
  - `onedir` places the sidecar binary and shared libraries cleanly under `/usr/lib/jarvis-ai/sidecar/` (`.deb`) or `usr/lib/jarvis-ai/sidecar/` inside `AppDir` (`.AppImage`), starting in `< 350 ms`.
- **Critical Native Extensions Included & Verified in Sidecar:**
  - `sqlite_vec` (`vec0.so`) explicitly collected via hook/data rule and tested with `sqlite3.Connection.enable_load_extension(True)`.
  - `onnxruntime`, `faster_whisper` (`ctranslate2`), `piper_tts` (`espeak-ng-data`), `sounddevice` (linking system `libportaudio2`).
  - Heavy LLM weights and Ollama binaries are **never** bundled inside the `.deb` or `.AppImage` to keep package size under `~350 MB`.

### 4.3 `.deb` Package Layout & Control Specification

| Installed Path | Owner / Mode | Purpose |
| :--- | :--- | :--- |
| `/usr/bin/jarvis-ai` | `root:root 0755` | Tauri 2 Rust desktop executable |
| `/usr/lib/jarvis-ai/sidecar/` | `root:root 0755` | Frozen `onedir` Python 3.12 FastAPI backend + `vec0.so` |
| `/usr/lib/systemd/user/jarvis-ai.service` | `root:root 0644` | Optional `systemd --user` unit (disabled by default) |
| `/usr/share/applications/jarvis-ai.desktop` | `root:root 0644` | GNOME desktop launcher (`StartupWMClass=jarvis-ai`) |
| `/usr/share/icons/hicolor/*/apps/jarvis-ai.png` | `root:root 0644` | Multi-resolution application & tray icons (`32x32` to `512x512`, SVG) |
| `/usr/share/metainfo/ai.jarvis.desktop.metainfo.xml` | `root:root 0644` | AppStream metadata for GNOME Software |

Required `DEBIAN/control` runtime dependencies tailored specifically for **Ubuntu 24.04 LTS**:

```text
Package: jarvis-ai
Version: 1.0.0
Architecture: amd64
Section: utils
Priority: optional
Maintainer: JARVIS AI Maintainers <maintainers@jarvis-ai.local>
Depends: libc6 (>= 2.39), libwebkit2gtk-4.1-0, libgtk-3-0, libayatana-appindicator3-1, libsecret-1-0, libsqlite3-0, libportaudio2, libsndfile1, pipewire-pulse, ffmpeg, xdg-desktop-portal, xdg-desktop-portal-gnome
Recommends: tesseract-ocr, gnome-shell-extension-appindicator
Suggests: ollama
Description: Local-first AI desktop assistant for Ubuntu 24.04 LTS
```

**Maintainer Script Rules (`postinst` / `prerm`):**
- `postinst` updates desktop/icon caches (`update-desktop-database`, `gtk-update-icon-cache`) **only**.
- `postinst` MUST **never** start `jarvis-ai`, pull models, touch `/root`, or write files into `/home/*`.

### 4.4 `.AppImage` Packaging Strategy

- **Host-Linked System Libraries (Do NOT Bundle):** Following Tauri/AppImage best practices on glibc 2.39+, exclude `libwebkit2gtk-4.1`, `libjavascriptcoregtk-4.1`, `libc`, `libstdc++`, `libGL`/`libEGL`, and `libpipewire` so the AppImage uses the host Ubuntu 24.04 graphics, Wayland, and audio drivers cleanly.
- **AppRun Wrapper:** Sets `APPDIR`, prepends `${APPDIR}/usr/lib/jarvis-ai/sidecar` only where required by Python's sidecar launcher (not globally overriding host `LD_LIBRARY_PATH` for WebKitGTK), and invokes `${APPDIR}/usr/bin/jarvis-ai "$@"`.
- **Build Flag on Ubuntu 24.04:** Set `NO_STRIP=true` when `linuxdeploy` encounters newer `.relr.dyn` ELF sections on Ubuntu 24.04 system libraries if stripping fails.

### 4.5 Package Verification Checklist

```bash
# Inspect .deb metadata and file tree
dpkg-deb -I jarvis-ai_1.0.0_amd64.deb
dpkg-deb -c jarvis-ai_1.0.0_amd64.deb
lintian --no-tag-display-limit jarvis-ai_1.0.0_amd64.deb

# Clean container install test (Ubuntu 24.04)
docker run --rm -v "$PWD:/dist" ubuntu:24.04 bash -c \
  "apt-get update && apt-get install -y /dist/jarvis-ai_1.0.0_amd64.deb && /usr/lib/jarvis-ai/sidecar/jarvis-backend --check"
```

---

## 5. Security & Performance Notes

- **Zero SUID / Zero System Daemon (`SEC-001`):** No file in `.deb` or `.AppImage` may carry SUID/SGID bits, and no `/etc/systemd/system/` unit is ever shipped.
- **No UPX Compression:** Binary packers like UPX break deterministic hash checks, degrade cold-start paging, and can corrupt `sqlite-vec` / `onnxruntime` shared-library loading.
- **Origin & Integrity Verification:** Release pipelines generate `SHA256SUMS` and detached GPG/Cosign signatures consumed by [INSTALLATION-GUIDE.md](INSTALLATION-GUIDE.md) and [UPDATE-STRATEGY.md](UPDATE-STRATEGY.md).
- **Minimal Attack Surface:** Frontend static assets are embedded in the Tauri binary (`tauri://localhost`); no local HTTP file server serves UI assets in production (`API-008`).

---

## 6. Edge Cases

| Edge Case | Cause | Handling |
| :--- | :--- | :--- |
| **`libayatana-appindicator3-1` vs Legacy `libappindicator3-1`** | Ubuntu 24.04 removed legacy `libappindicator3-1` from default repos | `.deb` Depends strictly specifies `libayatana-appindicator3-1`. |
| **`sqlite-vec` `vec0.so` Not Found in Frozen Sidecar** | Bundler misses non-Python `.so` data files | Explicit PyInstaller `--collect-data sqlite_vec` hook + `--check` smoke test during packaging CI. |
| **AppImage Fails on Host Without `libfuse2t64`** | Ubuntu 24.04 ships FUSE 3 only | Document `libfuse2t64` requirement and `--appimage-extract-and-run` fallback in [INSTALLATION-GUIDE.md](INSTALLATION-GUIDE.md). |
| **Wayland Dock Icon Grouping Mismatch** | GNOME docks Tauri window under generic icon | `StartupWMClass=jarvis-ai` in `.desktop` must exactly match Tauri `identifier` / GTK `prgname`. |
| **Ubuntu 24.04 AppArmor UserNS Restriction** | AppImage or WebKit sandbox blocked under strict AppArmor | Prefer `.deb` package (`/usr/bin/jarvis-ai` ships standard system installation) and document userns AppArmor profile in [TROUBLESHOOTING.md](TROUBLESHOOTING.md). |

---

## 7. Related Documents

- [INSTALLATION-GUIDE.md](INSTALLATION-GUIDE.md) | [SYSTEMD-INTEGRATION.md](SYSTEMD-INTEGRATION.md) | [CI-CD.md](CI-CD.md) | [UPDATE-STRATEGY.md](UPDATE-STRATEGY.md) | [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) | [MONOREPO-ARCHITECTURE.md](../02-architecture/MONOREPO-ARCHITECTURE.md) | [ADR-002-TAURI.md](../15-decisions/ADR-002-TAURI.md)
