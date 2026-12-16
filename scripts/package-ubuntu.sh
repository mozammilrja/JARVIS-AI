#!/usr/bin/env bash
# Build .deb + AppImage via Tauri bundler (requires build-production prerequisites).
source "$(dirname "$0")/lib.sh"
bash "$ROOT/scripts/build-production.sh"
ls -1 "$ROOT"/apps/desktop/src-tauri/target/release/bundle/{deb,appimage}/* 2>/dev/null || die "no bundles produced"
