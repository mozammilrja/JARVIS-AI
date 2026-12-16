# Resume — JARVIS AI Implementation

1. Read `docs/14-roadmap/IMPLEMENTATION-TRACKER.md` §4–§7 and `.jarvis/implementation-state.json`.
2. Read `docs/16-validation/phase-reports/PHASE-00-REPORT.md` for gate outcomes and blockers.
3. Dev environment: `bash scripts/setup-dev.sh`, then `npm run dev` (backend on 127.0.0.1:8765 + Vite on 1420).
   Ollama must be running: `OLLAMA_HOST=127.0.0.1:11434 ~/.local/opt/ollama/bin/ollama serve`.
4. Before committing: `python3 scripts/validate-docs.py && python3 scripts/validate-implementation.py`,
   backend ruff + pytest, `npx turbo run lint typecheck test build`.
5. Commit and push to `origin main` at each milestone. No AI co-author trailers.
6. Never mark a task `TESTED` without a CI run reference, or `VERIFIED` without gate sign-off.
