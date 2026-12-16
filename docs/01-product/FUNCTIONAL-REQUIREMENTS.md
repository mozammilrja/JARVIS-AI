# Functional Requirements — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Provide the complete, uniquely identified catalog of all **125 Functional Requirements** across JARVIS AI's 11 functional modules, each tied to priority, target implementation phase, and verification criteria.

## 2. AI Conversation Engine (`AI-001` – `AI-016`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `AI-001` | Support multi-turn natural language conversation via shared orchestrator. | P0 | Phase 2 | `API-001`, `API-003` |
| `AI-002` | Stream assistant tokens over WebSocket in real time with cancellation support. | P0 | Phase 2 | `AI-001`, `API-003` |
| `AI-003` | Persist full conversation history in SQLite WAL storage across restarts. | P0 | Phase 2 | `AI-001` |
| `AI-004` | Support creating, renaming, archiving, and switching multiple conversations. | P0 | Phase 2 | `AI-003` |
| `AI-005` | Provide full-text and semantic search across past conversations and messages. | P1 | Phase 5 | `AI-003`, `MEMORY-009` |
| `AI-006` | Support local providers (Ollama: Qwen, Llama, embeddings, vision) and optional cloud providers (OpenAI, Anthropic, Gemini) behind a uniform adapter interface. | P0 | Phase 2 | `SEC-006` |
| `AI-007` | Allow per-conversation and per-agent model selection via Model Registry. | P0 | Phase 2 | `AI-006` |
| `AI-008` | Support configurable model fallback chains when a primary provider errors, times out, or is offline. | P0 | Phase 2 | `AI-006`, `AI-007` |
| `AI-009` | Manage rolling context windows with summary compaction and pinned system context. | P0 | Phase 2 | `AI-001` |
| `AI-010` | Track and enforce per-model token budgets, warning thresholds, and context truncation rules. | P0 | Phase 2 | `AI-009` |
| `AI-011` | Support JSON-schema-validated structured responses for internal agents and UI cards. | P0 | Phase 2 | `AI-006` |
| `AI-012` | Execute structured tool calling strictly through the typed `ToolRegistry` and `ApprovalEngine`. | P0 | Phase 2 | `SEC-002`, `SEC-003` |
| `AI-013` | Support multilingual conversations (primarily English, Hindi, and Hinglish; extensible via model capabilities). | P1 | Phase 2 | `AI-001` |
| `AI-014` | Support customizable AI personality presets (tone, verbosity, proactivity, JARVIS persona). | P1 | Phase 2 | `AI-001` |
| `AI-015` | Operate core chat, tool calling, and memory workflows completely offline using local Ollama models. | P0 | Phase 2 | `AI-006` |
| `AI-016` | Log and display token counts, latency, local/cloud breakdown, and estimated cloud spend per session/day. | P1 | Phase 2 | `AI-006` |

