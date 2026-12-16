# Product Vision — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the long-term product philosophy, user value proposition, and architectural principles guiding **JARVIS AI** from initial Ubuntu 24.04 LTS desktop release through cross-platform evolution.

## 2. Vision Statement

> **For developers, power users, and technical builders who want an intelligent desktop partner without surrendering their data to cloud SaaS silos, JARVIS AI is a local-first personal AI operating layer that understands voice, screen, code, and system state—executing trusted automations with transparent human-in-the-loop control.**

## 3. Core Product Pillars

| Pillar | Principle | Concrete Manifestation |
| :--- | :--- | :--- |
| **Local-First Sovereignty** | Your machine, your data, your compute | SQLite WAL + `sqlite-vec` on disk; Ollama + Faster Whisper + Piper run 100% offline (`ADR-001`). |
| **Consent-First Autonomy** | Power without reckless automation | Risk-tiered tool execution; Wayland portal compliance; explicit approvals for destructive or external actions (`ADR-006`). |
| **Ambient & Multimodal** | Voice, vision, and keyboard in harmony | Floating Voice Orb (`SCR-087`), `Ctrl+K` command palette (`SCR-088`), OCR/screen debugging, and tray control (`SCR-089`). |
| **Developer-Native** | Built for real software engineering | Git, Docker, tests, builds, and unified adapters for Claude Code, Cursor, Codex CLI, Antigravity, and VS Code. |
| **Resource Respectful** | Lightweight on personal laptops | `<3s` startup, `<300 MB` idle RAM (excl. models), on-demand model loading & idle unloading (`PERF-001`–`PERF-008`). |

## 4. Scope & Boundaries

- **Primary User:** Single technical user operating a personal Ubuntu 24.04 LTS workstation or laptop.
- **Anti-Goals:** Never become an intrusive background surveillance daemon, never require a paid cloud subscription for core usage, and never bundle an unguarded bash execution loop.

## 5. Dependencies & Success Metrics (Targets)

- **Dependencies:** [PRD.md](PRD.md), [ADR-001-LOCAL-FIRST.md](../15-decisions/ADR-001-LOCAL-FIRST.md), [HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md).
- **Target UX Benchmarks (to validate in Phase 0/10):** Wake-word response `< 500 ms`, local UI interaction `< 100 ms`, zero unapproved destructive executions, 100% core feature availability offline.

## 6. Related Documents

- [PRD.md](PRD.md) | [PRODUCT-SCOPE.md](PRODUCT-SCOPE.md) | [USER-PERSONAS.md](USER-PERSONAS.md) | [CROSS-PLATFORM-STRATEGY.md](../04-desktop/CROSS-PLATFORM-STRATEGY.md)
