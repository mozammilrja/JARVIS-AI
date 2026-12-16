# Local Development Setup — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the reproducible **Ubuntu 24.04 LTS** developer workstation setup, monorepo toolchain initialization, environment configuration, and local hot-reload workflow for JARVIS AI across its Tauri 2 (Rust), React/TypeScript (Vite), Python 3.12+ (FastAPI), and Ollama subsystems.

---

## 2. Scope

- **In Scope:**
  - Host OS system packages on Ubuntu 24.04 LTS (`Noble Numbat`, GNOME 46, Wayland & X11).
  - Toolchain installation for **Node 20+**, **Rust (stable)**, **Python 3.12+**, and **Ollama**.
  - Monorepo bootstrapping (`npm workspaces` + Turborepo), OpenAPI/WebSocket type generation (`codegen`), and local dev server orchestration.
  - Pre-commit quality checks (`ruff`, `eslint`, `prettier`, `tsc`, `cargo clippy`).
- **Out of Scope:**
  - Production `.deb` / `.AppImage` bundling ([UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md)).
  - End-user installation without source code ([INSTALLATION-GUIDE.md](INSTALLATION-GUIDE.md)).

---

## 3. Dependencies

| Dependency | Version / Component | Purpose | Reference |
| :--- | :--- | :--- | :--- |
| **Operating System** | Ubuntu 24.04 LTS (GNOME 46) | Primary Wayland/X11 desktop target | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) |
| **Node.js & npm** | Node `>= 20.11 LTS` | Turborepo, React/Vite UI, Playwright | [MONOREPO-ARCHITECTURE.md](../02-architecture/MONOREPO-ARCHITECTURE.md) |
| **Rust Toolchain** | `rustup` stable (`>= 1.78`) | Tauri 2 native desktop shell (`src-tauri`) | [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) |
| **Python** | `3.12+` (`python3.12`, `uv`) | FastAPI backend, voice/OCR/RAG pipelines | [BACKEND-ARCHITECTURE.md](../02-architecture/BACKEND-ARCHITECTURE.md) |
| **Local AI Runtime** | Ollama (`127.0.0.1:11434`) | Local LLM, VLM, and embedding inference | [HARDWARE-REQUIREMENTS.md](HARDWARE-REQUIREMENTS.md) |
| **System Libraries** | WebKitGTK 4.1, `libsecret`, PipeWire, XDG Portals | Native webview, keyring, audio, Wayland control | [SECURITY-ARCHITECTURE.md](../09-security/SECURITY-ARCHITECTURE.md) |

---

## 4. Development Architecture & Procedures

### 4.1 Local Development Topology

```mermaid
flowchart LR
    subgraph DevHost["Ubuntu 24.04 Developer Workstation (Unprivileged User)"]
        Vite["Vite Dev Server\n127.0.0.1:5173 (HMR)"]
        Tauri["Tauri 2 Dev Shell\n(cargo tauri dev)"]
        FastAPI["FastAPI Backend\n127.0.0.1:ephemeral / 8765\n(uvicorn --reload)"]
        Ollama["Ollama Daemon\n127.0.0.1:11434"]
        DB[("SQLite WAL + FTS5 + sqlite-vec\n~/.local/share/jarvis-ai/jarvis.db")]
        Keyring["GNOME Keyring\n(libsecret)"]
    end

    Tauri -->|"Loads UI HMR"| Vite
    Tauri <-->|"IPC + stdin Session Token"| FastAPI
    Vite <-->|"REST /api/v1 + WS /ws/v1/events"| FastAPI
    FastAPI <-->|"Async SQL"| DB
    FastAPI <-->|"Local HTTP"| Ollama
    Tauri <-->|"Secret Lookup"| Keyring
```

### 4.2 Step 1 — Install Ubuntu 24.04 System Dependencies

Install native build headers for Tauri 2 (WebKitGTK 4.1), GNOME AppIndicator tray support, `libsecret` keyring, PipeWire audio capture, OCR, and Python 3.12 tooling:

