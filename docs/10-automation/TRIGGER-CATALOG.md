# Trigger Catalog — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Catalog all supported scheduled, event-based, and manual workflow trigger types (`AUTO-003`, `AUTO-004`).

## 2. Supported Trigger Types

| Trigger Type | Source | Configuration Fields | Safeguards |
| :--- | :--- | :--- | :--- |
| `manual` | UI (`SCR-037`), Chat, Palette | Optional input JSON | Idempotency key support |
| `cron` | `APScheduler` | Standard 5-field cron + timezone | `coalesce=True`, max concurrency |
| `interval` | `APScheduler` | `seconds >= 60` | Prevents <1m tight loops |
| `event_bus` | Internal `EventBus` | `topic` (`system.alert.triggered`, `intel.sync.completed`, etc.) + filter expression | Cooldown debounce (`min_interval_sec >= 30`) |
| `file_watch` | Scoped `watchfiles` observer | `workspace_id` + glob pattern + debounce `1000ms` | Restricted strictly to `dev_workspaces` (`SEC-004`) |

## 3. Related Documents

- [EVENT-CATALOG.md](../07-api/EVENT-CATALOG.md) | [SCHEDULER.md](SCHEDULER.md) | [AUTOMATION-ENGINE.md](AUTOMATION-ENGINE.md)
