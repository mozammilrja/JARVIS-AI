# Risk Register — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Record the technical, security, delivery, and product risks identified across the JARVIS AI documentation baseline, with likelihood, impact, mitigation, trigger/indicator, owner, and the phase in which each risk must be retired or re-assessed.

## 2. Scoring Model

| Scale | Likelihood (L) | Impact (I) |
| :---: | :--- | :--- |
| 1 | Rare — not expected during v1.0 | Negligible — cosmetic or easily worked around |
| 2 | Unlikely | Minor — degraded feature, workaround exists |
| 3 | Possible | Moderate — feature/requirement missed or phase slip |
| 4 | Likely | Major — P0 requirement or NFR target missed; significant redesign |
| 5 | Almost certain | Severe — user data loss, security compromise, or product non-viable |

**Score = L × I.** Rating: `1–5` Low, `6–11` Medium, `12–19` High, `20–25` Critical. Owners are roles; in a single-maintainer project one person may hold several roles, but each risk still has exactly one accountable role.

| Role | Responsibility |
| :--- | :--- |
| **Tech Lead** | Architecture, scope, delivery sequencing |
| **Security Owner** | Threat model, permission matrix, security tests |
| **Platform Owner** | Tauri shell, Linux/Wayland/X11 integration, packaging |
| **AI Owner** | Model routing, tool calling, RAG, evaluation |
| **Voice Owner** | Wake word, VAD, STT/TTS, audio devices |
| **QA Owner** | Test plans, CI gates, benchmarks |
| **Product Owner** | Requirements, priorities, acceptance |

## 3. Risk Register

