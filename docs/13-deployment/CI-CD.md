# CI/CD Pipeline — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the GitHub Actions continuous integration and release pipelines for the JARVIS AI monorepo. The pipelines enforce the static gates, test suites, and documentation validation required by `TEST-008` on every pull request. They also produce reproducible, signed `.deb` and `.AppImage` release artifacts on clean **Ubuntu 24.04** runners.

---

## 2. Scope

- **In Scope:**
  - PR/push CI covering docs validation (`scripts/validate-docs.py`), ESLint/Prettier/`tsc`, Vitest, Ruff, Pytest, `cargo clippy`/`cargo test`, the OpenAPI contract drift check, Playwright E2E, and the adversarial security suite.
  - Nightly pipelines for full Tauri E2E, AI/voice evaluation in mock mode, and dependency audits.
  - Tag-triggered release builds: Python sidecar freeze, `cargo tauri build --bundles deb,appimage`, lintian, clean-container install smoke test, checksums, signatures, SBOM, and provenance.
  - CI security posture: least-privilege tokens, pinned actions, and protected release environment.
- **Out of Scope:**
  - Hardware-dependent benchmarks (GPU, live PipeWire mic, Wayland portals). These run on the target workstation per [PERFORMANCE-TEST-PLAN.md](../12-testing/PERFORMANCE-TEST-PLAN.md) and Phase 0/10 checklists.
  - Publishing to the Snap Store or Flathub (deferred per [UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md)).

---

## 3. Dependencies

| Dependency | Role | Reference |
| :--- | :--- | :--- |
| **Static gate matrix** | `TC-STRAT-01`–`TC-STRAT-07` | [TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md) |
| **Turborepo pipeline** | `codegen`, `lint`, `typecheck`, `test`, `build` tasks | [MONOREPO-ARCHITECTURE.md](../02-architecture/MONOREPO-ARCHITECTURE.md) |
| **Packaging spec** | `onedir` sidecar, `.deb` layout, AppImage rules, verification checklist | [UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md) |
| **Update signing** | Updater signatures, `latest.json` manifest | [UPDATE-STRATEGY.md](UPDATE-STRATEGY.md) |
| **Docs validator** | Link, requirement-ID, and cross-reference integrity | [`scripts/validate-docs.py`](../../scripts/validate-docs.py) |
| **Requirement** | `TEST-008` (CI enforcement), `TEST-001`–`TEST-004` | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) |

---

## 4. Pipeline Architecture

### 4.1 Workflow Inventory (`.github/workflows/`)

| Workflow | Trigger | Purpose | Merge-Blocking |
| :--- | :--- | :--- | :---: |
| `ci.yml` | `pull_request`, `push` to `main` | Docs + static gates + unit/integration/security + headless E2E | Yes |
| `nightly.yml` | `schedule` (`0 2 * * *` UTC), `workflow_dispatch` | Full Tauri E2E (`tauri-driver` + Xvfb), AI eval (mock replay), voice WAV fixtures, dependency audits | No (opens issue on failure) |
| `release.yml` | `push` tags `v*.*.*` | Build, verify, sign, and draft GitHub Release | N/A (requires `release` environment approval) |
| `codeql.yml` | `pull_request`, weekly | CodeQL for Python, JavaScript/TypeScript | Yes (high/critical alerts) |

### 4.2 CI Job Graph (`ci.yml`)

```mermaid
flowchart LR
    Changes["changes (paths-filter)"] --> Docs["docs: validate-docs.py"]
    Changes --> JS["js: eslint, prettier, tsc, vitest"]
    Changes --> Py["python: ruff check/format, pytest -m 'not hardware'"]
    Changes --> Rust["rust: clippy -D warnings, cargo test"]
    JS --> Contract["contract: codegen drift (TC-STRAT-07)"]
    Py --> Contract
    Py --> Sec["security: TEST-004 adversarial suite + secret scan"]
    JS --> E2E["e2e: Playwright headless (Vite + mocked backend)"]
    Docs & Contract & Sec & E2E & Rust --> Gate["ci-gate (required status check)"]
```