## 3. Voice Intelligence (`VOICE-001` – `VOICE-015`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `VOICE-001` | Detect default "Hey JARVIS" wake word locally via `openWakeWord`. | P0 | Phase 3 | `PERF-006` |
| `VOICE-002` | Support configuring custom wake word models and sensitivity thresholds. | P1 | Phase 3 | `VOICE-001` |
| `VOICE-003` | Support continuous wake-word listening strictly via explicit user opt-in toggle. | P0 | Phase 3 | `VOICE-001`, `SEC-013` |
| `VOICE-004` | Support Push-to-Talk activation via configurable global shortcut and UI button. | P0 | Phase 3 | `VOICE-005` |
| `VOICE-005` | Transcribe user speech locally using `Faster Whisper` with streaming/chunked capture. | P0 | Phase 3 | `VOICE-015` |
| `VOICE-006` | Synthesize natural spoken responses locally using `Piper` or `Kokoro` TTS engines. | P0 | Phase 3 | `AI-002` |
| `VOICE-007` | Support multi-turn hands-free conversational follow-up window after response completion. | P1 | Phase 3 | `VOICE-005`, `VOICE-006` |
| `VOICE-008` | Support voice interruption (barge-in) that halts active TTS playback when user speech is detected. | P0 | Phase 3 | `VOICE-006`, `VOICE-009` |
| `VOICE-009` | Detect speech boundaries accurately using `Silero VAD`. | P0 | Phase 3 | `VOICE-005` |
| `VOICE-010` | Apply PipeWire-compatible noise suppression and FFmpeg audio normalization/resampling. | P1 | Phase 3 | `VOICE-005` |
| `VOICE-011` | Allow selecting and hot-switching PipeWire input microphones and output speakers. | P0 | Phase 3 | `VOICE-005`, `VOICE-006` |
| `VOICE-012` | Manage multiple TTS voice profiles (Piper/Kokoro voices, pitch/style metadata). | P1 | Phase 3 | `VOICE-006` |
| `VOICE-013` | Configure TTS playback speed (`0.75x`–`2.0x`) without pitch distortion. | P1 | Phase 3 | `VOICE-006` |
| `VOICE-014` | Support English, Hindi, and Hinglish speech recognition and appropriate voice output routing offline. | P0 | Phase 3 | `VOICE-005`, `VOICE-006` |
| `VOICE-015` | Display persistent visible microphone active/listening/processing indicators whenever audio capture is open. | P0 | Phase 3 | `SEC-013`, `UI-002` |

## 4. Desktop & Computer Control (`DESKTOP-001` – `DESKTOP-014`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `DESKTOP-001` | Launch and gracefully close applications strictly from the user-approved application registry. | P0 | Phase 4 | `SEC-003` |
| `DESKTOP-002` | Manage windows (focus, move, resize, minimize, maximize, tile) and GNOME workspaces via Wayland/X11 adapters. | P1 | Phase 4 | `DESKTOP-001` |
| `DESKTOP-003` | Open URLs and perform permissioned browser navigation/automation via Playwright or default browser. | P1 | Phase 4 | `SEC-002` |
| `DESKTOP-004` | Read and adjust system audio volume/mute (PipeWire/PulseAudio) and display brightness (sysfs/D-Bus). | P0 | Phase 4 | `SEC-002` |
| `DESKTOP-005` | Read and write clipboard text/images with sensitive-content redaction options and user visibility. | P1 | Phase 4 | `SEC-014` |
| `DESKTOP-006` | Capture desktop/window/region screenshots via XDG Desktop Portal (Wayland) or native X11 adapter. | P0 | Phase 4 | `SEC-013` |
| `DESKTOP-007` | Send native desktop notifications via `org.freedesktop.Notifications` D-Bus interface. | P0 | Phase 4 | `API-003` |
| `DESKTOP-008` | Search and organize files (move, rename, tag, archive) strictly within approved filesystem roots. | P0 | Phase 4 | `SEC-004`, `SEC-005` |
| `DESKTOP-009` | Discover installed `.desktop` applications and populate/sync the allowlist registry for user approval. | P0 | Phase 4 | `DESKTOP-001` |
| `DESKTOP-010` | Integrate with safe GNOME/Ubuntu settings (theme dark/light, Do Not Disturb, Wi-Fi status read). | P2 | Phase 4 | `SEC-002` |
| `DESKTOP-011` | Trigger lock screen, suspend, reboot, or shutdown strictly with explicit `Critical` approval confirmation. | P0 | Phase 4 | `SEC-005` |
| `DESKTOP-012` | Detect multi-monitor layouts, active display geometry, and DPI scaling across Wayland and X11. | P1 | Phase 4 | `DESKTOP-002` |
| `DESKTOP-013` | Register global keyboard shortcuts (Push-to-Talk, Command Palette, Emergency Stop) respecting Wayland GlobalShortcuts portal / X11 grabs. | P0 | Phase 4 | `UI-004`, `SEC-011` |
| `DESKTOP-014` | Provide a persistent system tray icon with status, quick chat, mic mute, and Emergency Stop controls. | P0 | Phase 4 | `UI-003` |

