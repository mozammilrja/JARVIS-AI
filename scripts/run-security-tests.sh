#!/usr/bin/env bash
# Security boundary suite (TC-SEC-*): auth, origin, path traversal, symlinks, injection, approvals, audit chain, e-stop.
source "$(dirname "$0")/lib.sh"
need_venv; cd "$ROOT/apps/backend"
"$VENV/bin/pytest" -q tests/test_security.py "$@"
cd "$ROOT/apps/desktop" && npx vitest run src/features/chat/Markdown.test.tsx
