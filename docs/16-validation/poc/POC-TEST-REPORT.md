# POC Test Report — Phase 0 / Early Phase 1–2

**Version:** 1.0.0 | **Status:** Measured (local runs) | **Date:** 2026-12-16

---

## 1. Results

Every result was produced by a real run on the reference machine ([HARDWARE-ASSESSMENT](HARDWARE-ASSESSMENT.md)). The CI workflow (`.github/workflows/ci.yml`) runs the same checks on `ubuntu-24.04`.

| Suite | Command | Result |
| :--- | :--- | :--- |
| Docs integrity | `python3 scripts/validate-docs.py` | Pass |
| Backend lint | `ruff check apps/backend && ruff format --check apps/backend` | Pass (47 files) |
| Backend unit/integration | `pytest apps/backend/tests` | **30 passed**, 0 skipped |
| Frontend lint / typecheck | `turbo run lint typecheck` | Pass |
| Frontend unit | `vitest run` | **9 passed** (3 files) |
| Frontend build | `vite build` | Pass; routes code-split |
| Live end-to-end | `.venv/bin/python tests/integration/live_stack.py` | Pass; writes `.jarvis/evidence/live-stack.json` |
| Dev workflow | `scripts/start-dev.sh` → `/ready` → `scripts/stop-dev.sh` | Pass; token files removed on stop |
| Backup / restore | `scripts/backup.sh`, `scripts/restore.sh` against a temporary data directory | Pass; `PRAGMA integrity_check` ok |

## 2. Gaps

- **Rust tests.** `cargo test` and Clippy are not run, because no Tauri crate exists yet.
- **Not built yet.**
  - Coverage gate (`TEST-001`).
  - Playwright end-to-end tests.
  - axe accessibility checks.
  - Deterministic LLM replay fixtures (`P02-T015`).

## 3. Related Documents

- [TESTING-STRATEGY.md](../../12-testing/TESTING-STRATEGY.md) | [POC-SECURITY-REPORT.md](POC-SECURITY-REPORT.md)
