# Update Strategy — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define how JARVIS AI discovers, verifies, installs, migrates, and if necessary rolls back application updates on Ubuntu 24.04 LTS. Updates must not compromise the local-first privacy model ([ADR-001](../15-decisions/ADR-001-LOCAL-FIRST.md)), the no-root rule (`SEC-001`), or user data integrity (`MEMORY-013`). Every update artifact is signed and verified before use. Database migrations are forward-only with an automatic pre-migration snapshot ([MIGRATION-STRATEGY.md](../06-database/MIGRATION-STRATEGY.md)).

---

## 2. Scope

- **In Scope:**
  - Versioning, release channels, and the signed update manifest.
  - Update discovery that respects Offline Lock and privacy.
  - Install paths per artifact: `.deb` (user-driven `apt`) and `.AppImage` (in-app self-update of a user-owned file).
  - Post-update schema migration, health verification, and rollback of both binary and database.
  - Signing-key custody and rotation.
  - Update policy for models, plugins, and MCP servers.
- **Out of Scope:**
  - Silent or forced background installation (never performed).
  - Delta/binary-diff updates (possible future `zsync` for AppImage).
  - Ollama daemon upgrades (managed by the user/Ollama installer).

---

## 3. Dependencies

| Dependency | Purpose | Reference |
| :--- | :--- | :--- |
| **Release pipeline** | Produces `SHA256SUMS`, `.asc`, updater `.sig`, `latest.json` | [CI-CD.md](CI-CD.md) |
| **Packaging** | `.deb` / `.AppImage` layout and signature contract | [UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md) |
| **Migrations** | Forward-only scripts, `schema_migrations` checksums, `pre-migrate-v{N}.db` snapshots | [MIGRATION-STRATEGY.md](../06-database/MIGRATION-STRATEGY.md) |
| **Backup/Restore** | Snapshot verification and atomic swap | [BACKUP-RESTORE.md](../06-database/BACKUP-RESTORE.md) |
| **UI** | `SCR-086` (Updates, Diagnostics & About), `SCR-082` (update preferences) | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) |
| **Plugins** | `PLUG-002` lifecycle (update with approval) | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) |

---

## 4. Update Architecture & Procedures

### 4.1 Versioning & Channels

- **SemVer** `MAJOR.MINOR.PATCH`. The version is the same across `package.json`, `Cargo.toml`, `tauri.conf.json`, and `pyproject.toml` (enforced in release CI).
- `MAJOR` bumps may include breaking settings or schema changes and always show release notes before install. `PATCH` releases never contain schema migrations, except for emergency data-corruption fixes.
- **Channels:** `stable` (default) and `beta` (opt-in in `SCR-082`). Each channel has its own `latest.json` manifest.

### 4.2 Signed Update Manifest

```json
{
  "version": "1.2.3",
  "channel": "stable",
  "pub_date": "2027-03-01T10:00:00Z",
  "min_supported_from": "1.0.0",
  "schema_version": 14,
  "notes_url": "https://<release-host>/jarvis-ai/v1.2.3/CHANGELOG.md",
  "platforms": {
    "linux-x86_64": {
      "url": "https://<release-host>/jarvis-ai_1.2.3_amd64.AppImage",
      "signature": "<Ed25519 minisign signature (Tauri updater)>",
      "sha256": "<hex>"
    },
    "linux-x86_64-deb": {
      "url": "https://<release-host>/jarvis-ai_1.2.3_amd64.deb",
      "sha256": "<hex>"
    }
  }
}
```

| Layer | Mechanism | Verified By |
| :--- | :--- | :--- |
| **Transport** | HTTPS only, TLS verification on, no redirects to `http:` | Backend `httpx` client |
| **Artifact signature (AppImage)** | Ed25519 signature from `tauri-plugin-updater`. The public key is embedded at build time in `tauri.conf.json` (`plugins.updater.pubkey`). | Tauri updater before replacing the file |
| **Artifact integrity (.deb)** | `SHA256SUMS` + detached GPG `SHA256SUMS.asc` signed by the release key | Backend verifier (`gpgv` with bundled keyring) and user (documented in [INSTALLATION-GUIDE.md](INSTALLATION-GUIDE.md)) |
| **Anti-rollback** | Manifests whose `version` is lower than or equal to the installed version are ignored, unless the user starts a rollback (§4.6) | `UpdateService` |
| **Compatibility** | `min_supported_from` above the installed version → the user is told to step through an intermediate release | `UpdateService` |

