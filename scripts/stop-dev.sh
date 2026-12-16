#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"
if [[ -f "$DEV_DIR/backend.pid" ]]; then
  pid=$(cat "$DEV_DIR/backend.pid")
  kill "$pid" 2>/dev/null && info "stopped backend ($pid)" || true
  rm -f "$DEV_DIR/backend.pid"
fi
rm -f "$DEV_DIR/session.token" "$DEV_DIR/.env.local"
