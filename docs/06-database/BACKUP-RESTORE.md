# Backup and Restore — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define safe, offline-capable local backup, JSON/Markdown export, and integrity-verified restore workflows (`MEMORY-013`).

## 2. Backup Modes

1. **Full Snapshot Backup (`.tar.zst` / `.zip`):**
   - Uses SQLite's online backup API (`conn.backup()`) to capture a consistent snapshot even while WAL writes occur.
   - Packages `jarvis.db`, optional attachments/notes folder, and `manifest.json` (app version, schema version, SHA-256 checksums).
   - Optional user-passphrase encryption (`age` or AES-256-GCM derived via Argon2id) when exporting to removable/cloud drives.
2. **Human-Readable Export (`MEMORY-013`):**
   - Exports conversations, memories, notes, and tasks into portable JSON + Markdown bundles via `SCR-064`.

## 3. Restore Verification Flow

1. User selects backup archive in `SCR-064`.
2. Backend verifies archive SHA-256 checksums and schema compatibility (`schema_migrations`).
3. Creates a safety backup of the current live database before swapping files atomically.
4. Note: API keys in the OS keyring (`libsecret`) are NOT exported in plaintext backups; user is notified which provider keys must be re-entered on a new machine (`SEC-006`).

## 4. Related Documents

- [DATABASE-ARCHITECTURE.md](DATABASE-ARCHITECTURE.md) | [MIGRATION-STRATEGY.md](MIGRATION-STRATEGY.md) | [DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md)