## 5. Vision Intelligence (`VISION-001` – `VISION-011`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `VISION-001` | Analyze user-initiated or portal-permitted screenshots using local vision LLMs (e.g., Qwen2.5-VL/LLaVA) or approved cloud vision. | P0 | Phase 6 | `DESKTOP-006`, `AI-006` |
| `VISION-002` | Perform local offline OCR on screenshots and images to extract selectable text and code snippets. | P0 | Phase 6 | `VISION-001` |
| `VISION-003` | Summarize current screen content and infer active workflow context upon user request. | P1 | Phase 6 | `VISION-001`, `VISION-002` |
| `VISION-004` | Detect active application metadata (window title/app ID via permitted D-Bus/AT-SPI/X11 interfaces). | P1 | Phase 6 | `DESKTOP-002` |
| `VISION-005` | Identify interactive UI elements via AT-SPI accessibility tree combined with visual bounding boxes. | P1 | Phase 6 | `VISION-001` |
| `VISION-006` | Recognize compiler/terminal/UI error dialogs and trace them to actionable debugging suggestions. | P0 | Phase 6 | `VISION-001`, `VISION-002` |
| `VISION-007` | Support visual debugging and side-by-side UI design comparison between reference mockups and rendered windows. | P2 | Phase 6 | `VISION-001` |
| `VISION-008` | Render non-destructive screen annotations/overlays (bounding highlights, callouts) and analyze uploaded local images. | P2 | Phase 6 | `VISION-001` |
| `VISION-009` | Execute permission-based GUI automation (click/type) only via authorized Wayland RemoteDesktop portal / X11 + per-step approval. | P1 | Phase 6 | `VISION-005`, `SEC-005`, `SEC-013` |
| `VISION-010` | Enforce a configurable sensitive application exclusion list (password managers, banking, private tabs) that blocks capture & vision inference. | P0 | Phase 6 | `VISION-004`, `SEC-014` |
| `VISION-011` | Store opt-in screen capture history locally with configurable auto-purge, thumbnail inspection, and instant wipe controls. | P1 | Phase 6 | `SEC-014`, `MEMORY-011` |

## 6. Personal Memory (`MEMORY-001` – `MEMORY-013`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `MEMORY-001` | Maintain session-scoped working memory (active task state, scratch variables, recent tool outputs). | P0 | Phase 5 | `AI-009` |
| `MEMORY-002` | Store episodic memory summarizing past interactions, decisions, and task outcomes with timestamps. | P1 | Phase 5 | `MEMORY-001` |
| `MEMORY-003` | Store semantic memory for long-term user facts, preferences, and domain knowledge. | P0 | Phase 5 | `MEMORY-009` |
| `MEMORY-004` | Store procedural memory capturing repeatable user patterns, preferred tool chains, and workflow recipes. | P2 | Phase 5 | `MEMORY-002` |
| `MEMORY-005` | Index persistent conversation history for cross-session retrieval and continuity. | P0 | Phase 5 | `AI-003`, `MEMORY-009` |
| `MEMORY-006` | Persist structured personal preferences (coding style, response format, units, locale). | P0 | Phase 5 | `MEMORY-003` |
| `MEMORY-007` | Maintain project-scoped knowledge profiles linked to local repository workspaces. | P0 | Phase 5 | `MEMORY-008` |
| `MEMORY-008` | Incrementally index local documents (Markdown, code, PDF, TXT) into chunked embeddings. | P0 | Phase 5 | `PERF-010` |
| `MEMORY-009` | Perform hybrid semantic (`sqlite-vec`) + keyword (FTS5) RAG search with source citations. | P0 | Phase 5 | `MEMORY-008` |
| `MEMORY-010` | Automatically propose or extract candidate memories post-turn with confidence scoring and user visibility. | P1 | Phase 5 | `MEMORY-003` |
| `MEMORY-011` | Allow users to inspect, edit, pin, and permanently delete any stored memory or indexed document. | P0 | Phase 5 | `MEMORY-003` |
| `MEMORY-012` | Enforce configurable TTL retention policies and sensitive-data exclusion patterns (keys, SSNs, private folders). | P0 | Phase 5 | `SEC-014` |
| `MEMORY-013` | Support full local JSON/Markdown export and encrypted or checksummed SQLite backup and restore. | P0 | Phase 5 | `MEMORY-003` |

