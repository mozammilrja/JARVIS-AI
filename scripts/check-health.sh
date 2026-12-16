#!/usr/bin/env bash
# Query the running dev backend's /ready (uses the dev token file).
source "$(dirname "$0")/lib.sh"
PORT="${JARVIS_PORT:-8765}"
[[ -f "$DEV_DIR/session.token" ]] || die "no dev session; start with npm run dev"
curl -fsS -m 5 -H "Authorization: Bearer $(cat "$DEV_DIR/session.token")" "http://127.0.0.1:$PORT/api/v1/ready" | "$PY" -m json.tool
