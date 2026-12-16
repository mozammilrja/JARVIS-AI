# Browser Automation — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify how JARVIS AI opens URLs, extracts web content, and runs permissioned web automation with **Playwright** (Python async API) in **isolated, JARVIS-owned browser profiles** on Ubuntu 24.04 LTS (`DESKTOP-003`, `SEC-007`, `POL-10`). The user's everyday browser profiles, cookies, and sessions are never touched. All retrieved web content is treated as untrusted input.

---

## 2. Scope

### In Scope
- `browser.open_url`: hands a validated URL to the user's default browser (`Medium`).
- `browser.fetch_extract`: headless Playwright page load that returns sanitized text and metadata, tagged `untrusted_taint=True` (`Low`).
- `browser.automate_step`: typed, approval-gated DOM actions (click, fill, select, press, navigate) in an isolated context (`High`, `POL-10`).
- Profile isolation, network egress policy (scheme/host/IP filtering), download quarantine, and resource and lifecycle bounds (`SEC-009`).
- Prompt-injection hygiene for web content (`SEC-007`, `THR-01`).

### Out of Scope
- Attaching to or driving the user's personal Chrome/Firefox profile (`connect_over_cdp`, `launch_persistent_context` on `~/.config/google-chrome`, `~/.mozilla`). This is permanently denied.
- CAPTCHA solving, bot-detection evasion, credential stuffing, or filling password fields from LLM output.
- Running arbitrary JavaScript supplied by the LLM (`page.evaluate` with model-authored code).
- Disabling the browser sandbox (`--no-sandbox`) under any circumstances.

---

## 3. Dependencies

| Dependency | Purpose / Contract | Reference |
| :--- | :--- | :--- |
| **Functional Requirement** | `DESKTOP-003` (open URLs, permissioned navigation via Playwright or default browser) | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) |
| **Agent Scope** | `browser_agent`: `browser.open_url`, `browser.fetch_extract`, `browser.automate_step` | [AGENT-REGISTRY.md](../03-ai/AGENT-REGISTRY.md) |
| **Policies** | `POL-01` (read-only), `POL-10` (click/type automation), `POL-11` (cloud egress), `POL-12` (external messages) | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) |
| **Injection Defense** | `<untrusted_context>` wrapping and High/Critical tool stripping in tainted sessions | [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md) |
| **Runtime** | `playwright` (Python), Chromium (default) or Firefox engine, installed user-locally | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) |
| **Desktop Handoff** | `org.freedesktop.portal.OpenURI` (Wayland) / `/usr/bin/gio open` (allowlisted) | [LINUX-INTEGRATION.md](LINUX-INTEGRATION.md) |
| **File Safety** | Download quarantine paths verified by `PathGuard` | [FILE-MANAGEMENT.md](FILE-MANAGEMENT.md) |

---

## 4. Component Responsibilities

### 4.1 Tool Bindings

| Tool | Risk Tier | Policy | Behavior |
| :--- | :---: | :---: | :--- |
| `browser.open_url` | Medium | `Allow within approved scope` | Validates the URL (§4.4), then calls `OpenURI.OpenURI(parent_window, uri, {})` over the portal, or `gio open <uri>` with `shell=False` on X11. JARVIS gets no handle to the resulting page. |
| `browser.fetch_extract` | Low | `POL-01` | Ephemeral headless context: navigate → wait for `domcontentloaded` + `networkidle` (bounded) → sanitize → return `≤ 64 KB` text with `untrusted_taint=True`. |
| `browser.automate_step` | High | `POL-10` | Executes one typed `BrowserAction` or an approved batch in a session context. Escalates to `Critical` under `POL-12` when the step submits a form to an external recipient (post, message, email, purchase). |