## 7. Developer Intelligence (`DEV-001` – `DEV-014`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `DEV-001` | Index and analyze local repositories (tree structure, language breakdown, dependency graph, symbol map). | P0 | Phase 7 | `MEMORY-007`, `SEC-004` |
| `DEV-002` | Generate, explain, and review code changes with explicit diff previews prior to writing files. | P0 | Phase 7 | `DEV-001`, `SEC-005` |
| `DEV-003` | Assist root-cause debugging by correlating stack traces, logs, recent commits, and source files. | P0 | Phase 7 | `DEV-001`, `DEV-004` |
| `DEV-004` | Integrate with Git (`status`, `diff`, `log`, branch creation/switch, commit drafting with approval). | P0 | Phase 7 | `SEC-004`, `SEC-005` |
| `DEV-005` | Generate unit/integration tests and execute approved project test runners (`pytest`, `vitest`, `cargo test`) with parsed output. | P0 | Phase 7 | `DEV-001`, `SEC-003` |
| `DEV-006` | Execute and monitor local build pipelines with streaming stdout/stderr and error extraction. | P1 | Phase 7 | `DEV-005` |
| `DEV-007` | Inspect package manifests (`package.json`, `pyproject.toml`, `Cargo.toml`) for outdated or vulnerable dependencies. | P1 | Phase 7 | `DEV-001` |
| `DEV-008` | Support local HTTP API endpoint testing and read-only SQLite/local database schema inspection. | P1 | Phase 7 | `SEC-002` |
| `DEV-009` | Monitor and manage local Docker containers, images, logs, and Compose stacks via Docker Engine socket/CLI with risk-tiered approvals. | P0 | Phase 7 | `SEC-005`, `SYSTEM-004` |
| `DEV-010` | Perform static code security/quality analysis (secrets scan, Ruff/ESLint integration) and performance hotspot guidance. | P1 | Phase 7 | `DEV-001` |
| `DEV-011` | Generate architecture summaries and technical documentation synchronized with repository structure. | P2 | Phase 7 | `DEV-001` |
| `DEV-012` | Implement a provider-independent `DevToolAdapter` interface with runtime capability detection (`detect_capabilities`). | P0 | Phase 7 | `PLUG-001` |
| `DEV-013` | Provide documented adapters for Claude Code, Cursor, Codex CLI, Antigravity, and VS Code with explicit fallbacks when no official automation API exists. | P1 | Phase 7 | `DEV-012` |
| `DEV-014` | Provide safe adapters for Git, GitHub (`gh`/API), Docker, Postman (collection/CLI `newman`), and interactive/captured Terminal sessions. | P0 | Phase 7 | `DEV-012`, `SEC-003` |

## 8. System Monitoring (`SYSTEM-001` – `SYSTEM-008`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `SYSTEM-001` | Collect real-time CPU, RAM, swap, disk I/O, and network throughput metrics via `psutil`. | P0 | Phase 4 | `PERF-003` |
| `SYSTEM-002` | Monitor GPU utilization, VRAM, and thermals (NVIDIA `nvidia-smi`/NVML, AMD/Intel sysfs/drm fallback). | P1 | Phase 4 | `SYSTEM-001` |
| `SYSTEM-003` | Track battery charge/discharge rate, AC state, hardware temperatures, and system uptime. | P1 | Phase 4 | `SYSTEM-001` |
| `SYSTEM-004` | List top resource-consuming processes, systemd user/system service states, and Docker container metrics. | P0 | Phase 4 | `SYSTEM-001` |
| `SYSTEM-005` | Persist downsampled resource history in SQLite with configurable retention window. | P1 | Phase 4 | `SYSTEM-001` |
| `SYSTEM-006` | Trigger configurable threshold alerts (high CPU, low disk, thermal throttling, low battery) via Event Bus & notifications. | P1 | Phase 4 | `SYSTEM-001`, `DESKTOP-007` |
| `SYSTEM-007` | Generate AI-assisted diagnostic recommendations correlating resource spikes with running processes or logs. | P2 | Phase 4 | `SYSTEM-004`, `AI-001` |
| `SYSTEM-008` | Expose user-approved safe process/service remediation actions (e.g., restart specific Docker container with approval). | P1 | Phase 4 | `SYSTEM-004`, `SEC-005` |

