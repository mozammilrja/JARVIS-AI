# File Management — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify the root-jailed file search, inspection, organization, archiving, and deletion subsystem (`apps/backend/src/jarvis/desktop/files/`) used by `file_agent` and other agents on Ubuntu 24.04 LTS (`DESKTOP-008`, `SEC-004`, `SEC-005`, `POL-02`, `POL-03`, `POL-07`). Every filesystem path passes through `PathGuard` before use. Paths are canonicalized with `realpath`. Traversal and symlink escapes are rejected. Deletion goes to the FreeDesktop Trash by default, and permanent removal is a separate, explicitly approved operation.

---

## 2. Scope

### In Scope
- Approved filesystem root registry (code roots in `dev_workspaces`, user folders in `app_settings`), configured only by the user in `SCR-006` and `SCR-080`.
- `PathGuard.resolve_and_verify(target_path, mode)`: canonicalization, traversal rejection, symlink and hard-link checks, blocked-directory enforcement, and TOCTOU-safe file descriptor handling (`SEC-004`, `THR-02`).
- Typed file tools: `file.search`, `file.read_metadata`, `file.move_rename`, `file.archive`, `file.delete` (as scoped in [AGENT-REGISTRY.md](../03-ai/AGENT-REGISTRY.md)).
- FreeDesktop Trash semantics (trash vs. permanent delete), bulk-operation escalation, and Emergency Stop preemption (`SEC-011`).
- User tags through the `user.xdg.tags` extended attribute (`DESKTOP-008` "tag").

### Out of Scope
- File content indexing and semantic search (owned by [RAG-ARCHITECTURE.md](../03-ai/RAG-ARCHITECTURE.md) and [MEMORY-ENGINE.md](../03-ai/MEMORY-ENGINE.md), `MEMORY-008`).
- Code patching inside workspaces (`dev.write_patch`, `POL-06`, see [DEVELOPER-AGENT.md](../05-developer/DEVELOPER-AGENT.md)).
- Any access outside approved roots (`POL-03` hard `Deny`), privilege elevation, or ownership/permission changes (`chmod`/`chown`) on files the user does not own (`SEC-001`).
- Extracting untrusted archives. This is deferred. If added later, it must apply the zip-slip rules in §7.

---

## 3. Dependencies

| Dependency | Purpose / Contract | Reference |
| :--- | :--- | :--- |
| **Functional Requirements** | `DESKTOP-008` (search/organize within approved roots), `MEMORY-012` (sensitive exclusions) | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) |
| **Security Requirements** | `SEC-002`, `SEC-004`, `SEC-005`, `SEC-009`, `SEC-011`, `SEC-012`, `SEC-015` | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) |
| **Policies** | `POL-02` (read in scope), `POL-03` (outside roots `Deny`), `POL-07` (delete `Require approval`), `POL-14` (root changes) | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) |
| **Sandbox Layer 3** | `PathGuard` root jail and symlink guard | [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md) |
| **Database Entities** | `dev_workspaces`, `app_settings`, `approval_requests`, `audit_logs` | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) |
| **UI Screens** | `SCR-006` (Workspace Roots), `SCR-080` (Sandbox Boundaries), `SCR-078` / `SCR-090` (Approvals), `SCR-055` (disk cleanup entry point) | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) |
| **Threat Model** | `THR-02` path traversal / symlink escape, verified by `TC-SEC-02` | [THREAT-MODEL.md](../09-security/THREAT-MODEL.md) |

---

## 4. Component Responsibilities

### 4.1 `ApprovedRootRegistry` (`apps/backend/src/jarvis/desktop/files/roots.py`)
- **Sources:** (1) `dev_workspaces.root_path` where `is_approved = 1` (code roots); (2) `app_settings` key `security.approved_fs_roots` (category `security`). The second is a JSON array of `{declared_path, canonical_path, mode: "read" | "read_write", added_at}` for general folders such as `~/Documents` or `~/Downloads`.
- **Registration:** Only a human action in `SCR-006` / `SCR-080` can add or revoke roots. These changes are audited under `POL-14`. Agents have **no** tool that mutates roots.
- **Canonical snapshot:** At registration and at each backend startup, every root is resolved with `os.path.realpath(strict=True)`. If a root's canonical target changes (for example, `~/Documents` re-pointed to another disk), the root is suspended until the user re-confirms it in `SCR-080`.
- **Root validity rules:** A root may not be `/`, `$HOME` itself, or any blocked directory (§4.2 step 5), and it may not be an ancestor of one. Nested roots are merged with the most restrictive mode winning.

### 4.2 `PathGuard.resolve_and_verify(target_path, mode)` (`apps/backend/src/jarvis/security/path_guard.py`)

`mode ∈ {"list", "read", "write", "delete"}`. The checks run in this order, and the first failure aborts:

