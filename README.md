# JARVIS AI

> **Local-First Personal AI Desktop Assistant for Ubuntu 24.04 LTS (Linux Desktop)**  
> **Document Version:** 1.0.0 | **Status:** Documentation & Architecture Phase (Implementation: `NOT_STARTED`)

---

## 1. Overview

**JARVIS AI** is a local-first, privacy-respecting personal AI desktop assistant built for Ubuntu 24.04 LTS (GNOME on Wayland and X11), designed with a cross-platform architecture for future Windows, macOS, and broader Linux support. Inspired by modern AI agents, voice interfaces, AI coding assistants, and permission-gated computer-use systems, JARVIS AI combines:

- **Hybrid AI Conversation Engine:** Local inference via Ollama (Qwen, Llama, local embeddings, local vision) with optional, consent-gated cloud adapters (OpenAI, Anthropic, Gemini).
- **Offline-First Voice Intelligence:** Wake word detection (`openWakeWord`), VAD (`Silero VAD`), speech-to-text (`Faster Whisper`), and text-to-speech (`Piper`, `Kokoro`) with English, Hindi, and Hinglish support.
- **Permission-Gated Desktop & Vision Control:** Wayland/XDG Desktop Portal and X11-aware window/application management, screen understanding, OCR, and strict allowlisted tool execution.
- **Layered Personal Memory:** Working, episodic, semantic, and procedural memory backed by SQLite (WAL mode) + `sqlite-vec` vector search.
- **Developer & Technology Intelligence:** Provider-independent developer tool adapters (Claude Code, Cursor, Codex CLI, Antigravity, VS Code, Git, Docker, Terminal) plus an integrated RSS/official-API Technology Intelligence hub.
- **Deterministic Automation & Security:** DAG workflow engine with approval gates, OS keyring secret storage, audit logging, and hardware-accessible Emergency Stop.

## 2. Technology Stack Summary

| Layer | Primary Technologies |
| :--- | :--- |
| **Monorepo & Desktop Shell** | Turborepo, npm workspaces, Tauri 2, Rust |
| **Frontend UI** | React, TypeScript (strict), Vite, Tailwind CSS, shadcn/ui, ReUI, Lucide Icons, Motion, Zustand, TanStack Query, React Hook Form, Zod |
| **Backend Orchestration** | Python 3.12+, FastAPI, Pydantic v2, AsyncIO, WebSockets, APScheduler, `psutil` |
| **AI & Agents** | Ollama, LangGraph (or lightweight state-graph orchestrator), MCP (Model Context Protocol), OpenAI/Anthropic/Gemini adapters |
| **Voice & Audio** | `openWakeWord`, `Silero VAD`, `Faster Whisper`, `Piper`, `Kokoro`, FFmpeg, PipeWire |
| **Database & Secrets** | SQLite (WAL mode), `sqlite-vec`, OS Keyring (`SecretStorage` / `libsecret`) |
| **Desktop Integration** | Tauri native commands, D-Bus, XDG Desktop Portal, AT-SPI2, Playwright |
| **Testing & Quality** | Vitest, React Testing Library, Playwright, Pytest, HTTPX, Cargo test, ESLint, Prettier, Ruff, GitHub Actions |

## 3. Repository & Documentation Structure

```text
jarvis-ai/
├── README.md                 # Project overview and quick navigation
├── AGENTS.md                 # Shared coding agent instructions (Codex, generic agents)
├── CLAUDE.md                 # Claude Code instructions and workflow rules
├── .cursor/rules/            # Modular Cursor AI coding rules (.mdc)
├── docs/                     # Complete Product, Architecture, Security & Roadmap specs
│   ├── README.md             # Master documentation index
│   ├── 01-product/           # PRD, Vision, Scope, Personas, Requirements, Acceptance
│   ├── 02-architecture/      # System, HLD, LLD, Frontend, Backend, Desktop, Events
│   ├── 03-ai/                # AI Engine, Providers, Agents, Tools, Memory, RAG, Voice, Vision, MCP
│   ├── 04-desktop/           # Linux, Wayland, X11, Apps, Files, Browser, Monitoring, Cross-Platform
│   ├── 05-developer/         # Developer Agent & Tool Integrations (Claude Code, Cursor, etc.)
│   ├── 06-database/          # SQLite WAL, Schema, ERD, Data Dictionary, Vector Search, Backups
│   ├── 07-api/               # REST API, OpenAPI 3.1 YAML, WebSockets, Events, Security
│   ├── 08-ui-ux/             # Design System, 90-Screen Inventory, Flows, Stitch Prompt
│   ├── 09-security/          # Threat Model, Permissions, Approvals, Sandbox, Prompt Injection, E-Stop
│   ├── 10-automation/        # Automation Engine, Workflow Schema, State Machine, Scheduler
│   ├── 11-intelligence/      # Technology Intelligence, RSS/API Aggregation, Briefings
│   ├── 12-testing/           # Unit, Integration, E2E, Security, AI Eval, Voice, Performance Plans
│   ├── 13-deployment/        # Local Dev, Hardware Req, Ubuntu Packaging, Systemd, CI/CD
│   ├── 14-roadmap/           # Phases 0–10, Task Backlog, Implementation Tracker
│   ├── 15-decisions/         # Architecture Decision Records (ADR-001 through ADR-007)
│   └── 16-validation/        # Traceability Matrix, Checklist, Review, Risks, Gaps, Final Report
└── scripts/
    └── validate-docs.py      # Automated documentation & cross-reference validator
```

## 4. Current Project Status

- **Documentation Phase:** Complete and validated via [`scripts/validate-docs.py`](scripts/validate-docs.py).
- **Application Implementation Status:** `NOT_STARTED`. No application source code has been scaffolded yet; Phase 0 (`docs/14-roadmap/PHASE-00-POC.md`) must be executed first to validate Wayland portals, `sqlite-vec` packaging, and local voice/LLM latency on target hardware.

## 5. Getting Started (Next Steps)

1. Read the [Master Documentation Index](docs/README.md) and [Product Requirements Document (PRD)](docs/01-product/PRD.md).
2. Review [Architecture Decision Records](docs/15-decisions/README.md) and [Security Architecture](docs/09-security/SECURITY-ARCHITECTURE.md).
3. Run documentation validation:
   ```bash
   python3 scripts/validate-docs.py
   ```
4. Begin **Phase 0: Technical POC** as specified in [PHASE-00-POC.md](docs/14-roadmap/PHASE-00-POC.md).
