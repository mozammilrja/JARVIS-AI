#!/usr/bin/env bash
# Measured benchmarks → .jarvis/evidence/. Never estimates.
source "$(dirname "$0")/lib.sh"
need_venv; cd "$ROOT"; mkdir -p .jarvis/evidence
info "sqlite-vec hybrid search (POC-02)"; "$PY" -I spikes/poc02_sqlite_vec.py > .jarvis/evidence/bench-sqlite-vec.json
if ollama_up; then
  info "Ollama latency/tool-calls (POC-05)"
  models=$("$PY" -c 'import json,urllib.request;print(" ".join(m["name"] for m in json.load(urllib.request.urlopen("http://127.0.0.1:11434/api/tags"))["models"] if "embed" not in m["name"]))')
  # shellcheck disable=SC2086
  "$PY" -I spikes/poc05_ollama_bench.py $models > .jarvis/evidence/bench-ollama.json
  info "live stack (startup, RSS, chat round-trip)"; (cd apps/backend && "$PY" -I "$ROOT/tests/integration/live_stack.py" >/dev/null)
else warn "Ollama not running — skipped LLM benchmarks"; fi
info "frontend bundle"; npm --workspace @jarvis/desktop run build >/dev/null
du -k apps/desktop/dist/assets/*.js | sort -n | tail -3 > .jarvis/evidence/bench-bundle.txt
info "results in .jarvis/evidence/"; ls -1 .jarvis/evidence
