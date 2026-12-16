# Monorepo Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the Turborepo + npm workspaces repository layout unifying TypeScript/React, Tauri/Rust, Python/FastAPI, shared contracts, and CI/CD caching.

## 2. Directory Layout

```text
jarvis-ai/
├── package.json                  # npm workspaces root + turbo scripts
├── turbo.json                    # Turborepo pipeline (build, lint, typecheck, test)
├── apps/
│   ├── desktop/                  # Tauri 2 + React + Vite + Tailwind + shadcn/ui + ReUI
│   │   ├── package.json
│   │   ├── src/                  # React frontend (features, routes, components, stores)
│   │   └── src-tauri/            # Rust Cargo crate (Tauri shell, tray, shortcuts, keyring)
│   └── backend/                  # Python 3.12+ FastAPI modular monolith
│       ├── pyproject.toml        # Ruff, Pytest, dependencies
│       ├── src/jarvis/           # Core Python packages
│       └── tests/                # Unit, integration, security, eval tests
├── packages/
│   ├── shared-types/             # OpenAPI-generated TS interfaces & WS event schemas
│   ├── ui/                       # Shared shadcn/ui + ReUI design tokens & primitives
│   └── config/                   # Shared ESLint, Prettier, TypeScript strict tsconfig
├── docs/                         # Authoritative PRD, Architecture & Validation specs
└── scripts/                      # validate-docs.py, codegen, dev launchers, benchmarks
```

## 3. Workspace Dependency Graph

```mermaid
flowchart TD
    Desktop["apps/desktop (Tauri + React)"] --> UI["packages/ui"]
    Desktop --> Types["packages/shared-types"]
    Desktop --> Config["packages/config"]
    UI --> Config
    Types --> OpenAPI["docs/07-api/OPENAPI.yaml"]
    Backend["apps/backend (FastAPI)"] --> OpenAPI
```

## 4. Turborepo Task Pipeline (`turbo.json` Design)

- `codegen`: Generates `packages/shared-types` from `docs/07-api/OPENAPI.yaml` + WS schemas.
- `lint`: Runs ESLint (`desktop`, `packages/*`), Ruff (`backend`), and `cargo clippy` (`src-tauri`).
- `typecheck`: Runs `tsc --noEmit` (strict mode) and optional `mypy`/`pyright` on backend.
- `test`: Executes Vitest, Pytest, and `cargo test` in dependency order.
- `build`: Builds frontend Vite bundle and compiles Tauri release binary + Python sidecar bundle.

## 5. Governance & Rules

- No cross-app direct file imports bypassing `packages/*`.
- All TS packages inherit `packages/config/tsconfig.base.json` with `"strict": true`.
- Python dependencies are pinned via `uv.lock` or `poetry.lock`/`requirements.lock` for deterministic local builds.

## 6. Related Documents

- [TECHNOLOGY-STACK.md](TECHNOLOGY-STACK.md) | [LOCAL-DEVELOPMENT.md](../13-deployment/LOCAL-DEVELOPMENT.md) | [CI-CD.md](../13-deployment/CI-CD.md)
