# User Personas — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define target user archetypes, technical constraints, workflows, and accessibility/privacy expectations for JARVIS AI on Ubuntu 24.04 LTS.

## 2. Primary Personas

### Persona 1: Aarav — Full-Stack & AI Systems Developer (Primary)
- **Environment:** Ubuntu 24.04 LTS (GNOME Wayland) laptop, 16–32 GB RAM, optional RTX 4060 GPU or integrated graphics.
- **Tools Used:** VS Code, Cursor, Claude Code, Antigravity, Docker, Git, GitHub, Terminal, Postman.
- **Goals:** Voice-assisted debugging, fast repo onboarding, PR/diff reviews, automated local test/build monitoring, daily AI/GitHub Trending briefings, zero cloud lock-in for proprietary client code.
- **Pain Points:** Context-switching across 10 terminals/tabs; SaaS AI tools lacking local filesystem/Docker context; noisy RSS feeds; fear of AI tools running destructive commands.
- **Key Modules:** Developer Intelligence, AI Chat, Memory/RAG, Tech Intelligence, Vision Error Debugger.

### Persona 2: Maya — Security & DevOps Engineer (Power User)
- **Environment:** Ubuntu 24.04 LTS workstation (X11 or Wayland, dual monitors), heavy Docker/Kubernetes/systemd usage.
- **Goals:** Real-time CPU/RAM/GPU/container monitoring, CVE & cybersecurity advisory tracking (`NEWS-001`–`NEWS-010`), deterministic scheduled automation workflows, strict auditability of every AI action.
- **Pain Points:** Black-box agents with broad permissions; cloud assistants transmitting sensitive infra logs; unmonitored background daemons eating battery/RAM.
- **Key Modules:** Security & Audit Logs, System Monitoring, Automation Engine, Tech Intelligence (CVE/XDR/SIEM).

### Persona 3: Rohan — Multilingual Indie Builder & Researcher (Hybrid Voice/Productivity User)
- **Environment:** Ubuntu 24.04 laptop, mid-range CPU, works offline on trains/flights, switches between English, Hindi, and Hinglish.
- **Goals:** Hands-free voice dictation and conversation (`VOICE-014`), PDF/document analysis, daily personal briefings, notes, reminders, focus mode routines, and quick window/media control.
- **Pain Points:** Cloud voice assistants failing offline or misunderstanding Hinglish; sluggish Electron apps draining battery.
- **Key Modules:** Voice Intelligence, Personal Memory, Productivity, Desktop Control, Floating Voice Orb.

## 3. Persona-to-Module Priority Mapping

| Persona | P0 Critical Modules | P1 High-Value Modules | Key Security Expectation |
| :--- | :--- | :--- | :--- |
| **Aarav (Developer)** | AI Chat, Developer Agent, Memory/RAG | Vision Debugging, Automation, MCP | Local-only code indexing unless cloud explicitly approved |
| **Maya (SecOps/DevOps)** | Security/Audit, System Monitor, Automation | Tech Intel (CVEs), Docker Integration | Zero root execution; immutable audit trail; E-Stop |
| **Rohan (Indie/Voice)** | Voice (EN/HI/Hinglish), Productivity, Desktop | Tech Intel Briefings, Vision OCR | Visible mic indicator; offline STT/TTS; low battery impact |

## 4. Related Documents

- [USER-STORIES.md](USER-STORIES.md) | [USE-CASES.md](USE-CASES.md) | [DESIGN-SYSTEM.md](../08-ui-ux/DESIGN-SYSTEM.md)
