# User Stories — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Translate product capabilities into structured user stories mapped directly to personas, requirement IDs, and acceptance criteria.

## 2. Epic & Story Catalog

| Story ID | Persona | User Story | Mapped Requirements |
| :--- | :--- | :--- | :--- |
| `US-001` | Aarav | As a developer, I want to chat with a local Ollama model with streaming output and automatic fallback so I can work uninterrupted offline or online. | `AI-001`, `AI-002`, `AI-006`, `AI-008`, `AI-015` |
| `US-002` | Rohan | As a user, I want to say "Hey JARVIS" or press Push-to-Talk in English, Hindi, or Hinglish and interrupt mid-response so voice feels natural and private. | `VOICE-001`, `VOICE-004`, `VOICE-008`, `VOICE-014`, `VOICE-015` |
| `US-003` | Rohan | As a desktop user, I want to launch approved apps, adjust volume/brightness, and organize files via natural language without risking unintended deletions. | `DESKTOP-001`, `DESKTOP-004`, `DESKTOP-008`, `SEC-005` |
| `US-004` | Aarav | As a developer, I want to share a screenshot or active window via Wayland Portal so JARVIS can OCR stack traces and explain UI bugs while excluding my password manager. | `VISION-001`, `VISION-002`, `VISION-006`, `VISION-010`, `VISION-011` |
| `US-005` | Aarav | As a user, I want JARVIS to remember my project architecture and preferences across sessions while letting me inspect, edit, or delete memories anytime. | `MEMORY-001`–`MEMORY-012` |
| `US-006` | Aarav | As a polyglot coder, I want JARVIS to analyze my Git diffs, run tests, monitor Docker containers, and delegate tasks to Cursor or Claude Code via unified adapters. | `DEV-001`–`DEV-014` |
| `US-007` | Maya | As a systems engineer, I want real-time CPU/RAM/GPU/thermal telemetry and AI diagnostic hints when a container or systemd service misbehaves. | `SYSTEM-001`–`SYSTEM-008` |
| `US-008` | Maya | As a security engineer, I want a morning Tech Intelligence briefing summarizing new CVEs, GitHub Trending repos, and AI/Rust/DevOps releases with source links. | `NEWS-001`–`NEWS-010` |
| `US-009` | Rohan | As a busy builder, I want JARVIS to manage my reminders, notes, PDF summaries, focus mode, and draft email replies requiring my approval before sending. | `PROD-001`–`PROD-007`, `SEC-005` |
| `US-010` | Maya | As an automation user, I want to create scheduled or event-driven workflows in natural language or a visual DAG builder with approval steps and an emergency stop. | `AUTO-001`–`AUTO-011`, `SEC-011` |
| `US-011` | Maya | As a security-conscious user, I want every tool execution logged, secrets stored in the OS keyring, and prompt injection prevented from escalating permissions. | `SEC-001`–`SEC-015` |
| `US-012` | Aarav | As a power user, I want to install vetted MCP servers and plugins with explicit permission manifests to extend JARVIS safely. | `PLUG-001`–`PLUG-006` |

## 3. Related Documents

- [USER-PERSONAS.md](USER-PERSONAS.md) | [USE-CASES.md](USE-CASES.md) | [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) | [ACCEPTANCE-CRITERIA.md](ACCEPTANCE-CRITERIA.md)
