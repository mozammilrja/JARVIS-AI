# Technology Stack — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Document and validate every preferred technology in the JARVIS AI stack for Ubuntu 24.04 LTS compatibility, licensing (free/OSS preference), and fallback alternatives if Phase 0 POC uncovers integration friction.

## 2. Validated Stack & Compatibility Matrix

| Layer | Selected Technology | License | Ubuntu 24.04 Status | Validated Alternative / Fallback |
| :--- | :--- | :--- | :--- | :--- |
| **Monorepo** | Turborepo + npm workspaces | MPL-2.0 / MIT | Supported (Node 20 LTS) | Plain npm workspaces if turbo caching unneeded |
| **Desktop Shell** | Tauri 2 + Rust | MIT / Apache-2.0 | Supported (`libwebkit2gtk-4.1-dev`) — **POC-01** for Wayland transparent orb | Frameless solid-bg rounded window if WebKit alpha flickers |
| **Frontend UI** | React + TS (strict) + Vite | MIT | Supported | — |
| **UI Components** | Tailwind CSS + shadcn/ui + ReUI + Lucide + Motion | MIT | Supported | ReUI compatibility with Tailwind version verified in Phase 1 |
| **Frontend State** | Zustand + TanStack Query + React Hook Form + Zod | MIT | Supported | — |
| **Backend Core** | Python 3.12+ + FastAPI + Pydantic v2 + AsyncIO | MIT | Native Ubuntu 24.04 Python 3.12 | — |
| **Scheduling & Metrics** | APScheduler + `psutil` | MIT / BSD-3 | Supported | — |
| **Local AI Runtime** | Ollama (Qwen 2.5, Llama 3.1/3.2, `nomic-embed-text`, Qwen2.5-VL/LLaVA) | MIT | Supported (CPU & NVIDIA/AMD GPU) | `llama.cpp` server via `LLMProviderAdapter` |
| **Cloud AI Adapters** | OpenAI, Anthropic, Gemini official Python SDKs / HTTPX | MIT / Apache-2.0 | Optional (no mandatory cloud) | Direct `httpx` REST adapters to minimize SDK bloat |
| **Orchestration & MCP** | LangGraph (or lightweight state graph) + `mcp` Python SDK | MIT | Supported | Custom 300-line typed AsyncIO StateGraph if LangGraph overhead is high |
| **Voice Wake/VAD** | `openWakeWord` + `Silero VAD` (`onnxruntime`) | Apache-2.0 / MIT | Supported on CPU — **POC-04** | `Picovoice` rejected (proprietary key); ONNX-only pipeline preferred |
| **Voice STT/TTS** | `Faster Whisper` + `Piper` + `Kokoro` + `FFmpeg` + PipeWire | MIT / Apache-2.0 | Supported (`pipewire-pulse` / `sounddevice`) — **POC-04** | Piper primary lightweight TTS; Kokoro optional higher-quality English TTS |
| **Vision / OCR** | Local Vision LLM (Ollama) + `Tesseract` / `RapidOCR` (ONNX) | Apache-2.0 | Supported | RapidOCR (`onnxruntime`) preferred over heavy PyTorch EasyOCR for RAM target |
| **Database & Vector** | SQLite (WAL + FTS5) + `sqlite-vec` | Public Domain / MIT | **POC-02** verifies `sqlite-vec` wheel extension loading | Pure-NumPy cosine adapter behind `VectorStoreAdapter` for `<10k` vectors |
| **Secrets** | OS Keyring (`libsecret` / `SecretStorage` / Rust `keyring`) | MIT / BSD | Supported on GNOME Keyring | — |
| **Desktop Automation** | Tauri commands + `dbus-next` + XDG Desktop Portal + `pyatspi` + Playwright | MIT / LGPL | **POC-03** verifies GNOME 46 Wayland portal capabilities | X11 `python-xlib`/`xdotool` fallback when `XDG_SESSION_TYPE=x11` |
| **Testing & Lint** | Vitest, RTL, Playwright, Pytest, HTTPX, Cargo test, ESLint, Prettier, Ruff | OSS | Supported | GitHub Actions Ubuntu runners |

## 3. Compatibility Notes Requiring Phase 0 Validation

1. **ReUI + Tailwind CSS v4 vs v3:** Verify exact Tailwind version required by current `shadcn/ui` + `ReUI` components during Phase 1 frontend scaffold.
2. **Kokoro TTS Packaging & Hindi/Hinglish Support:** Kokoro excels at natural English; Piper (`hi_IN` + `en_US`) provides multi-language lightweight voices, while Whisper handles EN/HI/Hinglish STT. Validate exact Hindi/Hinglish voice routing in Phase 0/3.
3. **Python `sqlite3.enable_load_extension`:** Default system Python on Ubuntu 24.04 supports `sqlite-vec`; verify in Phase 0 (`PHASE-00-POC.md`).

## 4. Related Documents

- [ADR-001](../15-decisions/ADR-001-LOCAL-FIRST.md)–[ADR-007](../15-decisions/ADR-007-CROSS-PLATFORM.md) | [PHASE-00-POC.md](../14-roadmap/PHASE-00-POC.md) | [HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md)