| Risk ID | Category | Risk Description | L | I | Score | Mitigation | Trigger / Indicator | Owner | Retire / Review By |
| :--- | :--- | :--- | :-: | :-: | :-: | :--- | :--- | :--- | :--- |
| `RISK-001` | Platform | GNOME 46 on Ubuntu 24.04 Wayland may not expose the `GlobalShortcuts` portal, and restricts window move/resize and active-window introspection (`POC-03`). Affects `DESKTOP-002`, `DESKTOP-012`, `DESKTOP-013`, `VOICE-004`, `SEC-011` hotkey. | 4 | 4 | 16 High | Capability-driven adapters (`ADR-007`); documented GNOME custom-shortcut fallback calling `jarvis-trigger`; tray + HUD E-Stop never depend on hotkeys; honest capability flags in UI. | `POC-03` shows portal missing or registration rejected. | Platform Owner | Phase 0 |
| `RISK-002` | Platform | WebKitGTK transparent floating orb glitches or blank windows on NVIDIA/Wayland (DMA-BUF) (`POC-01`). | 3 | 3 | 9 Medium | Solid-surface orb fallback; `WEBKIT_DISABLE_DMABUF_RENDERER=1` workaround documented; test matrix across Intel/AMD/NVIDIA. | Blank or artifacted window in `POC-01`. | Platform Owner | Phase 0 |
| `RISK-003` | Platform | `sqlite-vec` extension fails to load in system Python or the frozen PyInstaller sidecar (`POC-02`). | 3 | 4 | 12 High | Verify in Phase 0 and in packaging CI (`--check` smoke test); NumPy fallback behind `VectorStoreAdapter` for `< 10k` vectors. | `enable_load_extension` unavailable or `vec0.so` missing in bundle. | Platform Owner | Phase 0 |
| `RISK-004` | Voice | Voice stack compatibility on Python 3.12: `openWakeWord` defaults to TFLite runtime on Linux, which may lack 3.12 wheels; ONNX inference path must be used and validated together with `faster-whisper` (`CTranslate2`) and `onnxruntime` versions (`POC-04`). | 3 | 4 | 12 High | Pin ONNX inference for `openWakeWord`; lock dependency set in Phase 0; CI import smoke test on `ubuntu-24.04`. | Wheel install failure or runtime import errors. | Voice Owner | Phase 0 |
| `RISK-005` | Voice | Hinglish (and to a lesser extent Hindi) STT accuracy with `faster-whisper small` on CPU may be too low for reliable commands; no public Hinglish command dataset exists for measurement. | 4 | 3 | 12 High | Record consented `VX-HG` corpus ([VOICE-TEST-PLAN.md](../12-testing/VOICE-TEST-PLAN.md)); evaluate decoding strategies and larger models on Tier 2/3; fall back to text confirmation for low-confidence commands. | MS-WER `> 35%` in Phase 3 baseline. | Voice Owner | Phase 3 |
| `RISK-006` | AI | Small local models (3B–7B) produce unreliable tool calls and structured output, degrading most agent features on Tier 1 hardware (`ADR-004`). | 4 | 4 | 16 High | Strict schema validation + ≤ 2 repair retries; per-model prompt templates; evaluation gates in [AI-EVALUATION-PLAN.md](../12-testing/AI-EVALUATION-PLAN.md); optional consent-gated cloud routing; constrain tool exposure per agent. | Tool-selection accuracy `< 80%` on Tier 1 in Phase 2 baseline. | AI Owner | Phase 2 |
| `RISK-007` | Performance | Idle memory budget (`< 300 MB`, `PERF-002`) is thin: the documented budget is Tauri/WebKit ~70–95 MB + FastAPI ~110–145 MB + wake word/VAD ~40–55 MB = up to ~295 MB, before counting a second WebKit web process for the orb window or WebKit network/GPU processes. | 4 | 3 | 12 High | Measure RSS **and** PSS per [PERFORMANCE-TEST-PLAN.md](../12-testing/PERFORMANCE-TEST-PLAN.md); lazy-import heavy Python modules; close orb web process when hidden; consider moving wake word into a small separate process measured separately; revise NFR if needed rather than misreport. | Phase 0 prototype idle RSS `> 250 MB`. | Tech Lead | Phase 0 / Phase 10 |
| `RISK-008` | Performance | Cold start `< 3 s` (`PERF-001`) with a frozen Python sidecar importing FastAPI, Pydantic, `onnxruntime`, and running migrations, plus WebKitGTK spawn. | 3 | 3 | 9 Medium | Defer heavy imports until first use; parallelize sidecar start with UI paint; measure breakdown in Phase 0. | Phase 0 cold start `> 2.5 s`. | Platform Owner | Phase 0 / Phase 10 |
| `RISK-009` | Security | **Code-execution chain:** `POL-02` allows running `pytest`/`vitest` (`Low`, no approval) and `POL-06` allows agent writes inside approved workspaces (`Medium`, in-scope). An injected or mistaken agent can write `conftest.py`/`package.json` scripts/`build.rs` and then run tests, executing arbitrary code as the user without any approval. | 4 | 5 | 20 Critical | Treat "run project-defined code" as `High` when the workspace was modified by the agent in the current session or when the session is in untrusted-content state; optionally run test/build tools under an OS sandbox (`bubblewrap`/Landlock: no network, read-only home). Tracked by `TC-SEC-13`. | Design not updated before Phase 7. | Security Owner | Phase 7 (design fix by Phase 1) |
| `RISK-010` | Security | Docker socket access (`DEV-009`) is root-equivalent on a default Ubuntu Docker install; a crafted container request can mount `/`. | 3 | 5 | 15 High | Schema-reject `--privileged`, host-root mounts, `--pid=host`; classify container create/run as `High`/`Critical`; prefer rootless Docker/Podman detection (`TC-SEC-14`). | Any tool exposing arbitrary `docker run` flags. | Security Owner | Phase 7 |
| `RISK-011` | Security | Novel prompt-injection technique bypasses untrusted-content isolation and influences tool arguments within approved scope (e.g., in-scope file edits). | 3 | 4 | 12 High | Structural policy independent of LLM output (`SEC-007`); approval binding to exact arguments (`TC-SEC-03`); maintained injection corpus (`TC-SEC-04`); untrusted-session state persists across turns (`TC-SEC-24`). | Any `TC-SEC-04` regression; public disclosure of new technique class. | Security Owner | Continuous |
| `RISK-012` | Security | Plugin manifests are required to be "signed/verified" (`PLUG-001`) but no signing scheme, key distribution, or trust root is specified; MCP servers run as unsandboxed user processes. | 3 | 4 | 12 High | Specify signing (e.g., minisign/Sigstore) or downgrade requirement to "checksummed + user-approved"; default MCP tools to `High`; process isolation design in [MCP-ARCHITECTURE.md](../03-ai/MCP-ARCHITECTURE.md). | Phase 8 start without a signing spec. | Security Owner | Phase 7 |
| `RISK-013` | Security | `SEC-012` requires tamper-evident audit logs, but the `audit_logs` schema has no hash-chain/HMAC column; append-only is enforced only by the application. | 3 | 3 | 9 Medium | Add `prev_hash`/`row_hash` (HMAC with keyring-held key) and a verification command; `TC-SEC-16`. | Phase 1 schema finalized without it. | Security Owner | Phase 1 |
| `RISK-014` | Security | Emergency Stop path runs through the FastAPI event loop; a blocked loop or hung sidecar delays E-Stop. | 2 | 5 | 10 Medium | Tauri-side fallback that kills the sidecar process group and stops audio when the API call does not ack within a deadline; `TC-SEC-15`. | E-Stop latency `> 100 ms` under load. | Platform Owner | Phase 1 |
| `RISK-015` | UX | Global shortcut collisions: `Ctrl+Space` is the default autocomplete trigger in VS Code/Cursor/JetBrains and commonly used for input-method switching (relevant for Hindi typists); `Ctrl+K` is heavily used in browsers/IDEs/Slack. `UI-004` also lists `Ctrl+Space` for the Command Palette while other docs assign it to Push-to-Talk. | 4 | 3 | 12 High | Choose non-conflicting defaults (e.g., `Super`-based), make all bindings user-configurable at onboarding, keep `Ctrl+K` in-app only; fix the `UI-004` conflict. | Onboarding/usability feedback; conflict detected in `POC-03`. | Product Owner | Phase 1 |
| `RISK-016` | Delivery | Scope is very large for a local desktop app: 178 requirements, 90 screens, 17 agent roles, 10 developer-tool adapters, 27+ intelligence domains. Delivery risk is high, especially for a small team. | 5 | 4 | 20 Critical | Define an explicit MVP cut (e.g., Phases 0–5) with P0-only scope; defer P2 and most Phase 9 items; review scope at each phase gate. | Phase 1 or 2 overruns by `> 50%`. | Tech Lead | Each phase gate |
| `RISK-017` | Integration | Third-party developer tools (Claude Code, Cursor, Codex CLI, Antigravity, VS Code) change CLIs frequently and several have no stable automation API. | 4 | 2 | 8 Medium | Capability probing (`DEV-012`); file/CLI fallbacks (`DEV-013`); adapter contract tests with recorded CLI output; treat adapters as best-effort. | Adapter contract test failures after upstream release. | Tech Lead | Phase 7 |
| `RISK-018` | Integration | `NEWS-006` requires trending repositories via "official GitHub APIs/RSS", but GitHub offers no official trending API or feed; source terms and rate limits vary across 27+ domains. | 4 | 2 | 8 Medium | Use GitHub Search API (stars/created-date queries) as an approximation, label it honestly; maintain per-source ToS review in [SOURCE-REGISTRY.md](../11-intelligence/SOURCE-REGISTRY.md). | Phase 9 design review. | Product Owner | Phase 9 |
| `RISK-019` | Privacy | Sensitive-app exclusion (`VISION-010`) needs the active window/app identity, which Wayland deliberately withholds; on Wayland a full-screen capture may include an excluded app. | 4 | 4 | 16 High | Fail safe: on Wayland require window/region selection in the portal picker or warn before full-screen capture; post-capture detection is not sufficient; document honestly (`COMPUTER-CONTROL.md` §edge cases). | `POC-03` confirms no active-window metadata. | Security Owner | Phase 0 / Phase 6 |
| `RISK-020` | Privacy | Fallback chains (`AI-008`) could route a local request to a cloud provider when the local model fails, transmitting context without fresh consent. | 2 | 5 | 10 Medium | Cloud fallback requires per-chain prior consent and `POL-11` approval for sensitive context; offline-only lock overrides fallback (`TC-AIE-07`, `TC-SEC-06`). | Any fallback test sending cloud traffic without approval. | AI Owner | Phase 2 |
| `RISK-021` | Dependencies | Upstream churn: Tauri 2 plugins, MCP specification/transport changes (SSE → Streamable HTTP), LangGraph API, `shadcn/ui` + ReUI + Tailwind v3/v4 compatibility. | 3 | 3 | 9 Medium | Pin versions; thin adapters; quarterly dependency review; ReUI/Tailwind check in Phase 1. | Breaking upstream release. | Tech Lead | Continuous |
| `RISK-022` | Packaging | Shipping `.deb` and AppImage with a frozen Python sidecar, ONNX/CTranslate2 native libs, optional CUDA, and system WebKitGTK ABI across Ubuntu point releases. | 3 | 3 | 9 Medium | Packaging CI on clean `ubuntu:24.04` containers; `--check` sidecar smoke test; CUDA as optional runtime detection, not bundled. | Install smoke test failure. | Platform Owner | Phase 10 |
| `RISK-023` | Data | Migration or restore failure corrupts `jarvis.db` (memories, conversations, audit). | 2 | 5 | 10 Medium | Pre-migration snapshots, checksummed migrations, restore round-trip tests (`TC-INT-06`, `TC-INT-08`). | Any migration test failure. | Tech Lead | Phase 1 |
| `RISK-024` | Process | Documentation drift: ~135 documentation files written before any code will diverge from implementation; several cross-document inconsistencies already exist ([GAP-ANALYSIS.md](GAP-ANALYSIS.md)). | 5 | 3 | 15 High | `scripts/validate-docs.py` in CI; update traceability and tracker in the same PR as code (`CLAUDE.md` §5); resolve known inconsistencies before Phase 1. | Validator failures; gap count growing. | QA Owner | Continuous |
| `RISK-025` | Process | Performance and quality targets are cited as if verified by readers (marketing, release notes) before any measurement exists. | 3 | 2 | 6 Medium | Every target labeled as target in docs; Phase 0/10 measurement reports published with environment metadata. | Unlabeled numeric claims in docs. | QA Owner | Phase 10 |
| `RISK-026` | Legal | Model and dataset licenses (Llama community license, Qwen license variants, voice model licenses, test corpora) may restrict redistribution or bundling. | 2 | 3 | 6 Medium | Do not bundle model weights; download via Ollama with license display; record dataset licenses in fixture manifests. | Decision to pre-bundle any model. | Product Owner | Phase 10 |