```bash
sudo apt-get update && sudo apt-get install -y --no-install-recommends \
  build-essential curl wget git pkg-config file ca-certificates \
  libwebkit2gtk-4.1-dev libgtk-3-dev librsvg2-dev \
  libayatana-appindicator3-dev libsecret-1-dev libxdo-dev libssl-dev \
  python3.12 python3.12-venv python3.12-dev sqlite3 libsqlite3-dev \
  pipewire pipewire-pulse portaudio19-dev libsndfile1 ffmpeg \
  tesseract-ocr tesseract-ocr-eng libatspi2.0-dev \
  xdg-desktop-portal xdg-desktop-portal-gnome gnome-shell-extension-appindicator
```

Verify core desktop runtime capabilities before cloning:

```bash
echo "Session: $XDG_SESSION_TYPE"
systemctl --user is-active pipewire pipewire-pulse xdg-desktop-portal
python3.12 -c "import sqlite3; conn = sqlite3.connect(':memory:'); conn.enable_load_extension(True); print('sqlite3 load_extension OK')"
```

### 4.3 Step 2 — Install Node 20+, Rust, `uv`, and Ollama

```bash
# 1. Node.js 20 LTS (via NodeSource or nvm)
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt-get install -y nodejs
node -v && npm -v

# 2. Rust toolchain (user-local via rustup)
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
source "$HOME/.cargo/env"
rustup component add clippy rustfmt

# 3. uv (fast deterministic Python 3.12 package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh
source "$HOME/.local/bin/env"

# 4. Ollama local runtime + baseline dev models
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen2.5:7b
ollama pull nomic-embed-text
```

### 4.4 Step 3 — Bootstrap the Monorepo

```bash
git clone <repository-url> jarvis-ai
cd jarvis-ai

# Install JS workspace dependencies (root, apps/desktop, packages/*)
npm ci

# Create Python 3.12 virtual environment and install backend dev dependencies
cd apps/backend
uv venv --python 3.12 .venv
source .venv/bin/activate
uv sync --extra dev
cd ../..

# Generate TypeScript interfaces & WS schemas from docs/07-api/OPENAPI.yaml
npm run codegen
```

### 4.5 Step 4 — Environment Variables & Local Configuration

Copy the local development template if running the backend standalone outside Tauri sidecar supervision:

```bash
cp apps/backend/.env.example apps/backend/.env.local
```

Recommended local environment settings:

| Variable | Default / Dev Value | Purpose |
| :--- | :--- | :--- |
| `JARVIS_ENV` | `development` | Enables relaxed Vite `http://localhost:5173` CORS origin (`API-008`) |
| `JARVIS_HOST` | `127.0.0.1` | Mandatory loopback bind (`SEC-008`); never `0.0.0.0` |
| `JARVIS_PORT` | `8765` (standalone) / `0` (Tauri sidecar) | Ephemeral port in Tauri mode; fixed port for API-only backend dev |
| `JARVIS_DATA_DIR` | `~/.local/share/jarvis-ai-dev` | Isolates dev SQLite WAL DB and backups from production data |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Local Ollama inference endpoint |
| `JARVIS_LOG_LEVEL` | `DEBUG` | Verbose structured logging (still filtered by `SecretRedactor`) |

### 4.6 Step 5 — Running & Verifying the Dev Loops

1. **Full Desktop Hot-Reload Loop (Tauri + Vite + Sidecar):**
   ```bash
   npm run dev
   ```
   Tauri compiles `apps/desktop/src-tauri`, launches Vite HMR on `127.0.0.1:5173`, spawns the Python backend from `apps/backend/.venv/bin/python`, injects the ephemeral 256-bit session token over `stdin`, and opens the main window + Voice Orb.

