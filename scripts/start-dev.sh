#!/usr/bin/env bash
# Start backend (loopback, per-boot token) + Vite dev server. Ctrl+C stops both.
source "$(dirname "$0")/lib.sh"
need_venv; cd "$ROOT"
mkdir -p "$DEV_DIR"; chmod 700 "$DEV_DIR"
ollama_up || warn "Ollama is not running — chat will report ERR_AI_PROVIDER_OFFLINE. Start: $OLLAMA_BIN serve"
TOKEN="$("$PY" -c 'import secrets; print(secrets.token_urlsafe(32))')"
PORT="${JARVIS_PORT:-8765}"
umask 077
printf '%s\n' "$TOKEN" > "$DEV_DIR/session.token"
# Dev-only: Vite injects these into the browser bundle. Never used by packaged builds (Tauri IPC instead).
printf 'VITE_JARVIS_PORT=%s\nVITE_JARVIS_TOKEN=%s\n' "$PORT" "$TOKEN" > "$DEV_DIR/.env.local"
export JARVIS_DEV=1
"$PY" -m jarvis.main --token-file "$DEV_DIR/session.token" --port "$PORT" > "$DEV_DIR/backend.port" 2> "$DEV_DIR/backend.log" &
echo $! > "$DEV_DIR/backend.pid"
for _ in $(seq 50); do curl -fsS -m 1 "http://127.0.0.1:$PORT/api/v1/health" >/dev/null 2>&1 && break; sleep 0.1; done
curl -fsS -m 1 "http://127.0.0.1:$PORT/api/v1/health" >/dev/null || { tail -20 "$DEV_DIR/backend.log"; die "backend failed to start"; }
info "backend on http://127.0.0.1:$PORT (logs: .jarvis/dev/backend.log)"
trap 'bash "$ROOT/scripts/stop-dev.sh"' EXIT INT TERM
info "UI on http://127.0.0.1:1420"
npm --workspace @jarvis/desktop run dev
