# Application Management — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify `.desktop` application discovery, allowlist registry management (`approved_applications`), safe application launching and graceful termination, and sensitive vision-exclusion tagging on Ubuntu 24.04 LTS (`DESKTOP-001`, `DESKTOP-009`, `VISION-010`, `SEC-003`, `POL-05`).

---

## 2. Scope

### In Scope
- Scanning standard XDG `.desktop` entry directories (`/usr/share/applications`, `/usr/local/share/applications`, `~/.local/share/applications`, `/var/lib/snapd/desktop/applications`, `/var/lib/flatpak/exports/share/applications`, `~/.local/share/flatpak/exports/share/applications`) (`DESKTOP-009`).
- Populating and syncing the SQLite `approved_applications` table with default-deny posture for newly discovered unreviewed apps (or explicit onboarding opt-in on `SCR-003`).
- Launching and gracefully closing applications strictly present in `approved_applications` with `is_allowed = 1` (`DESKTOP-001`, `POL-05`).
- Managing `is_vision_excluded` flags on sensitive applications (password managers, banking browsers, crypto wallets) (`VISION-010`, `SCR-030`).

### Out of Scope
- Executing arbitrary binaries, shell scripts, or user-supplied command strings outside `approved_applications` (`SEC-003`, `POL-04`).
- Installing, removing, or upgrading Ubuntu APT/Snap/Flatpak packages autonomously.
- Force-killing (`SIGKILL`) critical system daemons or non-approved processes (`SYSTEM-008` handles scoped service remediation separately).

---

## 3. Dependencies

| Dependency | Contract / Table / API | Reference |
| :--- | :--- | :--- |
| **Database Schema** | `approved_applications` (`id`, `desktop_id`, `display_name`, `exec_path`, `is_allowed`, `is_vision_excluded`, `discovered_at`, `updated_at`), `audit_logs` | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) |
| **REST Endpoints** | `GET /api/v1/desktop/apps`, `PATCH /api/v1/desktop/apps/{app_id}` | [REST-API-SPECIFICATION.md](../07-api/REST-API-SPECIFICATION.md) |
| **UI Screens** | `SCR-003` (Onboarding Allowlist), `SCR-030` (Vision Exclusions), `SCR-080` (Sandbox App Allowlist), `SCR-088` (Command Palette) | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) |
| **Security Rules** | `SEC-003` (Allowlisted executables, `shell=False`), `POL-05` (Medium), `VISION-010` | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) |

---

## 4. Component Responsibilities

