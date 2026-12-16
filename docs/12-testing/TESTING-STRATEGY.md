# Testing Strategy — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Establish the authoritative, multi-layered quality assurance and verification strategy for JARVIS AI across Python (`apps/backend`), TypeScript/React (`apps/desktop/src`, `packages/*`), Rust/Tauri (`apps/desktop/src-tauri`), SQLite persistence, local AI/voice pipelines, security boundaries, and desktop performance (`TEST-001`–`TEST-008`).

## 2. Scope

- **In Scope:**
  - Static analysis, formatting, strict typechecking, and documentation validation (`TEST-008`).
  - Unit, integration, end-to-end (E2E), adversarial security, deterministic AI evaluation, voice pipeline, and performance benchmark suites (`TEST-001`–`TEST-007`).
  - GitHub Actions CI gating across Phases 0–10 on Ubuntu 24.04 LTS runners, plus hardware-dependent local benchmarks for GPU/audio/Wayland validation.
- **Out of Scope:**
  - Third-party upstream model training or vendor cloud SLA guarantees (OpenAI/Anthropic/Gemini availability is mocked in CI and tested opportunistically offline/online via adapter contracts).
  - Unverified runtime performance claims prior to Phase 0 and Phase 10 execution.

> [!IMPORTANT]
> All performance numbers cited across JARVIS AI specifications (`< 3.0s` cold boot, `< 300 MB` idle RSS RAM, `< 2%` idle CPU, `< 100 ms` UI/API latency, `< 500 ms` wake-word trigger) are **engineering design targets requiring hardware-dependent benchmark validation in Phases 0 and 10**—they are **NOT** verified measurements.

## 3. Dependencies

- [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) (`TEST-001`–`TEST-008`, `SEC-001`–`SEC-015`, `PERF-001`–`PERF-010`)
- [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) (`AI-001`–`AI-016`, `VOICE-001`–`VOICE-015`)
- [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md)
- [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md)
- [MONOREPO-ARCHITECTURE.md](../02-architecture/MONOREPO-ARCHITECTURE.md)
- [THREAT-MODEL.md](../09-security/THREAT-MODEL.md)

## 4. Test Pyramid & Strategy Matrix

```mermaid
flowchart TB
    Perf["Performance & Resource Benchmarks\n(PERF-001..010 | TEST-007)"] --> E2E
    Voice["Voice & Audio Fixtures\n(VOICE-001..015 | TEST-006)"] --> E2E
    Eval["Deterministic AI & RAG Eval\n(AI-001..016 | TEST-005)"] --> Int
    Sec["Adversarial Security Suite\n(SEC-001..015 | TEST-004)"] --> Int
    E2E["Desktop & UI E2E (Playwright + A11y)\n(SCR-001..090 | TEST-003)"] --> Int["API, DB, WS & Adapter Integration\n(Pytest + HTTPX + Temp SQLite | TEST-002)"]
    Int --> Unit["Fast Isolated Unit Suites\n(Pytest + Vitest/RTL + Cargo test | TEST-001)"]
    Unit --> Static["Static Gates: Ruff, ESLint, Prettier, tsc --noEmit, Clippy, validate-docs.py\n(TEST-008)"]
```

| Test Layer | Requirement Mapping | Primary Plan Document | Execution Cadence | Target Environment |
| :--- | :--- | :--- | :--- | :--- |
| **Static Quality Gates** | `TEST-008` | [TESTING-STRATEGY.md](TESTING-STRATEGY.md) | Every commit / PR (CI mandatory) | GitHub Actions (`ubuntu-24.04`) & local pre-push |
| **Unit Tests** | `TEST-001`, `AI-009`–`AI-012`, `SEC-002`–`SEC-004` | [UNIT-TEST-PLAN.md](UNIT-TEST-PLAN.md) | Every PR (CI mandatory) | Isolated mocks; no network/GPU/Wayland required |
| **Integration Tests** | `TEST-002`, `API-001`–`API-008`, `AI-001`–`AI-008` | [INTEGRATION-TEST-PLAN.md](INTEGRATION-TEST-PLAN.md) | Every PR (CI mandatory) | Ephemeral SQLite WAL + FastAPI `TestClient`/HTTPX |
| **E2E & Accessibility** | `TEST-003`, `UI-001`–`UI-012`, `SCR-001`–`SCR-090` | [E2E-TEST-PLAN.md](E2E-TEST-PLAN.md) | Every PR (headless Playwright) & nightly Tauri | Chromium/WebKit + Vite + mocked/live backend |
| **Security & Adversarial** | `TEST-004`, `SEC-001`–`SEC-015`, `THR-01`–`THR-09` | [SECURITY-TEST-PLAN.md](SECURITY-TEST-PLAN.md) | Every PR (CI mandatory) | Automated Pytest adversarial fixtures + static checks |
| **AI Evaluation Harness** | `TEST-005`, `AI-001`–`AI-016`, `MEMORY-009` | [AI-EVALUATION-PLAN.md](AI-EVALUATION-PLAN.md) | PR (deterministic mocks) + Phase 2/5/10 Ollama runs | Mocked LLM replay in CI; local Ollama on workstation |
| **Voice Pipeline Suite** | `TEST-006`, `VOICE-001`–`VOICE-015` | [VOICE-TEST-PLAN.md](VOICE-TEST-PLAN.md) | PR (WAV fixtures) + Phase 3/10 PipeWire runs | Recorded EN/HI/Hinglish WAV fixtures + ONNX runtime |
| **Performance Benchmarks** | `TEST-007`, `PERF-001`–`PERF-010` | [PERFORMANCE-TEST-PLAN.md](PERFORMANCE-TEST-PLAN.md) | Phase 0 POC, nightly, & Phase 10 release gate | Baseline 4-core/8-thread Ubuntu 24.04 hardware |