## 9. Automation Engine (`AUTO-001` – `AUTO-011`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `AUTO-001` | Generate valid workflow definitions from natural language instructions via `WorkflowAgent`. | P1 | Phase 8 | `AUTO-002`, `AI-011` |
| `AUTO-002` | Provide a visual DAG workflow builder UI supporting nodes, edges, conditions, and parameter editing. | P1 | Phase 8 | `UI-001` |
| `AUTO-003` | Support cron/interval scheduled triggers via `APScheduler` persistent job store. | P0 | Phase 8 | `API-001` |
| `AUTO-004` | Support event-based triggers subscribed to internal Event Bus topics (system alerts, file changes, webhook/intel events). | P1 | Phase 8 | `AUTO-003` |
| `AUTO-005` | Execute conditional branches, sequential steps, and bounded parallel fan-out steps. | P0 | Phase 8 | `AUTO-003` |
| `AUTO-006` | Pause workflow execution cleanly at `ApprovalStep` nodes until user approves/rejects or timeout expires. | P0 | Phase 8 | `SEC-005` |
| `AUTO-007` | Enforce per-step retry policies (exponential backoff) and configurable execution timeouts. | P0 | Phase 8 | `AUTO-005` |
| `AUTO-008` | Support instant cancellation, failure recovery/resume from checkpoint, and Emergency Stop preemption. | P0 | Phase 8 | `SEC-011` |
| `AUTO-009` | Persist detailed workflow run history, step inputs/outputs, durations, and error traces. | P0 | Phase 8 | `AUTO-005` |
| `AUTO-010` | Enforce global/per-workflow concurrency limits and idempotency keys to prevent duplicate side effects. | P0 | Phase 8 | `PERF-009` |
| `AUTO-011` | Provide reusable workflow templates and immutable workflow definition versioning with diff/rollback. | P1 | Phase 8 | `AUTO-009` |

## 10. Technology Intelligence (`NEWS-001` – `NEWS-010`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `NEWS-001` | Aggregate RSS/Atom feeds and official APIs covering all 27+ required domains (AI, LLMs, OpenAI/Anthropic/DeepMind blogs, JS/TS/React/Next/Node/Go/Python/Rust, Cyber/CVE/XDR/SIEM, DevOps/Docker/K8s/Cloud, Architecture/UI/UX). | P0 | Phase 9 | `AUTO-003` |
| `NEWS-002` | Manage sources (enable/disable, custom RSS URLs, polling cadence, ETag/Last-Modified caching, rate-limit compliance). | P0 | Phase 9 | `NEWS-001` |
| `NEWS-003` | Deduplicate syndicated/cross-posted items using canonical URL normalization and title/content similarity hashing. | P1 | Phase 9 | `NEWS-001` |
| `NEWS-004` | Generate concise AI summaries, key takeaways, and relevance tags offline or via configured LLM. | P1 | Phase 9 | `NEWS-001`, `AI-001` |
| `NEWS-005` | Rank and recommend items based on user tech stack, starred projects, and reading behavior. | P2 | Phase 9 | `NEWS-001`, `MEMORY-006` |
| `NEWS-006` | Discover trending open-source repositories via official GitHub APIs/RSS feeds with language/topic filtering. | P1 | Phase 9 | `NEWS-001` |
| `NEWS-007` | Compile scheduled Daily Technology Briefings combining top releases, trending repos, and security CVEs. | P1 | Phase 9 | `NEWS-004`, `AUTO-003` |
| `NEWS-008` | Trigger priority notifications for critical CVE advisories or watched library/LLM releases. | P1 | Phase 9 | `NEWS-001`, `DESKTOP-007` |
| `NEWS-009` | Support bookmarking, full-text search, tag/category/date filtering, and saving items into Personal Memory. | P0 | Phase 9 | `NEWS-001`, `MEMORY-008` |
| `NEWS-010` | Preserve explicit source attribution, publication timestamps, and original URLs on every summarized item. | P0 | Phase 9 | `NEWS-001`, `SEC-007` |

