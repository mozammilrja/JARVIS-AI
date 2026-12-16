# Daily Briefing Specification — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define compilation, personalization, TTS delivery, and offline behavior for both **Daily Technology Briefings (`NEWS-007`)** and **Daily Personal Briefings (`PROD-006`)** rendered in `SCR-008` and `SCR-065`.

## 2. Briefing Structure

1. **System & Workspace Pulse:** Disk/battery/container anomalies from `system_alerts` + overnight workflow run outcomes.
2. **Personal Agenda & Tasks:** Today's meetings (`PROD-001`), due/overdue tasks (`PROD-003`), and active project notes.
3. **Top Tech & Security Intelligence:**
   - High/Critical CVEs matching local `dev_workspaces` dependencies (`DEV-007`, `NEWS-008`).
   - Top 5 ranked AI/LLM/Engineering releases (`NEWS-004`, `NEWS-005`) with mandatory source attribution links (`NEWS-010`).
   - Top 3 trending open-source repositories matching user stack.

## 3. Generation & Voice Playback

- Compiled locally using configured Ollama model (or cached raw digest if no LLM loaded) and persisted in `intel_briefings`.
- Users can click `"Speak Briefing"` in `SCR-008` to stream a concise 60–90 second audio summary via Piper/Kokoro TTS (`VOICE-006`).

## 4. Related Documents

- [DASHBOARD-SPECIFICATION.md](../08-ui-ux/DASHBOARD-SPECIFICATION.md) | [RECOMMENDATION-ENGINE.md](RECOMMENDATION-ENGINE.md) | [SCHEDULER.md](../10-automation/SCHEDULER.md)