| Step | Check | Failure |
| :---: | :--- | :--- |
| 1 | **Input sanity:** UTF-8 `str`, `≤ 4096` bytes, no NUL (`\x00`), no ASCII control characters. No `$VAR` or glob expansion. A leading `~` is expanded only to the current user's `$HOME`. | `ERR_VAL_INVALID_INPUT` |
| 2 | **Lexical traversal rejection:** Split on `/` and reject any `..` component, even if it would resolve back inside a root. Relative paths are only accepted together with an explicit `root_id` and are joined to that root, never to the process CWD. | `ERR_SEC_PATH_OUTSIDE_ROOT` |
| 3 | **Canonicalization:** Existing targets use `os.path.realpath(path, strict=True)`. New write targets use `realpath(parent, strict=True)` plus a validated basename (no `/`, not `.`/`..`, `≤ 255` bytes). | `ERR_RES_NOT_FOUND` |
| 4 | **Containment:** `os.path.commonpath([canonical, root.canonical_path]) == root.canonical_path` for some approved root whose `mode` permits the operation. Plain string prefix matching (`startswith`) is forbidden because `/home/u/proj-evil` starts with `/home/u/proj`. | `ERR_SEC_PATH_OUTSIDE_ROOT` (`POL-03`) |
| 5 | **Blocklist (always wins over roots):** `~/.ssh`, `~/.gnupg`, `~/.aws`, `~/.kube`, `~/.docker/config.json`, `~/.local/share/keyrings`, `~/.config/jarvis-ai/secrets`, `~/.local/share/jarvis-ai` (JARVIS's own DB and backups), `~/.mozilla`, `~/.config/google-chrome`, `~/.config/chromium`, `/etc`, `/root`, `/boot`, `/proc`, `/sys`, `/dev`, `/run`. | `ERR_SEC_POLICY_DENIED` |
| 6 | **Symlink policy:** `realpath` resolves every intermediate link, so a link that escapes is caught by step 4. In addition, for `write`/`delete` the final component is `lstat`-ed. A symlink target is **never** followed for delete or overwrite: the link itself is trashed or unlinked. | `ERR_SEC_PATH_OUTSIDE_ROOT` |
| 7 | **File-type and link-count checks:** Device nodes, FIFOs, and sockets are rejected (opening a FIFO can block forever). For `write`/`delete`, regular files with `st_nlink > 1` are rejected, because a hard link can alias a file outside the root. | `ERR_SEC_POLICY_DENIED` |
| 8 | **TOCTOU-safe handle:** Return a `VerifiedPath` holding a directory fd opened with `O_PATH | O_DIRECTORY | O_NOFOLLOW` plus `(st_dev, st_ino)`. Mutations use `*at()` calls (`dir_fd=` in Python) relative to that fd. Before acting, `os.fstat` must still match the recorded `(st_dev, st_ino)`. On Linux ≥ 5.6 (Ubuntu 24.04 ships 6.8), `openat2(RESOLVE_BENEATH \| RESOLVE_NO_MAGICLINKS)` is used through a small `ctypes` shim, with a per-component `O_NOFOLLOW` walk as the fallback. | `ERR_SEC_PATH_OUTSIDE_ROOT` |

```python
# Illustrative contract (not implementation)
class VerifiedPath(NamedTuple):
    root_id: str
    canonical: str          # realpath result, for display and audit only
    parent_fd: int          # O_PATH | O_DIRECTORY | O_NOFOLLOW
    name: str               # final component, used with *at() syscalls
    dev_ino: tuple[int, int]
    mode: Literal["list", "read", "write", "delete"]
```

### 4.3 `FileToolSet` (`ToolRegistry` bindings)

| Tool | Requirement | Risk Tier | Policy | Guardrails |
| :--- | :--- | :---: | :---: | :--- |
| `file.search` | `DESKTOP-008` | Low | `POL-02` | Name/glob/extension/size/mtime filters. Uses `os.scandir`, `followlinks=False`, and does not cross into other filesystems (`st_dev`) by default. Max depth `12`, max `1000` results, `30s` timeout (`SEC-009`). |
| `file.read_metadata` | `DESKTOP-008` | Low | `POL-02` | `stat`, MIME type (`python-magic`/`gio info`), `user.xdg.tags`, and content preview capped at `64 KB` for text only. Blocked-pattern files (`.env`, `id_*`, `*.pem`) return metadata without content (`MEMORY-012`). |
| `file.move_rename` | `DESKTOP-008` | Medium | `Allow within approved scope` | Both source and destination are verified. No-clobber via `renameat2(RENAME_NOREPLACE)`. Cross-device moves use copy → `fsync` → SHA-256 verify → unlink source. |
| `file.archive` | `DESKTOP-008` | Medium | `Allow within approved scope` | Builds `.tar.zst`/`.zip` with Python `tarfile`/`zipfile` (no shell). Symlinks are stored as links and never dereferenced. Output must be inside an approved root. Input capped at `5 GB` by default. |
| `file.delete` | `DESKTOP-008` | High → Critical | `POL-07` | Moves to Trash by default (§4.4). Escalates to `Critical` for bulk or recursive scope or `permanent=True`. |

`user.xdg.tags` tagging runs through `file.move_rename`'s metadata branch (`set_tags`) at `Medium` tier. See §10 for the open gap: no dedicated `file.tag` tool in the registry.

### 4.4 Trash vs. Permanent Delete (`TrashService`)

| Aspect | Trash (default) | Permanent delete |
| :--- | :--- | :--- |
| **Trigger** | `file.delete(paths, permanent=False)` | `file.delete(paths, permanent=True)`. Only offered when Trash is unavailable or the user explicitly asks. |
| **Mechanism** | FreeDesktop Trash Spec: home trash `$XDG_DATA_HOME/Trash/{files,info}` with a `.trashinfo` file (`Path=` URL-encoded, `DeletionDate=`). On other mounts, `$topdir/.Trash-$UID` (created `0700`). The primary path is a direct Python implementation. Allowlisted `/usr/bin/gio trash` (`shell=False`) is the fallback. | `unlinkat` / bottom-up `rmdir` via `dir_fd`. No `shutil.rmtree` on unverified trees. |
| **Risk tier** | `High` (`POL-07`) for ≤ `50` items and ≤ `1 GB`; `Critical` above either limit or for any recursive directory | Always `Critical` (explicit modal + countdown in `SCR-090`) |
| **Approval payload** | Exact canonical paths (first 200 listed), total count, total bytes, and whether each target is a symlink | Same, plus a red "cannot be undone" banner |
| **Reversibility** | Restore via GNOME Files Trash. The audit record stores the original path and trash location. | Irreversible |
| **Emergency Stop** | `EmergencyStopCoordinator` is checked between items. Partial completion is reported with the exact processed/remaining lists. | Same |

---

## 5. Data Flow

```mermaid
flowchart TD
    Agent["file_agent / UI (SCR-055, SCR-088)"] -->|"file.delete(paths)"| Registry["ToolRegistry (Pydantic, extra=forbid)"]
    Registry --> EStop{"Emergency Stop active?"}
    EStop -->|"Yes"| ErrStop["ERR_SEC_EMERGENCY_STOP_ACTIVE"]
    EStop -->|"No"| Guard["PathGuard.resolve_and_verify(mode=delete)"]
    Guard -->|"'..' / escape / blocked dir"| ErrPath["ERR_SEC_PATH_OUTSIDE_ROOT / POLICY_DENIED + audit"]
    Guard -->|"VerifiedPath[]"| Plan["Build DeletePlan (count, bytes, recursive?)"]
    Plan --> Tier{"Bulk / recursive / permanent?"}
    Tier -->|"No"| High["ApprovalEngine: High (POL-07)"]
    Tier -->|"Yes"| Crit["ApprovalEngine: Critical modal (SCR-090)"]
    High & Crit -->|"Approved"| Recheck["Re-verify (st_dev, st_ino) per item"]
    Recheck --> Trash["TrashService.move_to_trash() or unlinkat()"]
    Trash --> Audit["audit_logs (redacted paths, correlation_id)"]
```

---

## 6. Error Handling

| Condition | Error Code | Recovery / User Feedback |
| :--- | :--- | :--- |
| `..` component, escaping symlink, or path outside every root | `ERR_SEC_PATH_OUTSIDE_ROOT` (`403`) | Show the blocked canonical path (never the contents) and link to `SCR-080` |
| Blocked directory, special file, or hard-linked file on write/delete | `ERR_SEC_POLICY_DENIED` (`403`) | Hard reject and log `security.policy.blocked` |
| Target vanished between plan and execution, or `(st_dev, st_ino)` mismatch | `ERR_RES_NOT_FOUND` (`404`) | Abort that item, continue the batch, and report the race |
| Destination exists on move/rename | `ERR_VAL_INVALID_INPUT` (`422`) | Return a conflict detail. The agent may propose a suffixed name. |
| Approval rejected or expired | `ERR_SEC_APPROVAL_REQUIRED` (`403`) | Nothing touched. Plan discarded. |
| Search/archive exceeded `SEC-009` bounds | `ERR_RES_TIMEOUT` (`408`) | Return partial results flagged `truncated: true` |
| Trash directory not creatable (read-only or FAT media without permissions) | `ERR_OS_CAPABILITY_UNSUPPORTED` (`501`) | Offer `permanent=True` only through a `Critical` approval |

---

## 7. Security & Performance Considerations

### Security
- **Deny by default (`POL-03`):** A newly installed JARVIS has zero roots until onboarding (`SCR-006`). No tool can widen roots.
- **Read-only roots:** Roots registered with `mode: "read"` (for example `~/Downloads`) reject `write`/`delete` at step 4 even when the canonical path is inside.
- **Zip-slip (future extraction):** Any later `file.extract` must run every member name through steps 1–7 relative to the destination fd, reject absolute names and symlink/hard-link members, and cap total uncompressed size and member count.
- **Untrusted file names:** File names returned to the LLM are wrapped as untrusted data (`SEC-007`) because names can contain prompt-injection text.
- **Audit (`SEC-012`):** Every mutating operation writes `audit_logs` with `target_resource` set to the canonical path. Home-relative paths are shown as `~/…` and secret-pattern path segments are redacted.

### Performance
- `file.search` streams results over WS in pages of 100 to keep UI latency `< 100 ms` (`PERF-004`).
- Directory walks run in a bounded worker pool of 2 threads (`PERF-009`), so the FastAPI event loop never blocks.
- Canonical root snapshots are cached. `realpath` on roots is recomputed only at startup and on `SCR-080` changes.

---

## 8. Edge Cases

1. **Approved root is itself a symlink** (`~/Projects → /mnt/data/Projects`): The canonical target is stored and enforced. Re-pointing the link suspends the root (§4.1).
2. **Bind mounts or FUSE mounts inside a root** (for example `gvfs`, `rclone`): Reads are allowed. Recursive operations stop at the `st_dev` boundary unless the user enables cross-mount scope for that root.
3. **Case-insensitive or exFAT USB drives:** Trash uses `$topdir/.Trash-$UID`. If it cannot be created, see the §6 `ERR_OS_CAPABILITY_UNSUPPORTED` row.
4. **File replaced by a symlink after approval:** Step 8's `(st_dev, st_ino)` re-check at execution time detects the swap and aborts that item.
5. **Snap/Flatpak private homes** (`~/snap/<app>/`): These are treated like any other directory. They are not auto-approved even if the parent `$HOME` subfolder is.
6. **Very large trash moves on the same filesystem** are O(1) `rename`. Cross-filesystem trash is never done. The spec requires the per-mount `.Trash-$UID`.

---

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-SEC-02` (traversal and symlink escape rejected) and `UC-003` (destructive cleanup with approval) in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) and [USE-CASES.md](../01-product/USE-CASES.md).
- **Unit (`TEST-001`):** `TC-UNIT-02` in [UNIT-TEST-PLAN.md](../12-testing/UNIT-TEST-PLAN.md). Parametrized fixtures cover `..`, `%2e%2e` (literal), NUL bytes, sibling-prefix roots, nested symlink chains, hard links, FIFOs, and a symlink swap between plan and execute.
- **Security (`TEST-004`):** `TC-SEC-02` (`THR-02`) in [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md) asserts every escape returns `ERR_SEC_PATH_OUTSIDE_ROOT` and writes an audit record.
- **E2E (`TEST-003`):** `TC-E2E-04` in [E2E-TEST-PLAN.md](../12-testing/E2E-TEST-PLAN.md) verifies the `High`/`Critical` delete approval flow and Trash restore visibility.

---

## 10. Open Items

- [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) has no policy ID for **non-code** file writes such as move, rename, archive, and tag. These tools use the `Medium` tier default (`Allow within approved scope`) until a dedicated `POL-xx` is added.
- `DESKTOP-008` requires tagging, but [AGENT-REGISTRY.md](../03-ai/AGENT-REGISTRY.md) lists no `file.tag` tool. Either register `file.tag` in [TOOL-REGISTRY.md](../03-ai/TOOL-REGISTRY.md) or keep tagging under `file.move_rename`.
- [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) has no table for non-code roots. This document stores them in `app_settings` (`security.approved_fs_roots`).

---

## 11. Related Documents

- [COMPUTER-CONTROL.md](COMPUTER-CONTROL.md) | [APPLICATION-MANAGEMENT.md](APPLICATION-MANAGEMENT.md) | [LINUX-INTEGRATION.md](LINUX-INTEGRATION.md) | [CROSS-PLATFORM-STRATEGY.md](CROSS-PLATFORM-STRATEGY.md)
- [TOOL-SANDBOXING.md](../09-security/TOOL-SANDBOXING.md) | [PERMISSION-MATRIX.md](../09-security/PERMISSION-MATRIX.md) | [APPROVAL-ENGINE.md](../09-security/APPROVAL-ENGINE.md) | [THREAT-MODEL.md](../09-security/THREAT-MODEL.md) | [TOOL-REGISTRY.md](../03-ai/TOOL-REGISTRY.md)
