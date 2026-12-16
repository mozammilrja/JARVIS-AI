# End-to-End (E2E) Test Plan — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Validate complete user journeys across the React/TypeScript frontend (`SCR-001`–`SCR-090`), Tauri shell interactions, WebSocket real-time state updates, approval overlays, Emergency Stop workflows, and WCAG 2.1 Level AA accessibility compliance using `Playwright` (`TEST-003`, `UI-001`–`UI-012`).

## 2. Scope

- **In Scope:**
  - Multi-screen Playwright user flows running against Vite + FastAPI backend (with deterministic mocked LLM/portal fixtures in CI and optional live Ollama smoke tests).
  - Onboarding Wizard (`SCR-001`–`SCR-006`), Command Center (`SCR-007`), AI Chat (`SCR-011`, `SCR-017`), Voice Studio & Floating Orb (`SCR-019`, `SCR-023`, `SCR-087`), Approvals (`SCR-078`, `SCR-090`), Audit Log (`SCR-079`), Emergency Stop (`SCR-081`), Personal Memory (`SCR-062`, `SCR-064`), System Telemetry (`SCR-053`), Command Palette (`SCR-088`), and Settings (`SCR-082`, `SCR-085`).
  - Automated WCAG 2.1 AA accessibility checks (`@axe-core/playwright`), keyboard-only navigation, focus trapping, and `prefers-reduced-motion` validation.
  - Responsive viewport verification (`1024x700` minimum desktop size up to `2560x1440` / 4K).
- **Out of Scope:**
  - Native Wayland compositor screenshot/hotkey portal dialogs requiring interactive GNOME user clicks (covered via Phase 0/4 manual Wayland verification checklists and mocked Tauri IPC bridges in CI).

## 3. Dependencies

- [TESTING-STRATEGY.md](TESTING-STRATEGY.md) (`TEST-003`)
- [ACCESSIBILITY.md](../08-ui-ux/ACCESSIBILITY.md) (`UI-005`, `UI-009`)
- [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) (`SCR-001`–`SCR-090`)
- [USER-FLOWS.md](../08-ui-ux/USER-FLOWS.md)
- [VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md) (`SCR-087`)
- [APPROVAL-ENGINE.md](../09-security/APPROVAL-ENGINE.md) (`SCR-090`)
- [EMERGENCY-STOP.md](../09-security/EMERGENCY-STOP.md) (`SCR-081`)

## 4. E2E Test Matrix (`TC-E2E-01` – `TC-E2E-14`)

