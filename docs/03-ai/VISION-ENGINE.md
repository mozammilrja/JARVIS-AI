# Vision Engine Specification — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the consent-driven, local-first Vision Engine (`apps/backend/src/jarvis/vision/`) that captures the screen only through Wayland XDG Desktop Portals or permitted X11 calls, blocks sensitive applications before any pixels are read, extracts text with local OCR, inspects accessibility trees, analyzes screenshots with local vision LLMs, debugs visual errors, compares UI designs, and executes GUI automation only under dual portal + `ApprovalEngine` consent (`VISION-001`–`VISION-011`, `SEC-013`, `SEC-014`).

## 2. Scope

- **In Scope:** `PortalCapture` / X11 capture routing, `AppExclusionGuard`, `OCRService` (RapidOCR / Tesseract), `UITreeInspector` (AT-SPI2), `VisionAnalyzer` (vision-capable models via `ModelRouter`), `ErrorTraceExtractor`, `DesignComparator`, annotation overlays, `screen_captures` history and retention, GUI automation gate, and the `vision.*` tools.
- **Out of Scope:** Portal protocol and `RestoreToken` mechanics ([WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md)); X11 EWMH details ([X11-INTEGRATION.md](../04-desktop/X11-INTEGRATION.md)); vision UI layouts ([SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md)).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Functional Requirements** | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `VISION-001`–`VISION-011`, `DESKTOP-006` |
| **Desktop Integration** | [COMPUTER-CONTROL.md](../04-desktop/COMPUTER-CONTROL.md), [WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md), [X11-INTEGRATION.md](../04-desktop/X11-INTEGRATION.md), [LINUX-INTEGRATION.md](../04-desktop/LINUX-INTEGRATION.md) | `PlatformDesktopAdapter.capture_screenshot()`, AT-SPI2, capability flags |
| **Model Routing** | [MODEL-ROUTING.md](MODEL-ROUTING.md) | `vision` capability, `supports_vision=1`, OCR fallback for text-only models |
| **Technology Stack** | [TECHNOLOGY-STACK.md](../02-architecture/TECHNOLOGY-STACK.md) | `Qwen2.5-VL` / `LLaVA` via Ollama, `RapidOCR` (ONNX), `Tesseract`, `pyatspi` |
| **Security** | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md), [DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md) | `POL-09`, `POL-10`, `POL-11`; capture retention (default `7 days`) |
| **Database / API** | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md), [REST-API-SPECIFICATION.md](../07-api/REST-API-SPECIFICATION.md) | `screen_captures`, `approved_applications.is_vision_excluded`; `/api/v1/vision/*` |

## 4. Component Responsibilities

### 4.1 Modules

| Component | Responsibility | Requirement |
| :--- | :--- | :--- |
| **`CaptureRouter`** | Selects `WaylandDesktopAdapter` (Portal `Screenshot` / `ScreenCast` with `RestoreToken`) or `X11DesktopAdapter` based on `XDG_SESSION_TYPE`; supports `fullscreen`, `window`, `region`, `upload` modes. | `VISION-001`, `DESKTOP-006` |
| **`AppExclusionGuard`** | Pre-capture check against `approved_applications.is_vision_excluded = 1` and built-in sensitive defaults (KeePassXC, Bitwarden, 1Password, GNOME Keyring prompts, banking domains, private browser windows). Runs **before** any pixels are requested. | `VISION-010` |
| **`OCRService`** | `RapidOCR` (ONNX, default) with line/box output; `Tesseract` (`eng+hin`) as fallback or for Devanagari-heavy content. Preserves line order and indentation for code/terminal text. | `VISION-002` |
| **`UITreeInspector`** | Read-only AT-SPI2 traversal (`pyatspi`, `org.a11y.Bus`) of the focused application: roles, names, states, bounding boxes (depth ≤ 12, ≤ 2,000 nodes). | `VISION-004`, `VISION-005` |
| **`VisionAnalyzer`** | Sends downscaled image + OCR text + UI tree summary to the routed `vision` model (`vision_agent`); returns structured `VisionFinding`s. | `VISION-001`, `VISION-003` |
| **`ErrorTraceExtractor`** | Detects compiler/terminal/dialog errors from OCR lines (regex packs for Python, TS/JS, Rust, Go, GCC, npm, pytest) and hands structured traces to `developer_agent`. | `VISION-006` |
| **`DesignComparator`** | Aligns reference mockup and rendered window (scale/crop), computes SSIM heatmap and element-level diffs using UI tree boxes, then summarizes differences with the vision model. | `VISION-007` |
| **`AnnotationRenderer`** | Produces non-destructive overlays (boxes, callouts) as separate PNG layers shown in `SCR-025`/`SCR-029`; never modifies the user's screen. | `VISION-008` |
| **`CaptureStore`** | Opt-in history in `screen_captures` with thumbnails, `expires_at` auto-purge, and instant wipe. | `VISION-011` |
| **`GuiAutomationGate`** | Wraps `vision.gui_click_type`: requires an active Wayland `RemoteDesktop` portal session (or X11) **and** `POL-10` approval per step or batch. | `VISION-009` |