## 5. Static Quality & CI Gate Matrix (`TEST-008`)

| Gate ID | Check | Scope | Tool | Failure Policy | Requirement |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-STRAT-01` | Python lint & formatting check | `apps/backend/src`, `apps/backend/tests`, `scripts/` | `ruff check` & `ruff format --check` | Block PR merge | `TEST-008` |
| `TC-STRAT-02` | Frontend & shared package linting | `apps/desktop/src`, `packages/*` | `eslint` (via `turbo lint`) | Block PR merge | `TEST-008` |
| `TC-STRAT-03` | Repository formatting verification | TS, TSX, JSON, CSS, YAML | `prettier --check` | Block PR merge | `TEST-008` |
| `TC-STRAT-04` | Strict TypeScript typechecking | `apps/desktop`, `packages/shared-types`, `packages/ui` | `tsc --noEmit` (`"strict": true`) | Block PR merge | `TEST-008` |
| `TC-STRAT-05` | Rust Tauri shell lint & compile check | `apps/desktop/src-tauri` | `cargo clippy -- -D warnings` | Block PR merge | `TEST-008` |
| `TC-STRAT-06` | Documentation link & ID consistency check | `docs/` | `python3 scripts/validate-docs.py` | Block PR merge | `TEST-008` |
| `TC-STRAT-07` | OpenAPI-to-TypeScript contract drift check | `docs/07-api/OPENAPI.yaml` <-> `packages/shared-types` | Codegen diff check in CI | Block PR merge | `API-002`, `TEST-008` |

## 6. Test Data, Fixture & Isolation Governance

1. **Zero Network Dependency in Default CI:** Unit, integration, security, and mock-mode AI/Voice tests must succeed offline without calling external LLM APIs or requiring a live PipeWire microphone.
2. **Temporary Persistence Isolation:** Every backend test fixture uses `tmp_path` SQLite WAL databases with `PRAGMA foreign_keys = ON` and isolated XDG runtime/data directories so host `~/.local/share/jarvis-ai` is never mutated.
3. **Secret Hygiene in Fixtures:** Test suites use synthetic invalid placeholder keys (`sk-test-invalid-0000`) and verify `SecretRedactor` scrubs them from logs and test artifacts (`SEC-006`).
4. **Hardware-Dependent Tagging:** Tests requiring physical GPUs, live Ollama weights, GNOME Keyring daemons, or Wayland compositor portals are marked with `@pytest.mark.hardware` or `@pytest.mark.wayland_portal` so CI runs deterministic suites cleanly while Phase 0/10 checklists execute hardware validation.

## 7. Tooling & Execution Commands

```bash
# Monorepo full static & unit/integration pipeline (Turborepo + GitHub Actions parity)
npm run lint
npm run format:check
npm run typecheck
npm run test

# Backend Python quality & test execution (apps/backend)
ruff check apps/backend scripts
ruff format --check apps/backend scripts
pytest apps/backend/tests -m "not hardware" --cov=jarvis --cov-report=term-missing

# Frontend unit & component tests (apps/desktop, packages/ui)
npx vitest run --coverage

# Rust Tauri tests (apps/desktop/src-tauri)
cargo test --manifest-path apps/desktop/src-tauri/Cargo.toml
cargo clippy --manifest-path apps/desktop/src-tauri/Cargo.toml -- -D warnings

# E2E Playwright desktop/UI tests
npx playwright test

# Documentation integrity validation
python3 scripts/validate-docs.py
```

## 8. Exit Criteria

- **Phase 1 Gate:** All static gates (`TC-STRAT-01`–`TC-STRAT-07`) operational in GitHub Actions; `TEST-001`, `TEST-002`, `TEST-004`, and `TEST-008` passing with `>= 80%` core backend/frontend unit coverage.
- **Phase 3 & 5 Gates:** Voice WAV fixture suite (`TEST-006`) and deterministic AI/RAG evaluation harness (`TEST-005`) green with zero regression on safety controls.
- **Phase 10 Release Gate:** All 7 downstream test plans (`UNIT`, `INTEGRATION`, `E2E`, `SECURITY`, `AI-EVALUATION`, `VOICE`, `PERFORMANCE`) report `0` failing P0 test cases, `0` critical/high open security defects, and recorded hardware benchmark reports against `PERF-001`–`PERF-010` targets.

## 9. Related Documents

- [UNIT-TEST-PLAN.md](UNIT-TEST-PLAN.md) | [INTEGRATION-TEST-PLAN.md](INTEGRATION-TEST-PLAN.md) | [E2E-TEST-PLAN.md](E2E-TEST-PLAN.md)
- [SECURITY-TEST-PLAN.md](SECURITY-TEST-PLAN.md) | [AI-EVALUATION-PLAN.md](AI-EVALUATION-PLAN.md) | [VOICE-TEST-PLAN.md](VOICE-TEST-PLAN.md) | [PERFORMANCE-TEST-PLAN.md](PERFORMANCE-TEST-PLAN.md)
- [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) | [MONOREPO-ARCHITECTURE.md](../02-architecture/MONOREPO-ARCHITECTURE.md)
