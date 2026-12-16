#!/usr/bin/env bash
# Online, consistent SQLite backup (sqlite3 backup API) → $XDG_DATA_HOME/jarvis-ai/backups/
source "$(dirname "$0")/lib.sh"
need_venv
DATA="${JARVIS_DATA_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/jarvis-ai}"
DEST="${1:-$DATA/backups}"; mkdir -p "$DEST"; chmod 700 "$DEST"
OUT="$DEST/jarvis-$(date +%Y%m%d-%H%M%S).db"
"$PY" - "$DATA/jarvis.db" "$OUT" <<'PY'
import sqlite3, sys
src = sqlite3.connect(sys.argv[1]); dst = sqlite3.connect(sys.argv[2])
src.backup(dst); dst.close()
ok = sqlite3.connect(sys.argv[2]).execute("PRAGMA integrity_check").fetchone()[0]
print(ok); sys.exit(0 if ok == "ok" else 1)
PY
chmod 600 "$OUT"; info "backup written: $OUT"