### 4.3 Update Discovery & Privacy

- **Default mode: manual.** Checks run only when the user clicks `CheckUpdatesBtn` in `SCR-086`. Users can opt in to an automatic check at most once every `24h`.
- **Offline Lock:** While enabled, no update network request is made, and `SCR-086` shows "Update checks disabled by Offline Lock".
- **Minimal request:** `GET <channel>/latest.json` with no query parameters, cookies, installation ID, or telemetry. The `User-Agent` is the generic `jarvis-ai-updater`.
- **No auto-install.** Discovery only produces a notification and a `SCR-086` card with release notes, size, and whether a migration is involved.

### 4.4 Install Paths

```mermaid
flowchart TD
    Check["User: Check for updates (SCR-086)"] --> Manifest["Fetch latest.json (HTTPS)"]
    Manifest --> Newer{"Newer version & compatible?"}
    Newer -->|"No"| Done["Up to date"]
    Newer -->|"Yes"| Kind{"Install type?"}
    Kind -->|".deb (/usr/bin/jarvis-ai)"| DebDl["Download .deb to ~/.cache/jarvis-ai/updates/ + verify SHA256 + GPG"]
    DebDl --> DebUser["Show command: sudo apt install ./jarvis-ai_X_amd64.deb (user runs it; JARVIS never calls sudo)"]
    Kind -->|".AppImage (user-owned)"| AppDl["Download + verify Ed25519 signature + SHA256"]
    AppDl --> Approve["User confirms install"]
    Approve --> Swap["Keep current as jarvis-ai.AppImage.prev; atomic rename new file into place"]
    DebUser & Swap --> Restart["Prompt restart (graceful sidecar stop + WAL checkpoint)"]
    Restart --> Migrate["First start: MigrationRunner (pre-migrate snapshot)"]
    Migrate --> Health{"/api/v1/ready healthy within 60s?"}
    Health -->|"Yes"| Commit["Mark update committed; prune older .prev after 7 days"]
    Health -->|"No"| Rollback["Offer rollback (§4.6)"]
```

- **`.deb` (system-installed, root-owned files):** JARVIS cannot and must not modify `/usr` (`SEC-001`). It downloads and verifies the package, then shows the exact `sudo apt install ./…deb` command, or opens the file in GNOME Software for a polkit-authenticated install. The previous `.deb` stays cached in `~/.cache/jarvis-ai/updates/` for rollback.
- **`.AppImage` (user-owned):** The in-app updater replaces the file in place after signature verification. It refuses to update if the AppImage path is not owned by the current user or sits in a world-writable directory.
- **Running instance:** Package replacement never kills the running app. `postinst` does not restart user services ([SYSTEMD-INTEGRATION.md](SYSTEMD-INTEGRATION.md)). The UI shows a "Restart to finish update" banner.

### 4.5 Post-Update Migration & Verification

1. On startup the new binary compares `schema_migrations` with its bundled migrations ([MIGRATION-STRATEGY.md](../06-database/MIGRATION-STRATEGY.md)).
2. If migrations are pending, `MigrationRunner` writes `~/.local/share/jarvis-ai/backups/pre-migrate-v{N}.db` via `sqlite3.Connection.backup()` and verifies the snapshot's SHA-256. It then applies the migrations transactionally.
3. **Downgrade guard:** If the database `schema_version` is higher than the binary supports (for example, after a manual downgrade), the binary refuses to open the DB read-write and shows the restore options in `SCR-086` instead of corrupting data.
4. Health gate: `GET /api/v1/ready` must report DB, `sqlite-vec` (`vec0` loaded), and event-loop health within `60s`. Optional subsystems (Ollama, portals) may be degraded without failing the gate.

### 4.6 Rollback Procedure

