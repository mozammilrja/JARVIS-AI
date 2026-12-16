#!/usr/bin/env bash
# Backend task runner: lint | test | serve
source "$(dirname "$0")/lib.sh"
need_venv; cd "$ROOT/apps/backend"
case "${1:-test}" in
  lint) "$VENV/bin/ruff" check src tests && "$VENV/bin/ruff" format --check src tests ;;
  test) "$VENV/bin/pytest" -q "${@:2}" ;;
  *) die "usage: run-backend.sh lint|test" ;;
esac
