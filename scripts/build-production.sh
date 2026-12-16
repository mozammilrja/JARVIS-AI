#!/usr/bin/env bash
# Production build: frontend bundle + Tauri release binary. Fails clearly if prerequisites are missing.
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
npm --workspace @jarvis/desktop run build
command -v cargo >/dev/null || die "Rust toolchain missing — desktop binary cannot be built (see setup-dev.sh output)."
pkg-config --exists webkit2gtk-4.1 || die "libwebkit2gtk-4.1-dev missing — desktop binary cannot be built."
[[ -f apps/desktop/src-tauri/Cargo.toml ]] || die "apps/desktop/src-tauri is not scaffolded yet (Phase 1 task P01 Tauri shell)."
npm --workspace @jarvis/desktop run tauri build