| Test Case ID | User Journey / Screen Scope | Steps & Verification Assertions | Mapped IDs |
| :--- | :--- | :--- | :--- |
| `TC-E2E-01` | Onboarding Wizard (`SCR-001`–`SCR-006`) | Launches first-run wizard, tests workspace root validation (rejects `~/.ssh` and `/`), accepts approved folder, persists defaults, and transitions to Command Center (`SCR-007`). | `TEST-003`, `UI-007`, `SEC-004` |
| `TC-E2E-02` | Streaming AI Chat & Persistence (`SCR-011`, `SCR-017`) | Creates new conversation, submits prompt, observes live token streaming via WS, cancels mid-stream (`POST /cancel`), sends second turn, reloads page, verifies history & usage analytics (`SCR-017`) match. | `TEST-003`, `AI-001`–`AI-004`, `AI-016` |
| `TC-E2E-03` | Offline Fallback Banner & Local Mode (`SCR-011`, `SCR-082`) | Simulates offline provider / enables Offline-Only Privacy Lock (`SCR-082`), verifies cloud provider toggles disable cleanly and local Ollama chat continues without error. | `TEST-003`, `AI-015`, `SEC-014`, `UI-008` |
| `TC-E2E-04` | High/Critical Approval Flow (`SCR-090`, `SCR-078`) | Prompts agent to perform `High`-risk file write/delete -> verifies `SCR-090` modal traps focus, displays diff/redacted args, `Enter` does not blindly approve -> user clicks Approve -> action executes and logs to `SCR-079`. | `TEST-003`, `SEC-005`, `UI-009`, `DEV-002` |
| `TC-E2E-05` | Emergency Stop HUD & Recovery (`SCR-081`, `UI-011`) | Starts active streaming/workflow -> triggers Emergency Stop via HUD button & `Ctrl+Shift+Escape` -> verifies immediate halt, `SCR-081` lockdown banner (`aria-live="assertive"`), blocked mutating action, and explicit Reset. | `TEST-003`, `SEC-011`, `UI-011` |
| `TC-E2E-06` | Global Command Palette (`SCR-088`) | Presses `Ctrl+K`, filters screens/apps/threads, navigates via arrow keys + `Enter` to `SCR-053` and `SCR-064`, presses `Esc` to close; verifies `< 100 ms` filter responsiveness target hook. | `TEST-003`, `UI-004`, `UI-005`, `PERF-004` |
| `TC-E2E-07` | Floating Voice Orb & Opt-In Privacy (`SCR-087`, `SCR-023`) | Opens `orb.html` entrypoint, verifies continuous wake word is **OFF** by default, opts in via `SCR-023`, simulates WS `voice.state=listening`, asserts active red/cyan mic LED (`VOICE-015`) and barge-in button. | `TEST-003`, `UI-002`, `VOICE-003`, `VOICE-015` |
| `TC-E2E-08` | Memory Search, Delete & Backup UI (`SCR-062`, `SCR-064`) | Queries hybrid RAG search, edits/deletes a memory in `SCR-062` and verifies immediate removal from search results, triggers backup export in `SCR-064` and verifies download/manifest feedback. | `TEST-003`, `MEMORY-009`, `MEMORY-011`, `MEMORY-013` |
| `TC-E2E-09` | System Monitoring & Alerting (`SCR-053`) | Streams mocked WS `system.metrics.updated` payloads, verifies CPU/RAM/thermal charts update smoothly without layout thrashing and alerts render clearly. | `TEST-003`, `SYSTEM-001`, `UI-012` |
| `TC-E2E-10` | Workflow DAG Approval Pause & Resume (`SCR-037`–`SCR-043`) | Creates/triggers workflow with `ApprovalStep`, verifies UI displays `paused_approval`, resolves via `SCR-078`, and observes run completion trace. | `TEST-003`, `AUTO-006`, `AUTO-009` |
| `TC-E2E-11` | UI Error, Empty & Permission-Denied States | Injects `403 ERR_OS_PORTAL_DENIED`, `503 ERR_AI_PROVIDER_OFFLINE`, and empty datasets across core routes; verifies explicit Loading, Empty, Error, and Permission-Denied banners (`UI-008`). | `TEST-003`, `UI-008`, `API-004` |
| `TC-E2E-12` | Theme Switching & Responsive Layout (`1024x700` & 4K) | Toggles Dark/Light theme (`SCR-082`) verifying zero flicker & persisted preference across reload; checks `1024x700` and `2560x1440` layouts have zero horizontal overflow or clipped HUD controls. | `TEST-003`, `UI-001`, `UI-006`, `UI-010` |
| `TC-E2E-13` | WCAG 2.1 AA Accessibility & Keyboard Audit | Runs `@axe-core/playwright` across primary routes (Dark & Light themes), verifies `>= 4.5:1` text contrast, ARIA landmarks, `2px` focus-visible rings on `Tab` traversal, and `prefers-reduced-motion: reduce`. | `TEST-003`, `UI-005`, `UI-009` |
| `TC-E2E-14` | Keyring Locked / Secret Masking UI (`SCR-085`) | Simulates locked GNOME Keyring IPC state and saved provider key; verifies `SCR-085` displays clean remediation alert (never plaintext fallback) and masks existing keys (`sk-...4f9a`). | `TEST-003`, `SEC-006` |

## 5. Tooling & Execution Commands

```bash
# Run full Playwright E2E + Axe accessibility suite (headless CI mode)
npx playwright test --config apps/desktop/playwright.config.ts

# Run accessibility-specific E2E checks only
npx playwright test --grep "@a11y"

# Run E2E tests against live local backend + Vite preview server
VITE_API_MODE=live npx playwright test apps/desktop/e2e/smoke.spec.ts

# Open Playwright HTML report on failure
npx playwright show-report
```

## 6. Exit Criteria

1. `TC-E2E-01` through `TC-E2E-14` pass `100%` in Playwright CI runs across Dark and Light themes (`TEST-003`).
2. `@axe-core/playwright` reports `0` critical or serious WCAG 2.1 Level AA violations (`UI-009`).
3. No unhandled console errors, uncaught page exceptions, or layout overflows at `1024x700` minimum desktop viewport (`UI-006`).
4. Floating Orb (`orb.html`), Command Palette (`SCR-088`), Approval Modal (`SCR-090`), and Emergency Stop (`SCR-081`) flows pass keyboard-only traversal without mouse interaction (`UI-005`).

## 7. Related Documents

- [TESTING-STRATEGY.md](TESTING-STRATEGY.md) | [UNIT-TEST-PLAN.md](UNIT-TEST-PLAN.md) | [INTEGRATION-TEST-PLAN.md](INTEGRATION-TEST-PLAN.md)
- [ACCESSIBILITY.md](../08-ui-ux/ACCESSIBILITY.md) | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) | [USER-FLOWS.md](../08-ui-ux/USER-FLOWS.md) | [VOICE-OVERLAY.md](../08-ui-ux/VOICE-OVERLAY.md)