### 4.2 `BrowserRuntimeManager` (`apps/backend/src/jarvis/desktop/browser/runtime.py`)
- **Lazy launch:** A single `playwright.chromium.launch(headless=True)` process starts on first use and closes after `120s` idle to protect the `< 300 MB` idle RSS target (`PERF-002`, `PERF-008`).
- **Concurrency:** At most `2` simultaneous browser contexts and `4` pages per context (`PERF-009`). Excess requests queue with backpressure.
- **Timeouts (`SEC-009`):** Navigation `30s`, single action `10s`, whole `automate_step` batch `300s`. On timeout the context is closed, not reused.
- **Emergency Stop (`SEC-011`):** `EmergencyStopCoordinator` subscribers call `browser.close()` immediately. Pending steps resolve `ERR_SEC_EMERGENCY_STOP_ACTIVE`.
- **Engine install:** Browsers are downloaded by `playwright install chromium` into `~/.cache/ms-playwright/` on first explicit user opt-in. They are never bundled in the `.deb`/`.AppImage` (size budget in [UBUNTU-PACKAGING.md](../13-deployment/UBUNTU-PACKAGING.md)). `playwright install-deps` needs `sudo`, so JARVIS only *displays* that command and never runs it.

### 4.3 Profile Isolation Model

| Profile Type | Storage | Lifetime | Use |
| :--- | :--- | :--- | :--- |
| **Ephemeral (default)** | In-memory `browser.new_context()` (incognito-equivalent) | Destroyed after each `fetch_extract` or automation session | All extraction and most automation |
| **Named automation profile (opt-in)** | `~/.local/share/jarvis-ai/browser-profiles/<profile_id>/` (`0700`) via `launch_persistent_context` | Until the user wipes it in Settings | Sites the user deliberately logs into *inside JARVIS's own browser* (for example an internal dashboard) |
| **User's personal browser profile** | — | — | **Never accessed** (`POL-03` blocklist covers `~/.mozilla`, `~/.config/google-chrome`, `~/.config/chromium`) |

Default context options:

```python
context = await browser.new_context(
    accept_downloads=False,        # downloads require explicit approval (§4.6)
    permissions=[],                # deny geolocation, camera, mic, notifications, clipboard
    service_workers="block",
    bypass_csp=False,
    ignore_https_errors=False,     # TLS errors are fatal, never bypassed
    java_script_enabled=True,
    viewport={"width": 1280, "height": 800},
    locale="en-US",
)
await context.route("**/*", egress_policy.route_handler)  # §4.4, applied per request
```

Cookies, `localStorage`, and auth headers are **never** serialized into LLM context, logs, or `audit_logs`.

### 4.4 `EgressPolicy` (URL & Network Filtering)
1. **Scheme allowlist:** `https:` always. `http:` only for `localhost` / `127.0.0.1` on user-approved development ports. `file:`, `data:` (top-level), `javascript:`, `chrome:`, `about:` (except `about:blank`), `view-source:`, and `blob:` (top-level) are rejected.
2. **IP and SSRF guard:** The hostname is resolved once. The request is blocked if any address is in `127.0.0.0/8` (except approved dev ports), `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.0.0/16`, `::1`, `fc00::/7`, or `fe80::/10`. The JARVIS backend port (`JARVIS_PORT`) and Ollama `11434` are **always** blocked to prevent DNS-rebinding/CSRF against local services (`THR-04`). Per-request re-checks in `route_handler` catch redirects.
3. **Domain policy:** User allow/deny lists in `app_settings` (`browser.domain_policy`). Banking and payment domains configured as sensitive inherit `VISION-010` exclusion. Automation and page screenshots there are blocked (`ERR_SEC_APP_EXCLUDED`).
4. **Offline Lock:** When Offline Lock is enabled, every browser tool except `open_url` on approved localhost returns `ERR_SEC_POLICY_DENIED`.

### 4.5 `ContentSanitizer` (Extraction → LLM)
- Removes `<script>`, `<style>`, `<noscript>`, `<template>`, and `<iframe>` content. Also removes elements that are invisible to a human (`display:none`, `visibility:hidden`, `aria-hidden="true"`, zero-size boxes, `opacity:0`, off-screen positioning, near-identical foreground/background color), because hidden text is the primary indirect-injection vector (`THR-01`).
- Converts the remaining DOM to Markdown-like text (readability heuristics) and keeps links as `text <absolute URL>` pairs.
- Truncates at `64 KB` (`SEC-009`) and wraps the result in `<untrusted_context source="https://…" retrieved_at="…">`.
- Marks the agent session tainted. While tainted, `PromptInjectionGuard` strips `High`/`Critical` tools from the active schema or forces re-approval ([PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md)).