- **Path filtering:** Docs-only changes (`docs/**`, `*.md`) run only `docs`. Code jobs run when their workspace or shared contracts (`docs/07-api/OPENAPI.yaml`, `packages/**`) change. The aggregate `ci-gate` job is the only required status check, so skipped jobs do not block merges.
- **Pre-scaffold behavior:** Until application code exists, code jobs are skipped with `if: hashFiles('apps/backend/pyproject.toml') != ''` (and equivalents for `package.json` and `Cargo.toml`). The `docs` job is active from day one.

### 4.3 Job Specifications

| Job | Runner | Key Steps | Gate IDs |
| :--- | :--- | :--- | :--- |
| `docs` | `ubuntu-24.04` | `python3 scripts/validate-docs.py` (links, requirement IDs, screen IDs, ADR refs), `markdownlint` (advisory) | `TC-STRAT-06` |
| `js` | `ubuntu-24.04` | `npm ci` → `npm run lint` → `npm run format:check` → `npm run typecheck` → `npx vitest run --coverage` (thresholds enforced) | `TC-STRAT-02`–`04` |
| `python` | `ubuntu-24.04` | `uv sync --frozen --extra dev` → `ruff check apps/backend scripts` → `ruff format --check apps/backend scripts` → `pytest apps/backend/tests -m "not hardware and not wayland_portal" --cov=jarvis --cov-fail-under=80` | `TC-STRAT-01` |
| `rust` | `ubuntu-24.04` | apt install `libwebkit2gtk-4.1-dev libgtk-3-dev libayatana-appindicator3-dev librsvg2-dev libsecret-1-dev` → `cargo fmt --check` → `cargo clippy -- -D warnings` → `cargo test` | `TC-STRAT-05` |
| `contract` | `ubuntu-24.04` | `npm run codegen` → `git diff --exit-code packages/shared-types` | `TC-STRAT-07` |
| `security` | `ubuntu-24.04` | `pytest apps/backend/tests/security` (path traversal, symlink escape, injection, approval bypass), `gitleaks detect`, `pip-audit`, `npm audit --audit-level=high`, `cargo audit` | `TEST-004` |
| `e2e` | `ubuntu-24.04` | `npx playwright install --with-deps chromium` → `npx playwright test` against Vite + mocked backend. Traces uploaded on failure. | `TEST-003` |

### 4.4 Reference `ci.yml` Excerpt

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read                     # least privilege by default
concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true
jobs:
  docs:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@<pinned-sha>
      - uses: actions/setup-python@<pinned-sha>
        with: { python-version: "3.12" }
      - run: python3 scripts/validate-docs.py
  python:
    runs-on: ubuntu-24.04
    if: ${{ hashFiles('apps/backend/pyproject.toml') != '' }}
    steps:
      - uses: actions/checkout@<pinned-sha>
      - uses: astral-sh/setup-uv@<pinned-sha>
      - run: uv sync --frozen --extra dev --project apps/backend
      - run: uv run --project apps/backend ruff check apps/backend scripts
      - run: uv run --project apps/backend ruff format --check apps/backend scripts
      - run: uv run --project apps/backend pytest apps/backend/tests -m "not hardware" --cov=jarvis --cov-fail-under=80
```

### 4.5 Release Pipeline (`release.yml`)

```mermaid
flowchart TD
    Tag["git tag v1.2.3 (signed tag)"] --> Verify["Verify tag signature + CHANGELOG entry + version sync (package.json / Cargo.toml / pyproject.toml / tauri.conf.json)"]
    Verify --> CI["Re-run full ci.yml gates"]
    CI --> Sidecar["Freeze Python sidecar (PyInstaller onedir) + --check smoke (sqlite-vec vec0.so load)"]
    Sidecar --> Tauri["cargo tauri build --bundles deb,appimage"]
    Tauri --> Lint["lintian + dpkg-deb -I/-c + no SUID/SGID scan"]
    Lint --> Smoke["Clean ubuntu:24.04 container: apt install ./jarvis-ai_*.deb + sidecar --check"]
    Smoke --> Env{"release environment approval (required reviewer)"}
    Env --> Sign["SHA256SUMS + GPG detached .asc + Tauri updater .sig (Ed25519)"]
    Sign --> SBOM["CycloneDX SBOM (syft) + build provenance attestation"]
    SBOM --> Draft["Draft GitHub Release + latest.json (stable/beta channel)"]
