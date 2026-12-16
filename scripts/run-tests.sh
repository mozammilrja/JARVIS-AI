#!/usr/bin/env bash
# run-tests.sh [all|unit|e2e]  — e2e runs the live stack test against real Ollama.
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
mode="${1:-all}"
if [[ $mode == all || $mode == unit ]]; then
  bash scripts/run-backend.sh test
  npx turbo run test
fi
if [[ $mode == all || $mode == e2e ]]; then
  ollama_up || die "e2e needs Ollama running"
  (cd apps/backend && "$PY" -I "$ROOT/tests/integration/live_stack.py")
fi
