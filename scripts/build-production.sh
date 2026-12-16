#!/usr/bin/env bash
# Production build: Tauri release binary + .deb (frontend is built by Tauri's beforeBuildCommand).
# Note: the Python backend is not yet bundled as a sidecar binary; the installed app
# locates it via JARVIS_BACKEND_PYTHON or a `jarvis-backend` executable next to the shell.
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
command -v cargo >/dev/null || die "Rust toolchain missing — run: curl https://sh.rustup.rs -sSf | sh"
pkg-config --exists webkit2gtk-4.1 || die "libwebkit2gtk-4.1-dev missing — see scripts/setup-dev.sh."
[[ -f apps/desktop/src-tauri/Cargo.toml ]] || die "apps/desktop/src-tauri missing."
npm --workspace @jarvis/desktop run tauri -- build --bundles deb