## 11. Personal Productivity (`PROD-001` – `PROD-007`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `PROD-001` | Manage local calendar events & meetings with optional ICS/CalDAV sync adapters. | P1 | Phase 9 | `AUTO-003` |
| `PROD-002` | Triage and summarize emails via optional IMAP/OAuth adapter; require explicit approval before sending or deleting mail. | P2 | Phase 9 | `SEC-005`, `SEC-006` |
| `PROD-003` | Create, schedule, snooze, and complete local tasks and desktop reminders. | P0 | Phase 9 | `DESKTOP-007` |
| `PROD-004` | Maintain Markdown-backed personal notes linked to the Personal Knowledge Base & RAG index. | P0 | Phase 9 | `MEMORY-008` |
| `PROD-005` | Analyze local documents and PDFs (text extraction, structured summary, Q&A with page citations). | P0 | Phase 9 | `MEMORY-008`, `AI-001` |
| `PROD-006` | Generate personalized Daily Briefings combining agenda, overdue tasks, system health, and tech news. | P1 | Phase 9 | `PROD-001`, `PROD-003`, `NEWS-007` |
| `PROD-007` | Provide Focus Mode & personal routines (mute non-critical notifications, launch study/work layout, Pomodoro timer). | P1 | Phase 9 | `DESKTOP-007`, `AUTO-005` |

## 12. Plugin & MCP Architecture (`PLUG-001` – `PLUG-006`)

| ID | Requirement Description | Priority | Phase | Dependencies |
| :--- | :--- | :---: | :---: | :--- |
| `PLUG-001` | Maintain a local plugin registry parsing signed/verified `jarvis-plugin.json` manifests (version, compatibility, permissions). | P1 | Phase 8 | `SEC-002` |
| `PLUG-002` | Manage plugin lifecycle (discover, install with explicit approval, enable, disable, update, uninstall). | P1 | Phase 8 | `PLUG-001`, `SEC-005` |
| `PLUG-003` | Enforce declared plugin permission scopes and process/sandbox isolation boundaries. | P0 | Phase 8 | `SEC-002`, `SEC-009` |
| `PLUG-004` | Implement an MCP (Model Context Protocol) client supporting `stdio` and local `SSE/Streamable HTTP` servers. | P0 | Phase 7 | `AI-012` |
| `PLUG-005` | Discover, validate JSON schemas, and namespace-prefix MCP tools into `ToolRegistry` with risk classification. | P0 | Phase 7 | `PLUG-004`, `SEC-002`, `SEC-007` |
| `PLUG-006` | Provide a documented Python/JSON-schema Plugin SDK and compatibility versioning guide. | P2 | Phase 10 | `PLUG-001` |

## 13. Related Documents

- [NON-FUNCTIONAL-REQUIREMENTS.md](NON-FUNCTIONAL-REQUIREMENTS.md) | [FEATURE-MATRIX.md](FEATURE-MATRIX.md) | [ACCEPTANCE-CRITERIA.md](ACCEPTANCE-CRITERIA.md) | [REQUIREMENTS-TRACEABILITY.md](../16-validation/REQUIREMENTS-TRACEABILITY.md)
