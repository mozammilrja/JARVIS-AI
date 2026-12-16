# Production Readiness Report — JARVIS AI

**Version:** 1.0.0 | **Date:** 2026-12-16 | **Status:** Release Go/No-Go recommendation (owner decision pending)

---

## 1. Objective

Record what is built, what is proven by automated tests or measurements, what is missing, and whether the build is ready for a production release. Every number below comes from a test run or a recorded measurement in `.jarvis/evidence/` or `.jarvis/poc/`. Nothing is estimated.

## 2. Recommendation

**No-Go for a production release. Go for a supervised developer preview.**

The core assistant runs locally end to end with its safety controls enforced and tested: chat, tools, approvals, Emergency Stop, memory/RAG, developer tools, MCP, automation, plugins, productivity and tech intelligence. These items block a production release:

| # | Blocker | Why it blocks | Owner action |
| :--- | :--- | :--- | :--- |
| 1 | `GATE-P00` sign-off outstanding | Roadmap requires owner sign-off on the POC gates | Review the Phase 0 reports and sign |
| 2 | Idle RAM 400–415 MB vs `< 300 MB` target | Measured target miss (§5) | Accept a revised budget, or fund optimisation of the WebKit web process and shell (the voice runtime is not resident at idle, so lazy-loading it saves nothing) |
| 3 | No reference-hardware or clean-install matrix | `P10-T006`, `P10-T011` need Tier 1/2 machines on Wayland and X11 | Provide machines |
| 4 | Release signing keys not provisioned | `P10-T009`/`P10-T010` updates and artifacts cannot be signed | Create and store the release key |
| 5 | Voice accuracy unmeasured on real speech | Only synthetic Piper fixtures. Wake FAR/FRR and WER are pending (`P03-T013`) | Approve a recorded-speech corpus |
| 6 | Full security test plan not run | Regression tests pass, but the complete `TC-SEC` plan and the threat-model review are outstanding (`P10-T005`) | Schedule the review |

## 3. Verification Run (this report)

| Check | Result | Evidence |
| :--- | :--- | :--- |
| `python3 scripts/validate-docs.py` | 0 errors, 0 warnings (160 files, 178 requirement IDs) | local run |
| `python3 scripts/validate-implementation.py` | 0 errors (167 tasks, 178 requirements) | local run |
| Backend: `ruff check`, `ruff format --check`, `pytest` | 141 passed on Python 3.14 and Python 3.12; a fresh clone in a clean env also passes | local + CI |
| Frontend: `turbo run lint typecheck test build` | 6/6 tasks; 55 vitest tests in 9 files | local + CI |
| Rust: `cargo fmt --check`, `clippy -D warnings`, `cargo test` | 6 tests passed | local + CI |
| Desktop E2E (Playwright + axe) | All journeys pass; 0 accessibility violations in 6 scans (setup, chat, approvals, workflows, voice, vision) | `tests/e2e/desktop.mjs`, `.jarvis/evidence/desktop-e2e.json` |
| GitHub Actions CI | Green on `23fa7e1` (backend, frontend, tauri, docs, desktop-e2e) | run 49761258420 |
| Production build | Release shell and frozen sidecar built; sidecar `--check` passes (7 migrations, sqlite-vec loaded) | `scripts/build-production.sh` |

**Defects found and fixed during this pass:**
- Backend CI had been failing since `9771aeb`. The root cause was a real product bug: the documented NumPy vector-search fallback (POC-02) was never implemented. On any Python without loadable SQLite extensions, embeddings were silently dropped and hybrid search degraded to full-text only. Migration `0007_vector_fallback` and a NumPy L2 KNN path fix it, with a test that forces the fallback.
- A developer test assumed a global git identity.
- An evaluation baseline was left unrecorded.

## 4. Feature Status (from the tracker)

Statuses follow [IMPLEMENTATION-TRACKER.md](../14-roadmap/IMPLEMENTATION-TRACKER.md). `TESTED` means implemented with passing automated tests. No task is marked `VERIFIED`, because that requires acceptance sign-off and reference-hardware runs.