### 4.2 Capture Pipeline Rules

1. **User-initiated only.** Captures start from an explicit user action (button, hotkey, chat request, or voice command acknowledged on screen). No periodic or background capture exists in v1 (`SEC-013`).
2. **Exclusion before capture.** On X11 the guard checks the active window and, for fullscreen, all visible windows on the workspace (`_NET_CLIENT_LIST`). On GNOME Wayland, where third-party active-window metadata is restricted, the guard uses AT-SPI2 focus where available; otherwise it **requires** `window` or `region` mode through the interactive portal picker instead of fullscreen (`COMPUTER-CONTROL.md` §8, `POC-03`).
3. **Post-capture re-check.** OCR text and window titles extracted after capture are scanned for exclusion signatures (password-manager titles, banking domains); a match discards the image from RAM, sets `was_excluded = 1` metadata, and logs a privacy block event (`AC-VISION-01`).
4. **Ephemeral by default.** Images live in RAM for one-shot analysis; they are written to `~/.local/share/jarvis-ai/captures/` (mode `0700`) only when history is enabled (`VISION-011`).

### 4.3 Analysis Pipeline

| Stage | Detail |
| :--- | :--- |
| **Preprocess** | Downscale to ≤ 1,568 px long edge (aspect preserved) for VLM input; keep full resolution for OCR; strip EXIF. |
| **OCR** | RapidOCR det+rec; lines grouped by y-overlap; monospace regions detected to preserve indentation; confidence < 0.5 lines flagged. |
| **UI tree** | Optional; merged with OCR boxes by IoU ≥ 0.5 to label interactive elements (`VISION-005`). |
| **Route** | `ModelRouter.resolve(capability="vision")` → local `Qwen2.5-VL` / `LLaVA`. If no vision model is available, text-only path uses OCR + UI tree with the `chat` model (`MODEL-ROUTING.md` §8). |
| **Prompt** | OCR text and UI labels injected as `<untrusted_context source="ocr">` (`SEC-007`). |
| **Output** | `VisionFinding {kind: error|element|summary|diff, text, bbox?, confidence, suggested_action?}` validated by Pydantic. |

### 4.4 Cloud Vision (Optional)

Cloud vision is used only if the user enabled a cloud provider, Offline Lock is off, and `POL-11` approval is granted for the specific image. Before upload, `CloudEgressGuard` blurs regions whose OCR text matches secret/PII patterns and shows the redacted preview in `SCR-090` ([LLM-PROVIDER-ARCHITECTURE.md](LLM-PROVIDER-ARCHITECTURE.md) §4.4).

### 4.5 Tool Bindings

| Tool | Tier | Policy | Notes |
| :--- | :-: | :-: | :--- |
| `vision.capture_screen` | Medium | `POL-09` | Portal consent + `AppExclusionGuard` |
| `vision.run_ocr` | Medium | `POL-09` | On a capture or user-uploaded image; output untrusted |
| `vision.inspect_ui_tree` | Medium | `POL-09` | Read-only AT-SPI2; output untrusted |
| `vision.gui_click_type` | High | `POL-10` | Portal `RemoteDesktop` session + `ApprovalEngine` per step/batch |

### 4.6 Capture History & Retention (`VISION-011`)

- `screen_captures` stores `capture_mode`, `app_id`, `window_title`, `image_path`, `ocr_text`, `analysis_summary`, `was_excluded`, `expires_at`.
- Default retention `7 days` ([DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md) §2); hourly purge deletes files and rows together; `DELETE /api/v1/vision/captures/{capture_id}` removes image and metadata immediately.
- Excluded captures persist **metadata only** (`was_excluded = 1`, no image, no OCR text) for audit transparency.
- OCR text from history is not indexed into RAG or memory unless the user explicitly saves it as a note.

## 5. Data Flow