2. **Backend-Only API Development (FastAPI + SQLite):**
   ```bash
   cd apps/backend && source .venv/bin/activate
   uvicorn jarvis.main:app --host 127.0.0.1 --port 8765 --reload
   ```
   In standalone dev mode, generate a short-lived local dev token via `python -m jarvis.cli dev-token` instead of disabling authentication.

3. **Pre-PR Local Verification Suite:**
   ```bash
   npm run lint          # ESLint + Ruff + cargo clippy
   npm run typecheck     # tsc --noEmit + pyright/mypy
   npm run test          # Vitest + Pytest + cargo test
   python3 scripts/validate-docs.py
   ```

---

## 5. Security & Performance Notes

- **Non-Root Enforcement (`SEC-001`):** Never run `npm run dev`, `cargo tauri dev`, or `uvicorn` with `sudo` or as `root`. The FastAPI startup guard rejects `os.geteuid() == 0` with exit code `1`.
- **No Plaintext Secrets in Repo (`SEC-006`):** Cloud API keys for optional provider testing must be stored in GNOME Keyring via the UI or `secret-tool`, never committed in `.env` files.
- **Dev Token Hygiene (`SEC-008`):** Tauri passes the per-boot session token over `stdin` rather than CLI flags so tokens never appear in `ps aux`. Standalone dev mode binds strictly to `127.0.0.1`.
- **On-Demand Model Memory (`PERF-008`):** During UI/API iteration, keep `ModelLifecycleManager` idle unload enabled (default `300s`) and optionally use smaller dev models (`qwen2.5:3b`, `whisper:base`) to preserve RAM for Rust/Vite compilation.
- **Turborepo Cache Hygiene:** Configure `turbo.json` outputs carefully (`dist/**`, `.vite/**`) and exclude `.venv/**`, SQLite `.db*` files, and `src-tauri/target/debug/incremental` from task hashes where appropriate.

---

## 6. Edge Cases

| Edge Case | Impact | Mitigation |
| :--- | :--- | :--- |
| **Custom Python without `enable_load_extension`** | `sqlite-vec` fails to load at backend startup | Always use Ubuntu 24.04 system `python3.12` or `uv`-managed CPython 3.12 builds verified with `conn.enable_load_extension(True)`. |
| **WebKitGTK DMA-BUF Blank Window on NVIDIA/Wayland** | `cargo tauri dev` opens an empty transparent/black window | Export `WEBKIT_DISABLE_DMABUF_RENDERER=1` in the dev shell; see [TROUBLESHOOTING.md](TROUBLESHOOTING.md). |
| **SSH / Tmux Session Missing D-Bus Keyring** | `libsecret` / `ashpd` calls fail with `org.freedesktop.secrets` unavailable | Run dev commands inside the active GNOME desktop terminal or wrap headless tests with `dbus-run-session`. |
| **Port `5173` Already Occupied** | Vite fails or binds to `5174`, mismatching `devUrl` in `tauri.conf.json` | Enforce `strictPort: true` in `vite.config.ts` and terminate stale Vite processes (`ss -tlnp \| grep 5173`). |
| **Orphaned Python Reload Worker** | `uvicorn --reload` leaves zombie child holding SQLite WAL lock after crash | Tauri parent-PID watchdog (`os.getppid()`) terminates orphaned workers within 2 seconds; check `pgrep -af jarvis`. |

---

## 7. Related Documents

- [HARDWARE-REQUIREMENTS.md](HARDWARE-REQUIREMENTS.md) | [INSTALLATION-GUIDE.md](INSTALLATION-GUIDE.md) | [CI-CD.md](CI-CD.md) | [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- [MONOREPO-ARCHITECTURE.md](../02-architecture/MONOREPO-ARCHITECTURE.md) | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) | [DESKTOP-ARCHITECTURE.md](../02-architecture/DESKTOP-ARCHITECTURE.md) | [BACKEND-ARCHITECTURE.md](../02-architecture/BACKEND-ARCHITECTURE.md)