| Scenario | Binary Rollback | Data Rollback |
| :--- | :--- | :--- |
| AppImage update fails health gate | Automatic offer: rename `.prev` back into place | Restore `pre-migrate-v{N}.db` (atomic swap, current DB preserved as `failed-v{N+1}.db`) |
| `.deb` update fails health gate | User runs `sudo apt install ./jarvis-ai_<prev>_amd64.deb` (command shown, file cached) | Same snapshot restore, initiated from the older binary's startup diagnostics |
| Migration error mid-transaction | Not needed | Transaction rolls back. Snapshot restore is offered automatically ([MIGRATION-STRATEGY.md](../06-database/MIGRATION-STRATEGY.md) §3). |
| User wants an older version later | Explicit "Install previous version" in `SCR-086` (bypasses anti-rollback, requires confirmation) | Only snapshots whose `schema_version` the target binary supports are offered |

Any data written after the update and before a rollback stays in `failed-v{N+1}.db` and can be exported through [BACKUP-RESTORE.md](../06-database/BACKUP-RESTORE.md). JARVIS never discards it silently.

### 4.7 Models, Plugins & MCP Servers

- **Ollama models:** Never auto-pulled or auto-updated (bandwidth, disk, and behavior drift). `SCR-004`/`SCR-013` show available tags, and the user pulls them explicitly.
- **Bundled-on-demand weights** (Whisper, Piper/Kokoro, RapidOCR): Downloaded against a SHA-256 manifest shipped in each app release. A new app version may reference new weights, which are downloaded only on next use with user consent.
- **Plugins/MCP (`PLUG-002`):** Updates require `POL-13` approval. If the update changes the permission manifest, the user sees a permission diff before approving.

---

## 5. Security & Performance Notes

- **Key custody:** The Ed25519 updater key and GPG release key are held only in the protected CI `release` environment ([CI-CD.md](CI-CD.md) §5), with offline backups held by maintainers.
- **Key rotation:** The new public key is shipped in a release signed by the old key. Both keys are accepted for one minor version, then the old key is removed. A compromised key triggers an out-of-band advisory and a release signed with the new key, which users verify manually.
- **No root (`SEC-001`):** The updater process never calls `sudo`, `pkexec`, or `dpkg`. Elevation happens only through the user's own `apt` or GNOME Software action.
- **Audit (`SEC-012`):** Update checks (when enabled), downloads, verification results, installs, migrations, and rollbacks are appended to `audit_logs` with the version and artifact hash.
- **Performance:** Downloads stream to disk with resume (`Range`) support. Verification is incremental hashing. Nothing blocks the UI thread, and cold start is unaffected because no check runs at startup by default (`PERF-001`).

---

## 6. Edge Cases

| Edge Case | Handling |
| :--- | :--- |
| **Signature verification fails** | Download deleted, security alert in `SCR-086`, `audit_logs` outcome `denied`. Never installed. |
| **Disk full during download or snapshot** | Abort before swap. Require `≥ 2×` DB size + artifact size free space before starting. |
| **Machine permanently offline** | Manual sneakernet: user verifies `SHA256SUMS.asc` with `gpg --verify` and installs the `.deb` as in [INSTALLATION-GUIDE.md](INSTALLATION-GUIDE.md) |
| **Update applied while workflows are running** | The restart prompt waits until the user confirms. Running workflows checkpoint before shutdown ([FAILURE-RECOVERY.md](../10-automation/FAILURE-RECOVERY.md)). |
| **AppImage on read-only or `noexec` mount** | Self-update is disabled and the user is given the manual download path |
| **Skipped many versions** | Migrations apply sequentially from the current version. `min_supported_from` enforces intermediate hops only when a migration chain is broken. |

---

## 7. Related Documents

- [CI-CD.md](CI-CD.md) | [UBUNTU-PACKAGING.md](UBUNTU-PACKAGING.md) | [INSTALLATION-GUIDE.md](INSTALLATION-GUIDE.md) | [SYSTEMD-INTEGRATION.md](SYSTEMD-INTEGRATION.md) | [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- [MIGRATION-STRATEGY.md](../06-database/MIGRATION-STRATEGY.md) | [BACKUP-RESTORE.md](../06-database/BACKUP-RESTORE.md) | [SECRET-MANAGEMENT.md](../09-security/SECRET-MANAGEMENT.md) | [AUDIT-LOGGING.md](../09-security/AUDIT-LOGGING.md)