```mermaid
sequenceDiagram
    participant User
    participant VA as vision_agent
    participant Guard as AppExclusionGuard
    participant Cap as CaptureRouter (Portal / X11)
    participant OCR as OCRService
    participant AT as UITreeInspector
    participant MR as ModelRouter (vision)
    participant Dev as developer_agent

    User->>VA: "What's this error on my screen?"
    VA->>Guard: check(active app, mode)
    alt Excluded app
        Guard-->>VA: ERR_SEC_APP_EXCLUDED (audit log)
    else Allowed
        Guard->>Cap: request capture (portal consent)
        Cap-->>VA: image (RAM) or ERR_OS_PORTAL_DENIED
        VA->>OCR: extract lines + boxes
        VA->>AT: optional focused UI tree
        VA->>Guard: post-capture text re-check
        VA->>MR: image + <untrusted_context> OCR/UI
        MR-->>VA: VisionFinding[] (structured)
        opt Error trace detected
            VA->>Dev: ErrorTrace (file, line, message)
        end
    end
```

## 6. Error Handling

| Condition | Code | Behavior |
| :--- | :--- | :--- |
| Portal dialog cancelled | `ERR_OS_PORTAL_DENIED` | Halt immediately; no retry loop; inform user |
| Excluded app detected | `ERR_SEC_APP_EXCLUDED` | Capture blocked or discarded; privacy event in `audit_logs` |
| GUI automation unsupported (no portal session) | `ERR_OS_CAPABILITY_UNSUPPORTED` | Offer step-by-step instructions instead |
| No vision model installed | — | OCR + UI tree text path; suggest model install in `SCR-013` |
| OCR model missing | `ERR_RES_NOT_FOUND` | Tesseract fallback; repair action in `SCR-086` |
| Emergency Stop | `ERR_SEC_EMERGENCY_STOP_ACTIVE` | Closes `RemoteDesktop`/`ScreenCast` sessions (`Close()`), discards in-flight images |

## 7. Security & Performance Considerations

- **Dual consent for GUI input.** OS portal grant alone is insufficient; every click/type also passes `ApprovalEngine` (`POL-10`) and is blocked while `untrusted_taint` is set unless the user re-confirms.
- **Coordinates are verified, not trusted.** Before a click, the target bounding box is re-validated against a fresh UI tree or capture; stale targets abort the step.
- **No secrets to models.** OCR text passes `SecretRedactor` before inclusion in prompts or logs (`SEC-006`).
- **`RestoreToken` in keyring only.** Never stored in SQLite (`WAYLAND-INTEGRATION.md` §5.2).
- **RAM/latency.** OCR (`~120–300 MB`) and vision models load on demand and unload after idle TTL (`PERF-008`); single-frame PipeWire drain avoids continuous encoding (`PERF-003`). Target: OCR of a 1080p screenshot `< 1.5 s` CPU; local VLM analysis `< 8 s` on Recommended tier.

## 8. Edge Cases

- **Multi-monitor with mixed DPI:** captures use logical coordinates from `desktop.get_displays`; boxes are mapped per monitor scale before annotation or clicks.
- **Excluded app on a secondary monitor during fullscreen capture:** X11 path detects via window list and blocks; Wayland path forces window/region selection.
- **Dark-theme terminals / low contrast:** OCR preprocess applies adaptive inversion when mean luminance < 0.3.
- **Hindi UI text:** Tesseract `hin` model used when RapidOCR confidence on Devanagari regions is low.
- **Uploaded image (`capture_mode='upload'`):** exclusion guard is skipped (no live app), but post-capture text re-check still applies.

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-VISION-01` (excluded app blocks capture + logs event), `AC-VISION-02` (OCR terminal error lines → `developer_agent`) in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Testing:** guard and portal-denial cases in [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md) and [INTEGRATION-TEST-PLAN.md](../12-testing/INTEGRATION-TEST-PLAN.md); OCR line accuracy and error-trace extraction suites in [AI-EVALUATION.md](AI-EVALUATION.md) (`TEST-004`, `TEST-005`).

## 10. Related Documents

- [COMPUTER-CONTROL.md](../04-desktop/COMPUTER-CONTROL.md) | [WAYLAND-INTEGRATION.md](../04-desktop/WAYLAND-INTEGRATION.md) | [X11-INTEGRATION.md](../04-desktop/X11-INTEGRATION.md) | [AGENT-REGISTRY.md](AGENT-REGISTRY.md) | [DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md) | [MODEL-ROUTING.md](MODEL-ROUTING.md)

### Local image fallback
Without trustworthy foreground-window metadata all live capture modes are denied before capture.
A user can separately select a PNG or JPEG under 1.4 MB. The authenticated capture endpoint
passes only the digest, model and retention choice to the `vision.run_ocr` tool. Raw bytes
remain request-local. Re-encode the pixels without metadata and run offline Tesseract before
a local vision-capable model. Return `preview` (base64 JPEG), `text`, `errors`, `summary`
and nullable `id`. History returns up to 50 recent items under `captures` with small previews.
No retention by default. Opt-in stores the sanitized image in the private captures directory,
referenced from screen_captures. No cloud transfer, tool calls from image content or background capture.
