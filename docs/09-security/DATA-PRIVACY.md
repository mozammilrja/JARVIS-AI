# Data Privacy — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Give the user complete transparency and local control over personal memories, voice audio, screen captures, telemetry, and optional cloud AI transmission (`SEC-013`, `SEC-014`).

## 2. Privacy Controls

1. **Offline-Only Privacy Lock:** One-click toggle disables all outbound network calls from AI, Tech Intel, and productivity adapters (`SCR-082`, `SCR-088`).
2. **Cloud Egress Guard (`SEC-005`):** Before sending local files, memories, or screenshots to any cloud LLM, JARVIS scans for sensitive patterns (keys, emails, private paths) and requires explicit user consent.
3. **No Stealth Capture (`SEC-013`, `VOICE-015`):**
   - Continuous wake-word listening is **disabled by default** and requires explicit opt-in (`SCR-023`).
   - Raw microphone audio buffers remain in RAM and are discarded immediately after transcription unless user enables debug clip saving.
   - Screen captures never run silently in the background and respect `approved_applications.is_vision_excluded` (`VISION-010`).
4. **Retention & Instant Wipe:** Users can configure auto-purge TTLs for `screen_captures` (default `7 days`), `memories` (`expires_at`), and `system_metrics_snapshots` (`30 days`), or wipe individual/all items in `SCR-062` / `SCR-063`.

## 3. Related Documents

- [MEMORY-ENGINE.md](../03-ai/MEMORY-ENGINE.md) | [VISION-ENGINE.md](../03-ai/VISION-ENGINE.md) | [BACKUP-RESTORE.md](../06-database/BACKUP-RESTORE.md)