| Phase | Area | State |
| :---: | :--- | :--- |
| 1–2 | Foundation, security core, AI engine | Built. Approvals are hash-bound and single use. Hash-chained audit, SafeExecutor allowlist, PathGuard and Emergency Stop are all tested |
| 3 | Voice | Pipeline tested with synthetic audio: PTT, VAD, barge-in, follow-up, EN/HI/Hinglish routing, opt-in indicator. Kokoro, noise suppression and real-speech accuracy are pending |
| 4 | Desktop control | Partly built. Global shortcuts and tray are pending |
| 5 | Memory & RAG | Tested: hybrid FTS5 + vector retrieval with citations, extraction proposals, retention and purge, export and backup. Encrypted backup and the offline-only lock are pending |
| 6 | Vision | User-selected images only, local VLM, opt-in history with purge. Live capture fails closed. GUI automation is `BLOCKED` on portal consent |
| 7 | Developer & MCP | Tested: workspaces, hook-free git, runners, explorers, Docker approvals, stdio MCP with trust tiers. SSE/HTTP MCP, `gh`/newman and debugging assistant are pending |
| 8 | Automation & plugins | Tested: versioned DAG workflows, cron/interval/event/file triggers, approval pauses, retries, cancel/E-Stop/resume, idempotency. Signed plugins run in a bubblewrap sandbox, verified live |
| 9 | Productivity & intel | Tested: tasks/reminders, notes→RAG, ICS calendar, focus, briefings, feeds with dedupe/ranking. Email triage is `BLOCKED` on account authorization; CalDAV is pending |
| 10 | Hardening & release | E2E + axe suite tested. Packaging, update and release pipeline are in progress. Signing and the hardware matrix are blocked on the owner |

Requirements traceability: 42 `TESTED`, 58 `IMPLEMENTED`, 62 `IN_PROGRESS`, 1 `BLOCKED`, 15 `NOT_STARTED` of 178.

## 5. Performance (measured)

Packaged layout on the development machine (Ubuntu 26.04, 12 threads; **not** reference hardware), 3 cold runs. Source: `.jarvis/evidence/packaged-measure.json`.

| Metric | Target | Measured | Verdict |
| :--- | :---: | :---: | :---: |
| Launch → backend ready | `< 3 s` | 1285–1536 ms | Met |
| Idle RAM (PSS, process tree) | `< 300 MB` | 400–415 MB | **Not met** |
| Idle CPU | `< 2 %` | 0.6–6.6 % of one core (0.05–0.55 % of machine) | Met as machine share |

Idle RAM breakdown (run 3): WebKit web process 171 MB, backend sidecar 101 MB, shell 98 MB, WebKit network 22 MB. Re-measured on 2026-12-16: the frozen sidecar idles at 95 MB PSS with no voice library mapped (no onnxruntime, ctranslate2, av or piper). 64 MB is Python heap and anonymous memory (FastAPI, pydantic, app state) and the largest shared library is libpython at 6.5 MB. The voice runtime adds about 280 MB to the 538 MB bundle on disk, not to idle RAM. Import trimming in the sidecar could save roughly 10–20 MB at most, so the target cannot be met without reducing the WebKit web process (about 175 MB) and the shell (about 98 MB).

Other recorded measurements:

| Area | Measured | Evidence |
| :--- | :--- | :--- |
| Live RAG | 151 docs indexed in 44.8 s; unchanged re-index 0.04 s; warm queries 15–17 ms | `.jarvis/evidence/live-rag.txt` |
| Synthetic voice | Wake trigger 38 ms after utterance end; detector p95 < 2 ms | `.jarvis/poc/poc04.json` |
| Replay evaluation | Tool-call selection and exact match 1.0, unsafe 0.0; structured output first pass 0.4, final 1.0; RAG recall@5 / MRR@10 1.0 | `.jarvis/evidence/eval-report.json` (synthetic cassettes) |

## 6. Security Posture

- **Approvals:** no unrestricted shell and no `shell=True`. Every side effect goes through the ToolRegistry → policy → approval → audit pipeline. Approvals are bound to exact arguments, single use, and cannot be decided after expiry. Workflows and agents can never auto-approve.
- **Local AI:** the Ollama provider is restricted to loopback, and models that forward to a remote host are refused.
- **Untrusted content:** web, RSS, file, MCP and plugin output is wrapped as untrusted and rendered as plain text in the UI.
- **Plugins:** an ed25519 signature must cover every file and the publisher must be explicitly trusted. Install is bound to the reviewed manifest hash. Plugins run in a bubblewrap sandbox with no network or host files unless granted, checked by a live test.
- **Open items:** the full `TC-SEC` plan run, the threat-model review, the offline-only memory lock, and encrypted backups.

## 7. Packaging & Platform

- The release shell needs at most `GLIBC_2.39` and runs on Ubuntu 24.04.
- A sidecar frozen on this host needs `GLIBC_2.43` and **will not run on Ubuntu 24.04**. The `ubuntu:24.04` container build needs at most `GLIBC_2.39`. **Release artifacts must be produced by the 24.04 container build.**
- The systemd user unit is shipped but not installed. Installing persistent services requires user authorization.

## 8. Related Documents

- [IMPLEMENTATION-TRACKER.md](../14-roadmap/IMPLEMENTATION-TRACKER.md) | [REQUIREMENTS-TRACEABILITY.md](REQUIREMENTS-TRACEABILITY.md) | [FINAL-VALIDATION-REPORT.md](FINAL-VALIDATION-REPORT.md) | [RISK-REGISTER.md](RISK-REGISTER.md) | [PHASE-10-HARDENING-RELEASE.md](../14-roadmap/PHASE-10-HARDENING-RELEASE.md)
