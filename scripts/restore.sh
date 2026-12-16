#!/usr/bin/env bash
# restore.sh <backup.db> — verify first, retain current data and restore in a SQLite transaction.
source "$(dirname "$0")/lib.sh"
SRC="${1:?usage: restore.sh <backup.db>}"
DATA="${JARVIS_DATA_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/jarvis-ai}"
[[ -f "$DEV_DIR/backend.pid" ]] && kill -0 "$(cat "$DEV_DIR/backend.pid")" 2>/dev/null && die "stop the backend first"
if [[ -e "$DATA/jarvis.db" ]]; then
  command -v fuser >/dev/null || die "Install psmisc to check for open databases."
  fuser -s "$DATA/jarvis.db" && die "stop the desktop and backend before restoring"
fi
python3 -I "$ROOT/packaging/restore.py" "$SRC" "$DATA"
info "restored $SRC"