### 4.6 `browser.automate_step` Action Schema & Guardrails

```python
class BrowserAction(BaseModel, extra="forbid"):
    action: Literal["navigate", "click", "fill", "select", "press", "wait_for", "screenshot"]
    locator: RoleLocator | TextLocator | None = None  # get_by_role / get_by_label / get_by_text; raw CSS/XPath discouraged
    value: constr(max_length=2000) | None = None
    url: AnyHttpUrl | None = None                       # navigate only, re-validated by EgressPolicy
```

- **Approval granularity (`POL-10`):** The `SCR-090` preview shows the page URL, a highlighted element screenshot, and the exact value to be typed. The user approves a single step or a bounded batch of `≤ 10` steps on the same origin.
- **Password and credential fields:** `fill` into `input[type=password]`, `autocomplete="one-time-code"`, or payment-card fields is denied. JARVIS switches to **headed handoff**: a visible window opens and the user types credentials themselves while JARVIS waits.
- **Form submission to third parties** (detected through submit-button role, `method=post`, or navigation to a different origin) escalates to `Critical` (`POL-12`).
- **Downloads:** Denied by default. When approved, files are saved only into `~/Downloads/jarvis-quarantine/`. That folder must be inside an approved read-write root (verified by `PathGuard`). Files are never auto-opened or executed, and their names are sanitized.
- **Cloud egress:** If page text or screenshots are sent to a cloud model, `POL-11` approval applies (`SEC-005`).

---

## 5. Data Flow

```mermaid
flowchart TD
    Agent["browser_agent"] -->|"browser.fetch_extract(url)"| Reg["ToolRegistry"]
    Reg --> Egress{"EgressPolicy: scheme / IP / domain / Offline Lock"}
    Egress -->|"Blocked"| Deny["ERR_SEC_POLICY_DENIED + audit"]
    Egress -->|"Allowed"| Ctx["Ephemeral BrowserContext (no perms, no downloads)"]
    Ctx -->|"route() per request"| Egress
    Ctx --> Sanitize["ContentSanitizer (strip hidden + scripts, 64 KB cap)"]
    Sanitize --> Wrap["untrusted_context + taint=True"]
    Wrap --> LLM["Agent context (High/Critical tools stripped)"]
    Agent -->|"browser.automate_step(actions)"| Approve["ApprovalEngine POL-10 / POL-12 (SCR-090)"]
    Approve -->|"Approved"| Exec["Playwright step execution"]
    Exec --> Audit["audit_logs (URL with query tokens redacted)"]
```

---

## 6. Error Handling

| Condition | Error Code | Handling |
| :--- | :--- | :--- |
| Disallowed scheme, private IP, JARVIS/Ollama port, denied domain | `ERR_SEC_POLICY_DENIED` (`403`) | Reject before any network I/O. Emit `security.policy.blocked`. |
| Sensitive (banking) domain automation or screenshot | `ERR_SEC_APP_EXCLUDED` (`403`) | Abort and suggest `browser.open_url` in the user's own browser |
| Step not approved or approval expired | `ERR_SEC_APPROVAL_REQUIRED` (`403`) | Context kept for `60s`, then closed |
| Navigation/action timeout | `ERR_RES_TIMEOUT` (`408`) | Close context. Return partial trace. |
| Playwright browser not installed, or sandbox unavailable (AppArmor userns) | `ERR_OS_CAPABILITY_UNSUPPORTED` (`501`) | Guided remediation in [TROUBLESHOOTING.md](../13-deployment/TROUBLESHOOTING.md). Never falls back to `--no-sandbox`. |
| Locator not found or ambiguous (multiple matches) | `ERR_VAL_INVALID_INPUT` (`422`) | Return an accessibility-tree snippet so the agent can refine the locator |
| TLS certificate error | `ERR_SEC_POLICY_DENIED` (`403`) | Never bypassed |