### 4.1 `DesktopEntryScanner` (`apps/backend/src/jarvis/desktop/apps/scanner.py`)
- Parses `*.desktop` INI files following the FreeDesktop Desktop Entry Specification (`[Desktop Entry]` group).
- Filters out entries where `Type != Application`, `NoDisplay=true`, `Hidden=true`, or `TryExec` binary does not exist on `PATH`.
- Extracts `desktop_id` (filename e.g., `org.gnome.Terminal.desktop`), `display_name` (`Name`), `exec_path` (resolved binary path + safe stripped field codes `%u`, `%U`, `%f`, `%F`, `%i`, `%c`, `%k`), and `StartupWMClass` / categories.
- **Security Sanitization on Parse:** Rejects `.desktop` entries containing shell metacharacters (`;`, `&&`, `|`, `` ` ``, `$(`) inside `Exec=` unless cleanly parsed by `shlex.split` into an allowlisted executable and static flags (or routes via `gio launch <desktop_file>` with validated path inside XDG app dirs).

### 4.2 `AppRegistryService` (`apps/backend/src/jarvis/desktop/apps/registry.py`)
- **Discovery Sync (`DESKTOP-009`):** Upserts discovered entries into `approved_applications`:
  - Preserves existing user choices (`is_allowed`, `is_vision_excluded`).
  - Newly discovered apps default to `is_allowed = 0` after onboarding so an unreviewed binary dropped into `~/.local/share/applications` can **never** be launched automatically without user review in `SCR-080` (`SEC-003`).
  - Pre-seeds `is_vision_excluded = 1` automatically for known sensitive app patterns (`keepassxc`, `1password`, `bitwarden`, `enpass`, `seahorse`, `gnupg`, `electrum`).
- **API Operations:**
  - `GET /api/v1/desktop/apps` supports filtering (`?allowed_only=true`, `?search=...`).
  - `PATCH /api/v1/desktop/apps/{app_id}` toggles `is_allowed` or `is_vision_excluded`, writing an immutable record to `audit_logs` (`POL-14` / `SCR-080`).

### 4.3 `AppLauncherService` (`apps/backend/src/jarvis/desktop/apps/launcher.py`)
- **`launch_app(app_id, optional_approved_file_arg)` (`DESKTOP-001`, `POL-05`):**
  1. Verifies `EmergencyStopCoordinator` is not locked (`ERR_SEC_EMERGENCY_STOP_ACTIVE`).
  2. Looks up `app_id` in `approved_applications` and asserts `is_allowed == 1`; otherwise raises `ERR_SEC_POLICY_DENIED` (`403`) and logs attempt to `audit_logs`.
  3. If an optional file argument is passed (e.g., open project in VS Code), validates it via `PathGuard.resolve_and_verify(..., mode="read")` (`SEC-004`).
  4. Launches via `/usr/bin/gio launch <verified_desktop_file>` or `asyncio.create_subprocess_exec(resolved_exec, *safe_args, shell=False, start_new_session=True)` with scrubbed safe environment variables (`PATH`, `HOME`, `LANG`, `DISPLAY`, `WAYLAND_DISPLAY`, `XDG_RUNTIME_DIR`, `DBUS_SESSION_BUS_ADDRESS`).
- **`close_app(app_id, force=False)` (`DESKTOP-001`):**
  1. Verifies `app_id` is in `approved_applications` with `is_allowed == 1` (preventing arbitrary termination of security tools or system services).
  2. Attempts graceful close first: on X11 sends `_NET_CLOSE_WINDOW` to matching `WM_CLASS`/`_NET_WM_PID` windows; otherwise sends `SIGTERM` strictly to user-owned processes (`uid == os.getuid()`) whose resolved `/proc/<pid>/exe` or `.desktop` launch group matches `approved_applications.exec_path`.
  3. Never sends `SIGKILL` automatically unless `force=True` is explicitly approved by the user (`High` approval via `ApprovalEngine`).

---

## 5. Data Flow

```mermaid
flowchart LR
    XDG["XDG .desktop Dirs<br/>(/usr/share, ~/.local, snap, flatpak)"] -->|"DesktopEntryScanner"| Sync["AppRegistryService.sync()"]
    Sync -->|"New Apps: is_allowed=0<br/>Sensitive Apps: is_vision_excluded=1"| DB[("SQLite: approved_applications")]
    User["User (SCR-003 / SCR-080)"] -->|"PATCH /api/v1/desktop/apps/{id}"| DB
    Agent["Agent / Command Palette (SCR-088)"] -->|"desktop.launch_app(app_id)"| Check{"is_allowed == 1?"}
    Check -->|"No / Missing"| Deny["ERR_SEC_POLICY_DENIED (403) + AuditLog"]
    Check -->|"Yes"| Spawn["create_subprocess_exec (shell=False)"]
    Spawn --> Audit["audit_logs (POL-05)"]
```

---

## 6. Error Handling

- **`ERR_SEC_POLICY_DENIED` (`403`, non-recoverable):** Target app is not in `approved_applications` or has `is_allowed = 0`. Returns actionable message telling the user where to allow it (`SCR-080`).
- **`ERR_RES_NOT_FOUND` (`404`, recoverable):** `app_id` / `desktop_id` does not exist in `approved_applications`, or the underlying `.desktop` file / executable was uninstalled since last scan.
- **`ERR_SEC_PATH_OUTSIDE_ROOT` (`403`, recoverable):** Optional file argument passed to `launch_app` fails `PathGuard` check.
- **`ERR_RES_TIMEOUT` (`408`, recoverable):** Graceful close (`SIGTERM` / `_NET_CLOSE_WINDOW`) did not terminate the process within `10s` (returns status `"still_running"` instead of silently `SIGKILL`-ing unsaved work).

---

## 7. Security & Performance Considerations

### Security
- **Default-Deny for Unreviewed Apps (`SEC-003`):** Even if malware or an untrusted script drops `evil.desktop` into `~/.local/share/applications/`, `is_allowed = 0` prevents JARVIS from launching it until a human explicitly enables it in `SCR-080`.
- **No Arbitrary Arguments Injection:** `launch_app` never accepts raw CLI flag overrides from LLM output; only typed `file_path` arguments validated by `PathGuard` (when the `.desktop` entry accepts `%f`/`%u`) are permitted.
- **UID Isolation on Close:** `close_app` verifies `proc.uids().real == os.getuid()` and matches exact resolved executable path before signaling `SIGTERM`, guaranteeing JARVIS cannot kill another user's or root's process (`SEC-001`).

### Performance
- **Cached Startup Scan (`PERF-001`):** `.desktop` directory scanning runs asynchronously after FastAPI readiness or on explicit user refresh (`RescanDesktopAppsBtn` in `SCR-080`), never blocking cold startup (`< 3.0s`).
- **Incremental Hash/Mtime Check:** Directory mtime checking avoids re-parsing all system `.desktop` files when nothing changed (`< 10 ms` check).

---

## 8. Edge Cases

1. **Snap & Flatpak `.desktop` Wrappers:** Snap (`env BAMF_DESKTOP_FILE_HINT=... /snap/bin/...`) and Flatpak (`/usr/bin/flatpak run --branch=stable ...`) `.desktop` `Exec=` lines include wrapper binaries (`env`, `flatpak`). `DesktopEntryScanner` validates wrapper allowlists (`env` with safe vars only, `/usr/bin/flatpak run <app_id>`) or invokes `/usr/bin/gio launch <verified_desktop_file>` directly so Snap/Flatpak apps launch reliably.
2. **Duplicate `.desktop` IDs Across Precedence Tiers:** User overrides in `~/.local/share/applications/foo.desktop` override `/usr/share/applications/foo.desktop` per FreeDesktop spec; scanner preserves XDG directory precedence (`$XDG_DATA_HOME` > `$XDG_DATA_DIRS`).
3. **Apps with Unsaved Documents on Close:** Sending `_NET_CLOSE_WINDOW` or `SIGTERM` allows GUI apps (VS Code, LibreOffice) to prompt `"Save changes?"` rather than losing user work. JARVIS reports `"close_requested"` accurately if the window stays open waiting for user save.
4. **Deleted App Cleanup:** If a user uninstalls an app (`apt remove`), the next sync marks stale entries unavailable or removes missing entries while keeping an audit record if it was previously excluded.

---

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-DESKTOP-01` (allowlisted launch succeeds; unapproved binary blocked and audited) and `AC-VISION-01` (`is_vision_excluded` enforcement) in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **Test Strategy (`TEST-001`, `TEST-002`, `TEST-004`):**
  - Unit tests parse synthetic `.desktop` fixtures (standard, Flatpak, Snap, malicious `Exec=bash -c ...` injection attempts) verifying malicious entries are rejected.
  - Security tests (`TEST-004`) assert attempting `desktop.launch_app` with `is_allowed=0` or an unapproved binary path returns `ERR_SEC_POLICY_DENIED` and writes an `audit_logs` record.

---

## 10. Related Documents

- [COMPUTER-CONTROL.md](COMPUTER-CONTROL.md) | [LINUX-INTEGRATION.md](LINUX-INTEGRATION.md) | [FILE-MANAGEMENT.md](FILE-MANAGEMENT.md) | [CROSS-PLATFORM-STRATEGY.md](CROSS-PLATFORM-STRATEGY.md)
- [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md) | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md)
