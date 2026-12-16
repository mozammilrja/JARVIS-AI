# Product Scope — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Establish exact module boundaries, v1.0 deliverables, platform constraints, and non-goals across all 12 functional domains of JARVIS AI.

## 2. Module Scope Matrix

| # | Module | Core Capabilities (In Scope) | Explicit Exclusions / Boundaries |
| :--- | :--- | :--- | :--- |
| 1 | **AI Conversation Engine** | Multi-turn streaming, search, local (Ollama) + optional cloud (OpenAI/Anthropic/Gemini), fallback, structured JSON, tool calling, EN/HI/Hinglish, custom personality, usage metrics | No multi-user shared chat rooms; no cloud telemetry upload |
| 2 | **Voice Intelligence** | `Hey JARVIS` + custom wake word, opt-in continuous mode, push-to-talk, Silero VAD, Faster Whisper STT, Piper/Kokoro TTS, barge-in, PipeWire audio, visible mic LED | No silent/hidden mic recording; no cloud-only voice dependency |
| 3 | **Desktop Control** | Approved app launch/close, window/workspace control, browser URLs, volume/brightness, clipboard, screenshots, notifications, file search/org, power actions (approved), multi-monitor, shortcuts, tray | No root execution; no unapproved process killing or arbitrary `bash -c` |
| 4 | **Vision Intelligence** | Screenshot analysis, local OCR, app context, UI element recognition, visual error debugging, UI comparison, annotations, permissioned GUI automation, app exclusion list, capture history | No Wayland portal bypass; no capturing excluded password managers/banking windows |
| 5 | **Personal Memory** | Working, episodic, semantic, procedural memory; convo history; preferences; project knowledge; doc indexing; RAG; editing/deletion; retention; sensitive exclusions; export/backup/restore | No automatic upload of personal memory to third-party vector SaaS |
| 6 | **Developer Intelligence** | Repo/diff/arch analysis, code gen/review/debug, Git/branches, test/build execution, dependency/security/perf checks, API/DB inspection, Docker, adapters for 10 dev tools | No guaranteed undocumented private GUI hooks in third-party IDEs; uses documented CLI/LSP/MCP/extension protocols with safe fallbacks |
| 7 | **System Monitoring** | CPU/RAM/GPU/disk/swap/network, battery/thermals/uptime, processes/systemd services, Docker containers, history, threshold alerts, AI diagnostics | No kernel module injection or automatic destructive service restarts without approval |
| 8 | **Technology Intelligence** | 27+ topic domains (AI, agents, LLMs, GitHub Trending, JS/TS/React/Next/Node/Go/Python/Rust, Cyber/CVE/XDR/SIEM, DevOps/K8s/Cloud, Arch/UI), RSS/official APIs, dedup, AI summaries, daily briefings | No scraping behind paywalls, CAPTCHAs, or violating `robots.txt`/API rate limits |
| 9 | **Personal Productivity** | Calendar, meetings, email triage (draft + approval), reminders, tasks, notes, doc/PDF analysis, daily briefings, PKB, focus mode, routines | No autonomous email sending without explicit approval (`SEC-005`) |
| 10 | **Automation Engine** | NL creation, visual DAG builder, cron & event triggers, branching, seq/parallel, approval steps, retries, timeouts, cancel, recovery, history, templates, concurrency/idempotency, versioning | No unbounded infinite loop execution (`AUTO-010`) |
| 11 | **AI Agent Architecture** | Shared orchestration engine with 17 typed agent roles, scoped tool groups, handoffs, verification loop | No 17 separate heavyweight LLM processes |
| 12 | **Plugins & MCP** | Registry, manifests, lifecycle, permissions, discovery, MCP client/server config, tool validation, isolation, versioning, install approval, SDK docs | No loading unsigned/unapproved remote code silently |

## 3. Target Platform & Environment Scope

- **Primary:** Ubuntu 24.04 LTS, GNOME Shell 46, Wayland (default) & X11 (fallback), PipeWire audio, systemd user session.
- **Future:** Windows 11, macOS 14+, Fedora/Arch Linux via `PlatformDesktopAdapter` (`ADR-007`).

## 4. Security, Performance & Edge Cases

- **Security:** Every module obeys `PERMISSION-MATRIX.md` and `EMERGENCY-STOP.md`.
- **Performance:** Core idle footprint `< 300 MB` RAM; heavy models unload after idle timeout.
- **Edge Cases:** Systems without discrete GPU fall back gracefully to quantized CPU models (`Qwen2.5-3B`/`7B` Q4, Faster Whisper `small`/`base`).

## 5. Related Documents

- [PRD.md](PRD.md) | [FEATURE-MATRIX.md](FEATURE-MATRIX.md) | [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) | [CROSS-PLATFORM-STRATEGY.md](../04-desktop/CROSS-PLATFORM-STRATEGY.md)
