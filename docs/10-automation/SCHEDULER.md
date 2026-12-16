# Scheduler Architecture — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify how **APScheduler** manages recurring cron/interval jobs for user workflows, Technology Intelligence polling, morning briefings, memory TTL pruning, and scheduled backups (`AUTO-003`, `NEWS-001`, `MEMORY-012`).

## 2. APScheduler Integration

- Runs inside the FastAPI AsyncIO lifespan (`AsyncIOScheduler`) backed by SQLite `scheduled_jobs` metadata.
- **Misfire Grace Policy:** `misfire_grace_time = 300s` for briefings/sync; `coalesce = True` so a laptop waking from overnight sleep runs missed periodic syncs once rather than firing a backlog storm (`PERF-003`).
- **Offline Awareness:** Network-dependent jobs (`intel_sync`) check `Offline Lock` and network reachability before issuing outbound HTTP requests.

## 3. System Scheduled Jobs (Seeded)

| Job Type | Default Cadence | Purpose |
| :--- | :--- | :--- |
| `intel_sync` | Every `60m` (jittered) | Poll enabled RSS/GitHub/CVE sources honoring ETags |
| `briefing` | Daily `08:30` local | Compile Tech + Personal Daily Briefing (`SCR-008`) |
| `retention_cleanup` | Daily `03:00` local | Purge expired `memories`, `screen_captures`, `system_metrics_snapshots` |
| `backup` | Optional Weekly | Automated SQLite online snapshot (`BACKUP-RESTORE.md`) |

## 4. Related Documents

- [AUTOMATION-ENGINE.md](AUTOMATION-ENGINE.md) | [TRIGGER-CATALOG.md](TRIGGER-CATALOG.md) | [DATA-DICTIONARY.md](../06-database/DATA-DICTIONARY.md)
