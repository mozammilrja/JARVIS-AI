# Feature Matrix — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Provide a consolidated capability matrix mapping every product feature across offline availability, cloud dependency, permission risk tier, and target release phase.

## 2. Cross-Module Feature Matrix

| Module | Feature | Offline Capable | Cloud Optional | Default Risk Tier | Phase |
| :--- | :--- | :---: | :---: | :--- | :---: |
| **AI Engine** | Local Chat & Streaming (Ollama) | Yes | Yes (OpenAI/Anthropic/Gemini) | Low | Phase 2 |
| **AI Engine** | Structured Tool Calling | Yes | Yes | Tiered per tool | Phase 2 |
| **AI Engine** | Multilingual & Personality Presets | Yes | Yes | Low | Phase 2 |
| **Voice** | Hey JARVIS Wake Word + Silero VAD | Yes | No (local only) | Low (opt-in) | Phase 3 |
| **Voice** | Faster Whisper STT (EN/HI/Hinglish) | Yes | No (local primary) | Low | Phase 3 |
| **Voice** | Piper / Kokoro TTS + Barge-In | Yes | No (local primary) | Low | Phase 3 |
| **Desktop** | App Launch/Close (Approved Registry) | Yes | No | Medium | Phase 4 |
| **Desktop** | Volume / Brightness / Notifications | Yes | No | Low | Phase 4 |
| **Desktop** | File Search / Organization (Scoped) | Yes | No | Low (read) / High (delete) | Phase 4 |
| **Desktop** | Power Actions (Reboot/Shutdown/Lock) | Yes | No | Critical (Approval) | Phase 4 |
| **Vision** | Portal Screenshot + Local OCR + Vision QA | Yes | Optional Vision LLM | Medium (Consent) | Phase 6 |
| **Vision** | Permissioned GUI Automation | Yes | No | High (Per-step Approval) | Phase 6 |
| **Memory** | 4-Tier Memory + RAG (`sqlite-vec`) | Yes | Optional Cloud Embed | Low / Medium | Phase 5 |
| **Memory** | Export / Backup / Restore / Purge | Yes | No | Medium / High (Purge) | Phase 5 |
| **Developer** | Repo Analysis, Git Diff/Status, Tests | Yes | Optional Cloud Coding LLM | Low (read) / High (write/exec) | Phase 7 |
| **Developer** | Docker Management & Dev Tool Adapters | Yes | Optional GitHub API | Medium / High | Phase 7 |
| **System** | Telemetry (`psutil`/GPU/Thermals/Alerts) | Yes | No | Low | Phase 4 |
| **Automation** | Visual DAG + NL Workflows + Scheduler | Yes | Dependent on step | Tiered per step | Phase 8 |
| **Intelligence** | RSS/API Tech Intel + CVE + Briefings | Cached Offline | Internet Required for Sync | Low (Untrusted data) | Phase 9 |
| **Productivity** | Tasks, Notes, PDF Q&A, Focus Mode | Yes | Optional CalDAV/IMAP | Low / High (Send Email) | Phase 9 |
| **Plugins/MCP** | Local Plugin Registry & MCP Client | Yes (local stdio) | Optional remote MCP | High (Install Approval) | Phase 7–8 |

## 3. Related Documents

- [PRODUCT-SCOPE.md](PRODUCT-SCOPE.md) | [FUNCTIONAL-REQUIREMENTS.md](FUNCTIONAL-REQUIREMENTS.md) | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md)
