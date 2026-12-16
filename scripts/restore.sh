#!/usr/bin/env bash
# restore.sh <backup.db> — verifies integrity, keeps the current DB as .pre-restore, requires backend stopped.
source "$(dirname "$0")/lib.sh"
need_venv
SRC="${1:?usage: restore.sh <backup.db>}"
DATA="${JARVIS_DATA_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/jarvis-ai}"
[[ -f "$DEV_DIR/backend.pid" ]] && kill -0 "$(cat "$DEV_DIR/backend.pid")" 2>/dev/null && die "stop the backend first (scripts/stop-dev.sh)"
"$PY" -c "import sqlite3,sys; r=sqlite3.connect(sys.argv[1]).execute('PRAGMA integrity_check').fetchone()[0]; sys.exit(r!='ok')" "$SRC" || die "backup failed integrity check"
[[ -f "$DATA/jarvis.db" ]] && cp -p "$DATA/jarvis.db" "$DATA/jarvis.db.pre-restore"
rm -f "$DATA/jarvis.db-wal" "$DATA/jarvis.db-shm"
cp "$SRC" "$DATA/jarvis.db"; chmod 600 "$DATA/jarvis.db"
info "restored $SRC (previous DB kept as jarvis.db.pre-restore)"