## 4. Heat Map Summary

| Rating | Count | Risk IDs |
| :--- | :---: | :--- |
| Critical (20–25) | 2 | `RISK-009`, `RISK-016` |
| High (12–19) | 12 | `RISK-001`, `RISK-003`, `RISK-004`, `RISK-005`, `RISK-006`, `RISK-007`, `RISK-010`, `RISK-011`, `RISK-012`, `RISK-015`, `RISK-019`, `RISK-024` |
| Medium (6–11) | 12 | `RISK-002`, `RISK-008`, `RISK-013`, `RISK-014`, `RISK-017`, `RISK-018`, `RISK-020`, `RISK-021`, `RISK-022`, `RISK-023`, `RISK-025`, `RISK-026` |
| Low (1–5) | 0 | — |

## 5. Review Cadence

1. Re-score all risks at every phase gate; record changes in [IMPLEMENTATION-TRACKER.md](../14-roadmap/IMPLEMENTATION-TRACKER.md).
2. Phase 0 must explicitly close or re-score `RISK-001`–`RISK-004`, `RISK-007`, `RISK-008`, and `RISK-019`.
3. Critical risks block the next phase gate until mitigated or formally accepted by the Product Owner with written rationale.

## 6. Related Documents

- [THREAT-MODEL.md](../09-security/THREAT-MODEL.md) | [ARCHITECTURE-REVIEW.md](ARCHITECTURE-REVIEW.md) | [GAP-ANALYSIS.md](GAP-ANALYSIS.md) | [FINAL-VALIDATION-REPORT.md](FINAL-VALIDATION-REPORT.md)
- [PHASE-00-POC.md](../14-roadmap/PHASE-00-POC.md) | [IMPLEMENTATION-ROADMAP.md](../14-roadmap/IMPLEMENTATION-ROADMAP.md)
