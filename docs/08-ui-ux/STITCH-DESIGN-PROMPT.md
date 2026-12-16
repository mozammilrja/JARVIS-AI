# Google Stitch Design Prompt — JARVIS AI (Complete 90-Screen Desktop Suite)

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Provide one comprehensive, copy-paste-ready **Google Stitch** design generation prompt specifying the complete **90-screen inventory (`SCR-001`–`SCR-090`)**, visual tokens, component system (`Tailwind CSS + shadcn/ui + ReUI + Lucide Icons`), and Ubuntu 24.04 native desktop ergonomics.

## 2. Master Google Stitch Prompt

```text
Design a production-grade, futuristic, dark-first desktop UI system for "JARVIS AI", a local-first personal AI desktop assistant built with Tauri 2 + React + Tailwind CSS + shadcn/ui + ReUI + Lucide Icons for Ubuntu 24.04 LTS (GNOME).

VISUAL DIRECTION & DESIGN TOKENS:
- Aesthetic: Clean avionics / precision developer cockpit. Minimal visual noise, crisp 1px borders (#1E2C42), zero cluttered neon blur spam.
- Dark Theme (Primary): Canvas #070B12, Surface Cards #0E1522, Elevated Popovers #151F30, Primary Text #EEF4FF, Muted Text #8CA1BE.
- Optional Light Theme Parity: Canvas #F4F7FB, Surface #FFFFFF, Elevated #EBF1F8, Text #0B1320.
- Accents: Cyan (#06B6D4 / #22D3EE) for active voice, focus rings, and JARVIS orb; Electric Blue (#3B82F6) for primary interactive actions; Emerald (#10B981) for healthy local status; Amber (#F59E0B) for Medium risk / fallback; Crimson (#EF4444) for High/Critical approval gates & Emergency Stop.
- Typography: Inter for UI, JetBrains Mono for metrics, shortcuts, code diffs, and requirement/correlation IDs.
- Desktop Shell: Persistent top HUD bar (Active Model Local/Cloud badge, Visible Microphone Indicator LED, Pending Approvals counter, Offline Lock toggle, and a non-dismissible red Emergency Stop button), collapsible left sidebar navigation, resizable split panels, and global Ctrl+K Command Palette.
- Every screen must include clean Loading (skeleton), Empty, Error, and Permission-Denied / Approval-Gated states with WCAG AA contrast.

COMPLETE 90-SCREEN INVENTORY TO DESIGN:

1. ONBOARDING WIZARD (6 screens: SCR-001 to SCR-006):
- SCR-001 Welcome & Local-First Pledge (/onboarding/welcome)
- SCR-002 System & Hardware Readiness Check (/onboarding/hardware)
- SCR-003 Wayland Portal & Desktop Permissions (/onboarding/permissions)
- SCR-004 AI Provider & Model Setup — Ollama + optional keyring cloud keys (/onboarding/ai)
- SCR-005 Voice & Wake Word Calibration — PipeWire devices, waveform, opt-in Hey JARVIS (/onboarding/voice)
- SCR-006 Workspace Roots & Privacy Defaults (/onboarding/privacy)

2. DASHBOARD (4 screens: SCR-007 to SCR-010):
- SCR-007 Command Center Home — resizable cockpit with quick prompt, live CPU/RAM/GPU telemetry, morning digest, tasks, pending approvals (/)
- SCR-008 Daily Morning Briefing — unified agenda, tasks, system health, tech news + Speak Briefing player (/dashboard/briefing)
- SCR-009 Activity & Notification Center (/dashboard/notifications)
- SCR-010 Quick Diagnostics Drawer — WS, DB, loaded AI models & force-unload action (drawer:diagnostics)

3. AI CHAT ENGINE (8 screens: SCR-011 to SCR-018):
- SCR-011 Primary AI Chat Workspace — thread list, streaming Markdown, collapsible tool-call cards, attachments, voice input (/chat/:conversationId?)
- SCR-012 Conversation History & Semantic Search (/chat/search)
- SCR-013 Model Selector & Fallback Chain Drawer (drawer:model-selector)
- SCR-014 Prompt & Personality Studio (/chat/personalities)
- SCR-015 Tool Call Execution Inspector — Pydantic args, risk tier badge, redacted JSON (drawer:tool-inspector)
- SCR-016 Structured JSON & Card Output Viewer (/chat/structured)
- SCR-017 AI Token, Latency & Cost Usage Analytics (/chat/usage)
- SCR-018 Offline Mode & Provider Fallback View (/chat/offline-status)

4. VOICE INTELLIGENCE (6 screens: SCR-019 to SCR-024):
- SCR-019 Voice Studio & Live Transcript — reactive waveform canvas, mic LED, barge-in stop (/voice)
- SCR-020 Wake Word & Sensitivity Config — Hey JARVIS & custom openWakeWord models (/voice/wake-word)
- SCR-021 TTS Voice Profile & Speed Manager — Piper & Kokoro profiles, 0.75x-2.0x speed (/voice/profiles)
- SCR-022 Audio Device & Noise Suppression Mixer — PipeWire devices & Silero VAD meter (/voice/devices)
- SCR-023 Continuous Listening Opt-In & Privacy Controls (/voice/privacy)
- SCR-024 Multilingual English / Hindi / Hinglish Config (/voice/languages)

5. VISION INTELLIGENCE (6 screens: SCR-025 to SCR-030):
- SCR-025 Screen Analysis Workbench — Wayland Portal capture + image Q&A (/vision)
- SCR-026 Local OCR & Text Extractor (/vision/ocr)
- SCR-027 Visual Error Debugger — stack trace extraction -> Developer Hub (/vision/debugger)
- SCR-028 UI Design Comparison Split View — slider diff + layout critique (/vision/compare)
- SCR-029 Screen Capture History & Annotations (/vision/history)
- SCR-030 Sensitive App Exclusions & Wayland Portal Status (/vision/privacy)

6. AI AGENTS (6 screens: SCR-031 to SCR-036):
- SCR-031 Agent Orchestration Overview (/agents)
- SCR-032 Agent Registry & Capabilities — all 17 agent roles & tool scopes (/agents/registry)
- SCR-033 Live Agent Execution Trace — Supervisor -> Planner -> Specialist -> Verification (/agents/trace)
- SCR-034 Agent Tool & Permission Assignment Matrix (/agents/permissions)
- SCR-035 Multi-Agent Handoff Graph (/agents/graph)
- SCR-036 Agent Evaluation & Benchmark View (/agents/evals)

7. AUTOMATION ENGINE (7 screens: SCR-037 to SCR-043):
- SCR-037 Workflow Library & Templates (/automation)
- SCR-038 Visual DAG Workflow Builder — nodes, conditions, parallel fan-out, ApprovalStep (/automation/builder/:workflowId?)
- SCR-039 Natural Language Workflow Generator (/automation/create-nl)
- SCR-040 Trigger & Schedule Manager — APScheduler cron & Event Bus triggers (/automation/triggers)
- SCR-041 Workflow Run History & Step Logs (/automation/runs)
- SCR-042 Step Retry & Failure Recovery Inspector (/automation/recovery/:runId)
- SCR-043 Workflow Version Diff Viewer (/automation/versions/:workflowId)

8. DEVELOPER INTELLIGENCE (9 screens: SCR-044 to SCR-052):
- SCR-044 Developer Hub & Repository Overview (/developer)
- SCR-045 Code Review & Diff Analyzer (/developer/diff)
- SCR-046 AI Debugging & Test Runner (/developer/tests)
- SCR-047 Build & CI Log Monitor (/developer/builds)
- SCR-048 Git Branch & PR Workspace (/developer/git)
- SCR-049 Docker Container & Compose Manager (/developer/docker)
- SCR-050 Local API Tester & Request Inspector (/developer/api-tester)
- SCR-051 SQLite & Database Schema Explorer (/developer/database)
- SCR-052 External Dev Tool Adapters Status — Claude Code, Cursor, Codex CLI, Antigravity, VS Code, Git, GitHub, Docker, Postman, Terminal (/developer/adapters)

9. SYSTEM MONITORING (6 screens: SCR-053 to SCR-058):
- SCR-053 Real-Time Resource Telemetry — CPU, RAM, Swap, GPU, Disk, Net (/system)
- SCR-054 Process & Systemd Service Explorer (/system/processes)
- SCR-055 Storage, Swap & Thermal Monitor (/system/storage-thermals)
- SCR-056 Battery & Power Profile View — with Critical-approval power buttons (/system/power)
- SCR-057 Resource History & Anomaly Trends (/system/history)
- SCR-058 Performance Alerts & AI Diagnostics (/system/alerts)

10. PERSONAL MEMORY (6 screens: SCR-059 to SCR-064):
- SCR-059 Memory Explorer — Working, Episodic, Semantic, Procedural tabs (/memory)
- SCR-060 Semantic Search & RAG Inspector — sqlite-vec + FTS5 hybrid scores (/memory/search)
- SCR-061 Knowledge Document Indexer (/memory/documents)
- SCR-062 Memory Editor & Fact Verification (/memory/edit/:memoryId)
- SCR-063 Retention Policies & Sensitive Exclusions (/memory/privacy)
- SCR-064 Data Export, Backup & Restore Manager (/memory/backup)

11. TECHNOLOGY INTELLIGENCE (6 screens: SCR-065 to SCR-070):
- SCR-065 Tech Intel Feed & Daily Tech Briefing (/intelligence)
- SCR-066 GitHub Trending & Open-Source Radar (/intelligence/trending)
- SCR-067 CVE & Cybersecurity Advisory Tracker (/intelligence/security)
- SCR-068 Source & RSS Registry Manager (/intelligence/sources)
- SCR-069 Topic & Stack Filter Hub — 27+ tech domains (/intelligence/topics)
- SCR-070 Bookmarks & Saved Research (/intelligence/bookmarks)

12. PERSONAL PRODUCTIVITY (6 screens: SCR-071 to SCR-076):
- SCR-071 Daily Planner & Calendar Agenda (/productivity/calendar)
- SCR-072 Tasks & Reminders Board (/productivity/tasks)
- SCR-073 Personal Notes & Knowledge Base (/productivity/notes)
- SCR-074 Document & PDF Analyzer (/productivity/documents)
- SCR-075 Email Triage & Draft Approval (/productivity/email)
- SCR-076 Focus Mode & Personal Routines (/productivity/focus)

13. SECURITY & GOVERNANCE (5 screens: SCR-077 to SCR-081):
- SCR-077 Security Posture & Policy Matrix (/security)
- SCR-078 Pending Approvals Queue (/security/approvals)
- SCR-079 Audit Log & Forensic Timeline (/security/audit)
- SCR-080 Sandbox Boundaries & App Allowlist (/security/sandbox)
- SCR-081 Emergency Stop & Incident Lockdown (/security/emergency-stop)

14. SETTINGS & EXTENSIBILITY (5 screens: SCR-082 to SCR-086):
- SCR-082 General, Theme & Performance Preferences (/settings)
- SCR-083 Keyboard Shortcuts & Command Palette (/settings/shortcuts)
- SCR-084 Plugin & MCP Server Manager (/settings/plugins)
- SCR-085 Credentials & OS Keyring Status (/settings/credentials)
- SCR-086 Updates, Diagnostics & About (/settings/about)

15. FLOATING OVERLAYS & NATIVE TRAY (4 views: SCR-087 to SCR-090):
- SCR-087 Floating JARVIS Voice Orb — compact transparent/pill widget with cyan harmonic ring, live waveform, visible mic LED, compact transcript pill, and E-Stop button (window:voice-orb)
- SCR-088 Global Command Palette — Ctrl+K spotlight modal for fuzzy navigation & commands (modal:command-palette)
- SCR-089 System Tray Quick Menu — Ubuntu StatusNotifierItem menu with status, orb toggle, mic mute, offline lock, EMERGENCY STOP (tray:status-notifier)
- SCR-090 Approval Confirmation Modal Overlay — focus-trapped High/Critical dialog showing risk tier, plain-English action summary, code/arg diff preview, Reject (default focus), Approve, and E-Stop (window:approval-hud)
```

## 3. Related Documents

- [SCREEN-INVENTORY.md](SCREEN-INVENTORY.md) | [DESIGN-SYSTEM.md](DESIGN-SYSTEM.md) | [VOICE-OVERLAY.md](VOICE-OVERLAY.md)
