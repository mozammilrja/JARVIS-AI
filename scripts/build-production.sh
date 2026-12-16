#!/usr/bin/env bash
# Build the embedded frontend and the relocatable sidecar. Both packages use these exact binaries.
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
(( EUID != 0 )) || die "Build as a standard user"
[[ $(uname -m) == x86_64 ]] || die "Packaging currently targets Linux amd64"
pkg-config --exists webkit2gtk-4.1 || die "libwebkit2gtk-4.1-dev missing — see scripts/setup-dev.sh."
python3 packaging/version.py
npm --workspace @jarvis/desktop run tauri -- build --ci --no-bundle -- --locked
bash packaging/freeze.sh