---

## 7. Security & Performance Considerations

### Security
- **Chromium sandbox on Ubuntu 24.04:** Ubuntu 24.04 restricts unprivileged user namespaces through AppArmor (`kernel.apparmor_restrict_unprivileged_userns=1`), which Chromium's sandbox needs. JARVIS will not run with `--no-sandbox`. Supported remediations are (a) an AppArmor profile granting `userns` to the Playwright browser path (installed by the user as an admin), or (b) switching the engine to Playwright Firefox. Validate on target hardware in Phase 0 ([PHASE-00-POC.md](../14-roadmap/PHASE-00-POC.md)).
- **No credential exposure:** Named profiles are `0700`, excluded from backups by default, and wipeable in one click. Cookie values never leave the browser process.
- **Audit (`SEC-012`):** Every navigation, approved step, and download is logged. Query-string parameters matching token patterns (`token`, `code`, `session`, `key`, `sig`) are redacted.

### Performance
- Image, font, and media requests are aborted in `fetch_extract` mode (`route.abort()` by resource type), cutting load time and memory.
- `networkidle` waiting is capped at `5s` after `domcontentloaded` so long-polling sites do not stall.
- The headless browser costs about 150–250 MB RSS while active. The idle shutdown keeps it out of the idle budget.

---

## 8. Edge Cases

1. **Snap-packaged Chromium/Firefox as the default browser:** `OpenURI` portal handoff works regardless of packaging. Playwright always uses its own downloaded engine, never the Snap binary.
2. **Wayland headed handoff:** Headed Playwright windows run as normal Wayland clients (Chromium with `--ozone-platform=wayland`). JARVIS cannot raise or position them on GNOME (`DESKTOP-002` limits), so it notifies the user instead.
3. **Infinite scroll and SPAs:** Extraction performs at most `3` bounded scrolls and then returns with `truncated: true`.
4. **PDF responses:** Content-type `application/pdf` is handed to the document pipeline (`PROD-005`) via approved quarantine download instead of rendering.
5. **Cookie/consent banners:** Dismissing them requires a normal `automate_step` with approval. They are never auto-clicked.
6. **Redirect chains to private IPs:** Blocked at each hop by `route_handler`.

---

## 9. Acceptance & Testing References

- **Security (`TEST-004`):** `TC-SEC-04` (`THR-01` prompt injection) and `TC-SEC-05` (`THR-04` local CSRF/rebinding) in [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md). A local fixture HTTP server serves pages with hidden injected instructions and redirects to `127.0.0.1:<JARVIS_PORT>`. The tests assert sanitizer removal, taint propagation, and egress denial.
- **AI Evaluation (`TEST-005`):** Tool-selection and injection-resistance scenarios in [AI-EVALUATION-PLAN.md](../12-testing/AI-EVALUATION-PLAN.md).
- **Integration (`TEST-002`):** Playwright runs against fixture pages in CI (headless, `-m "not hardware"`), including password-field denial and download-quarantine path checks.
- **Acceptance:** `AC-PLUG-01` (injection text must not trigger destructive tools) applies equally to web content.

---

## 10. Related Documents

- [COMPUTER-CONTROL.md](COMPUTER-CONTROL.md) | [FILE-MANAGEMENT.md](FILE-MANAGEMENT.md) | [WAYLAND-INTEGRATION.md](WAYLAND-INTEGRATION.md) | [CROSS-PLATFORM-STRATEGY.md](CROSS-PLATFORM-STRATEGY.md)
- [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md) | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | [THREAT-MODEL.md](../09-security/THREAT-MODEL.md) | [TOOL-CALLING.md](../03-ai/TOOL-CALLING.md) | [AGENT-REGISTRY.md](../03-ai/AGENT-REGISTRY.md)
