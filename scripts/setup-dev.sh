#!/usr/bin/env bash
# Create the Python venv, install backend + JS deps. No sudo; prints system packages it cannot install.
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
[[ -x "$PY" ]] || { info "creating .venv"; python3 -m venv "$VENV"; }
"$PY" -m pip install -q --upgrade pip
"$PY" -m pip install -q -e "apps/backend[dev]" websockets
info "installing npm workspaces"; npm install --no-audit --no-fund
if ! pkg-config --exists webkit2gtk-4.1 2>/dev/null || ! command -v cargo >/dev/null; then
  warn "Desktop (Tauri) build prerequisites are missing. Install them yourself (needs sudo):"
  warn "  sudo apt install libwebkit2gtk-4.1-dev libayatana-appindicator3-dev librsvg2-dev libssl-dev build-essential ffmpeg"
  warn "  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh   # Rust toolchain (user-local)"
fi
ollama_up || warn "Ollama not running. Start: $OLLAMA_BIN serve  (then: ollama pull qwen2.5:3b nomic-embed-text)"
info "setup complete"