```

| Release Step | Detail |
| :--- | :--- |
| **Reproducibility** | `SOURCE_DATE_EPOCH` from the tag commit, `--locked` Cargo, `npm ci`, `uv sync --frozen`, pinned Rust toolchain via `rust-toolchain.toml` |
| **Artifacts** | `jarvis-ai_<ver>_amd64.deb`, `jarvis-ai_<ver>_amd64.AppImage`, `SHA256SUMS`, `SHA256SUMS.asc`, `*.AppImage.sig`, `latest.json`, `sbom.cdx.json` |
| **Size gate** | Fail if `.deb` or `.AppImage` exceeds `350 MB` ([UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md) §4.2) |
| **Publication** | Release stays **draft** until a maintainer publishes it manually. `latest.json` is uploaded only on publish, so clients never see unpublished builds. |

---

## 5. Security & Performance Notes

- **Least-privilege tokens:** The workflow default is `permissions: contents: read`. Only `release.yml` publishing jobs get `contents: write`, `id-token: write`, and `attestations: write`.
- **Pinned actions:** All third-party actions are pinned to full commit SHAs and updated through Dependabot PRs.
- **Untrusted PRs:** No `pull_request_target` with checkout of PR code. Fork PRs never receive secrets.
- **Signing keys (`SEC-006` analog):** The GPG release key and Tauri updater private key (`TAURI_SIGNING_PRIVATE_KEY` + password) live **only** in the `release` GitHub environment, which requires reviewer approval and is restricted to `v*` tags. They are never available to `ci.yml`.
- **Log hygiene:** Test fixtures use placeholder keys (`sk-test-invalid-0000`). `gitleaks` blocks committed secrets.
- **Caching:** `actions/setup-node` npm cache, `uv` cache, `Swatinem/rust-cache` for `src-tauri/target`, and Turborepo local cache keyed on lockfiles. The target is a warm PR pipeline in `< 12 min`.
- **No root at runtime:** CI uses `sudo` only for `apt-get install` of build headers. Smoke tests launch the app and sidecar as a non-root user (`useradd -m tester && su tester -c ...`). They also assert that `sudo jarvis-ai` exits with code `1` (`SEC-001`).

---

## 6. Edge Cases

| Edge Case | Impact | Mitigation |
| :--- | :--- | :--- |
| **No display server on runners** | Tauri/WebKitGTK tests cannot open windows | `xvfb-run -a` for nightly `tauri-driver` E2E. Wayland-portal tests are tagged `wayland_portal` and excluded. |
| **No D-Bus session / keyring in CI** | `libsecret` tests fail | `dbus-run-session -- gnome-keyring-daemon --unlock` with a throwaway password, or mock `KeyringPort` |
| **`sqlite-vec` load failure on runner Python** | Vector tests fail spuriously | Use `uv`-managed CPython 3.12 verified with `enable_load_extension(True)` (`POC-02`) |
| **Playwright browser sandbox vs AppArmor userns** | Chromium fails to launch on `ubuntu-24.04` images | Use `npx playwright install --with-deps`. Never pass `--no-sandbox` in app code. See [TROUBLESHOOTING.md](TROUBLESHOOTING.md). |
| **`linuxdeploy` strip failure on `.relr.dyn`** | AppImage build fails | `NO_STRIP=true` as specified in [UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md) |
| **Docs validator script absent early** | `docs` job fails | Validator lives at `scripts/validate-docs.py` and must be committed together with docs changes |

---

## 7. Related Documents

- [LOCAL-DEVELOPMENT.md](LOCAL-DEVELOPMENT.md) | [UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md) | [UPDATE-STRATEGY.md](UPDATE-STRATEGY.md) | [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- [TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md) | [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md) | [E2E-TEST-PLAN.md](../12-testing/E2E-TEST-PLAN.md) | [MONOREPO-ARCHITECTURE.md](../02-architecture/MONOREPO-ARCHITECTURE.md) | [DOCUMENTATION-CHECKLIST.md](../16-validation/DOCUMENTATION-CHECKLIST.md)
