"""Plugin registry and runtime (PLUG-001..003).

A plugin is a directory with a ``jarvis-plugin.json`` manifest that lists *every* file with
its SHA-256 and carries an Ed25519 signature over the canonical manifest. Installation
requires a valid signature from a publisher key the user explicitly trusts; nothing
unsigned, tampered or with unlisted files is accepted.

Plugins run as MCP stdio servers inside a bubblewrap sandbox: no network unless the
``network`` permission is granted, a read-only view of ``/usr`` and the plugin directory,
a private ``/tmp``, a cleared environment, and approved file roots only with ``fs.read``.
Their tools register as ``plugin.<key>.<tool>`` at MEDIUM or HIGH tier — never LOW.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import logging
import os
import re
import shutil
import stat
import tempfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Annotated, Any, Literal

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from jarvis import __version__
from jarvis.ai.prompts import wrap_untrusted
from jarvis.ai.tools.context import ToolContext
from jarvis.ai.tools.registry import RiskTier, ToolRegistry, ToolSpec
from jarvis.db.database import Database
from jarvis.developer.mcp import REQUEST_TIMEOUT_S, MCPConnection, model_from_schema, slug
from jarvis.errors import CapabilityUnsupported, NotFound, PolicyDenied, ToolFailed, ValidationFailed
from jarvis.events.bus import EventBus
from jarvis.util import new_id, now_iso

log = logging.getLogger(__name__)

MANIFEST = "jarvis-plugin.json"
MAX_MANIFEST_BYTES = 64 * 1024
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_TOTAL_BYTES = 20 * 1024 * 1024
MAX_FILES = 200
TRUSTED_KEY = "plugins.trusted_publishers"
PERMISSIONS = ("network", "fs.read")
RUNTIMES = {"python3": ["/usr/bin/python3", "-I", "-B"], "node": ["/usr/bin/node"]}
SEMVER = r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$"
_REL = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.\-/]{0,199}$")

Strict = ConfigDict(extra="forbid")


class PluginTool(BaseModel):
    model_config = Strict
    name: Annotated[str, Field(pattern=r"^[a-z][a-z0-9_-]{0,47}$")]
    risk_tier: Literal["medium", "high"] = "high"


class Runtime(BaseModel):
    model_config = Strict
    command: Literal["python3", "node"]
    args: Annotated[list[Annotated[str, Field(max_length=200)]], Field(min_length=1, max_length=16)]

    @field_validator("args")
    @classmethod
    def _rel(cls, v: list[str]) -> list[str]:
        if not _safe_rel(v[0]):
            raise ValueError("entrypoint must be a relative path inside the plugin")
        if any("\x00" in a or ".." in a.split("/") for a in v):
            raise ValueError("arguments may not escape the plugin directory")
        return v


class Signature(BaseModel):
    model_config = Strict
    algorithm: Literal["ed25519"]
    public_key: Annotated[str, Field(max_length=100)]
    value: Annotated[str, Field(max_length=200)]


class Manifest(BaseModel):
    model_config = Strict
    schema_version: Literal["1.0"]
    key: Annotated[str, Field(pattern=r"^[a-z][a-z0-9]*(?:[._-][a-z0-9]+){1,5}$", max_length=80)]
    name: Annotated[str, Field(min_length=1, max_length=80)]
    version: Annotated[str, Field(pattern=SEMVER)]
    description: Annotated[str, Field(max_length=500)] = ""
    publisher: Annotated[str, Field(min_length=1, max_length=80)]
    min_jarvis_version: Annotated[str, Field(pattern=SEMVER)] = "0.0.0"
    permissions: Annotated[list[Literal["network", "fs.read"]], Field(max_length=2)] = []
    runtime: Runtime
    tools: Annotated[list[PluginTool], Field(min_length=1, max_length=32)]
    files: Annotated[dict[str, Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]], Field(min_length=1)]
    signature: Signature

    @field_validator("files")
    @classmethod
    def _files(cls, v: dict[str, str]) -> dict[str, str]:
        if len(v) > MAX_FILES:
            raise ValueError("too many files")
        for p in v:
            if not _safe_rel(p) or p == MANIFEST:
                raise ValueError(f"invalid file path {p!r}")
        return v


def _safe_rel(p: str) -> bool:
    pp = PurePosixPath(p)
    return bool(_REL.match(p)) and not pp.is_absolute() and ".." not in pp.parts


def canonical_bytes(manifest: dict[str, Any]) -> bytes:
    body = {k: v for k, v in manifest.items() if k != "signature"}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def fingerprint(public_key_b64: str) -> str:
    raw = base64.b64decode(public_key_b64, validate=True)
    return hashlib.sha256(raw).hexdigest()[:32]


def _ver(v: str) -> tuple[int, int, int]:
    a, b, c = v.split("-")[0].split(".")
    return int(a), int(b), int(c)


@dataclass
class Verification:
    manifest: Manifest | None = None
    raw: dict[str, Any] = field(default_factory=dict)
    manifest_sha256: str = ""
    fingerprint: str = ""
    signature_valid: bool = False
    files_ok: bool = False
    compatible: bool = False
    trusted: bool = False
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return (
            self.manifest is not None
            and self.signature_valid
            and self.files_ok
            and self.compatible
            and self.trusted
            and not self.errors
        )

    def public(self) -> dict[str, Any]:
        m = self.manifest
        return {
            "ok": self.ok,
            "key": m.key if m else None,
            "name": m.name if m else None,
            "version": m.version if m else None,
            "publisher": m.publisher if m else None,
            "description": m.description if m else None,
            "permissions": list(m.permissions) if m else [],
            "tools": [t.model_dump() for t in m.tools] if m else [],
            "runtime": m.runtime.command if m else None,
            "manifest_sha256": self.manifest_sha256,
            "publisher_fingerprint": self.fingerprint,
            "signature_valid": self.signature_valid,
            "files_ok": self.files_ok,
            "compatible": self.compatible,
            "trusted_publisher": self.trusted,
            "errors": self.errors,
        }


def read_member(root: Path, rel: str, limit: int) -> bytes:
    """Pin each path component and reject links, special files and growth during verification."""
    if not _safe_rel(rel):
        raise PolicyDenied("Invalid plugin member.")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(root, flags)
    try:
        parts = PurePosixPath(rel).parts
        for name in parts[:-1]:
            child = os.open(name, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        with os.fdopen(os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd), "rb") as stream:
            st = os.fstat(stream.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_size > limit:
                raise PolicyDenied("Invalid plugin file.")
            data = stream.read(limit + 1)
            if len(data) > limit:
                raise PolicyDenied("Plugin file exceeds limit.")
            return data
    finally:
        os.close(fd)


def verify_dir(root: Path, trusted: set[str]) -> Verification:
    try:
        return _verify_dir(root, trusted)
    except (OSError, PolicyDenied, UnicodeError):
        return Verification(errors=["Unable to read plugin safely."])


def _verify_dir(root: Path, trusted: set[str]) -> Verification:
    """Synchronous; call through ``asyncio.to_thread``."""
    v = Verification()
    mpath = root / MANIFEST
    try:
        st = mpath.lstat()
    except FileNotFoundError:
        v.errors.append(f"{MANIFEST} not found")
        return v
    if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_MANIFEST_BYTES:
        v.errors.append("manifest must be a regular file under 64 KB")
        return v
    data = read_member(root, MANIFEST, MAX_MANIFEST_BYTES)
    v.manifest_sha256 = hashlib.sha256(data).hexdigest()
    try:
        v.raw = json.loads(data)
        v.manifest = Manifest.model_validate(v.raw)
    except (json.JSONDecodeError, ValidationError) as exc:
        v.errors.append(f"invalid manifest: {str(exc)[:400]}")
        return v
    m = v.manifest
    # signature
    try:
        v.fingerprint = fingerprint(m.signature.public_key)
        key = Ed25519PublicKey.from_public_bytes(base64.b64decode(m.signature.public_key, validate=True))
        key.verify(base64.b64decode(m.signature.value, validate=True), canonical_bytes(v.raw))
        v.signature_valid = True
    except (InvalidSignature, ValueError) as exc:
        v.errors.append(f"signature invalid: {type(exc).__name__}")
    v.trusted = v.fingerprint in trusted
    if v.signature_valid and not v.trusted:
        v.errors.append("publisher key is not trusted")
    # files: exactly the listed set, regular files, matching hashes
    found: dict[str, Path] = {}
    total = 0
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        for d in list(dirnames):
            if (Path(dirpath) / d).is_symlink():
                v.errors.append(f"symlinked directory not allowed: {d}")
                dirnames.remove(d)
        for f in filenames:
            p = Path(dirpath) / f
            rel = p.relative_to(root).as_posix()
            if rel == MANIFEST:
                continue
            found[rel] = p
    unlisted = sorted(set(found) - set(m.files))
    missing = sorted(set(m.files) - set(found))
    if unlisted:
        v.errors.append(f"files not listed in manifest: {unlisted[:10]}")
    if missing:
        v.errors.append(f"files missing: {missing[:10]}")
    bad: list[str] = []
    for rel, expected in m.files.items():
        p = found.get(rel)
        if p is None:
            continue
        st = p.lstat()
        if not stat.S_ISREG(st.st_mode):
            bad.append(rel)
            continue
        total += st.st_size
        if st.st_size > MAX_FILE_BYTES or total > MAX_TOTAL_BYTES:
            v.errors.append("plugin files exceed the size limit")
            break
        if hashlib.sha256(read_member(root, rel, MAX_FILE_BYTES)).hexdigest() != expected:
            bad.append(rel)
    if bad:
        v.errors.append(f"file hash mismatch: {bad[:10]}")
    if m.runtime.args[0] not in m.files:
        v.errors.append("runtime entrypoint is not a listed file")
    v.files_ok = not (unlisted or missing or bad)
    v.compatible = _ver(__version__) >= _ver(m.min_jarvis_version)
    if not v.compatible:
        v.errors.append(f"requires JARVIS >= {m.min_jarvis_version}")
    return v


def sandbox_argv(plugin_dir: Path, manifest: Manifest, granted: list[str], fs_roots: list[Path]) -> list[str]:
    runtime = RUNTIMES[manifest.runtime.command]
    argv = [
        "bwrap",
        "--die-with-parent",
        "--new-session",
        "--clearenv",
        "--unshare-all",
    ]
    if "network" in granted:
        argv += ["--share-net"]
    argv += [
        "--ro-bind", "/usr", "/usr",
        "--symlink", "usr/lib", "/lib",
        "--symlink", "usr/lib64", "/lib64",
        "--symlink", "usr/bin", "/bin",
        "--symlink", "usr/sbin", "/sbin",
        "--proc", "/proc",
        "--dev", "/dev",
        "--tmpfs", "/tmp",  # noqa: S108 - private tmpfs inside the sandbox
        "--ro-bind", str(plugin_dir), "/plugin",
        "--chdir", "/plugin",
        "--setenv", "HOME", "/tmp",  # noqa: S108 - sandbox-private
        "--setenv", "PATH", "/usr/bin:/bin",
        "--setenv", "LANG", "C.UTF-8",
    ]  # fmt: skip
    if "network" in granted:
        for p in ("/etc/resolv.conf", "/etc/hosts", "/etc/ssl", "/etc/ca-certificates"):
            argv += ["--ro-bind-try", p, p]
    if "fs.read" in granted:
        for r in fs_roots:
            argv += ["--ro-bind-try", str(r), str(r)]
    return [*argv, "--", *runtime, *manifest.runtime.args]


class PluginManager:
    def __init__(self, db: Database, bus: EventBus, registry: ToolRegistry, data_dir: Path, path_guard: Any) -> None:
        self.db = db
        self.bus = bus
        self.registry = registry
        self.root = data_dir / "plugins"
        self.path_guard = path_guard
        self.connections: dict[str, MCPConnection] = {}
        self._tools: dict[str, list[str]] = {}
        self._install_lock = asyncio.Lock()

    # ---- trust
    async def trusted_publishers(self) -> list[str]:
        row = await self.db.fetchone("SELECT value_json FROM app_settings WHERE key = ?", (TRUSTED_KEY,))
        return list(json.loads(row["value_json"])) if row else []

    async def set_trusted_publishers(self, fingerprints: list[str]) -> list[str]:
        clean = sorted({f for f in fingerprints if re.fullmatch(r"[0-9a-f]{32}", f)})
        if len(clean) != len(set(fingerprints)):
            raise ValidationFailed("Publisher fingerprints must be 32 lowercase hex characters.")
        await self.db.execute(
            "INSERT INTO app_settings(key, value_json, category, updated_at) VALUES (?,?,'tool_policy',?)"
            " ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, updated_at = excluded.updated_at",
            (TRUSTED_KEY, json.dumps(clean), now_iso()),
        )
        return clean

    # ---- discovery / install
    async def inspect(self, path: str) -> Verification:
        src = self.path_guard.resolve(path)
        if not await asyncio.to_thread(src.is_dir):
            raise ValidationFailed("Plugin path must be a directory.")
        return await asyncio.to_thread(verify_dir, src, set(await self.trusted_publishers()))

    async def install(self, path: str, expected_sha256: str) -> dict[str, Any]:
        """Caller has obtained POL-13 consent for exactly this manifest hash."""
        async with self._install_lock:
            return await self._install(path, expected_sha256)

    async def _install(self, path: str, expected_sha256: str) -> dict[str, Any]:
        v = await self.inspect(path)
        if not v.ok or v.manifest is None:
            raise PolicyDenied("Plugin failed verification.", details={"errors": v.errors})
        if v.manifest_sha256 != expected_sha256:
            raise PolicyDenied("Plugin changed since it was reviewed.", details={"manifest_sha256": v.manifest_sha256})
        m = v.manifest
        src = self.path_guard.resolve(path)
        dest = self.root / m.key

        trusted = set(await self.trusted_publishers())

        def copy() -> None:
            self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
            if self.root.is_symlink() or dest.is_symlink():
                raise PolicyDenied("Invalid plugin installation directory.")
            with tempfile.TemporaryDirectory(dir=self.root) as work:
                tmp = Path(work) / "new"
                tmp.mkdir(mode=0o700)
                remaining = MAX_TOTAL_BYTES + MAX_MANIFEST_BYTES
                for rel in [MANIFEST, *m.files]:
                    target = tmp / rel
                    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                    limit = MAX_MANIFEST_BYTES if rel == MANIFEST else MAX_FILE_BYTES
                    data = read_member(src, rel, min(limit, remaining))
                    remaining -= len(data)
                    with target.open("xb") as output:
                        output.write(data)
                    target.chmod(0o600)
                recheck = verify_dir(tmp, trusted)
                if not recheck.ok or recheck.manifest_sha256 != expected_sha256:
                    raise PolicyDenied("Staged plugin failed verification.", details={"errors": recheck.errors})
                old = Path(work) / "previous"
                if dest.exists():
                    dest.rename(old)
                try:
                    tmp.rename(dest)
                except OSError:
                    if old.exists():
                        old.rename(dest)
                    raise

        existing = await self.db.fetchone("SELECT * FROM plugins WHERE plugin_key = ?", (m.key,))
        if existing and existing["id"] in self.connections:
            await self.disable(existing["id"])
        try:
            await asyncio.to_thread(copy)
        except OSError as exc:
            raise PolicyDenied("Plugin files changed or could not be installed safely.") from exc
        now = now_iso()
        if existing:
            pid = existing["id"]
            await self.db.execute(
                "UPDATE plugins SET name=?, version=?, manifest_json=?, granted_permissions_json=?, is_enabled=0,"
                " install_path=?, publisher_fingerprint=?, manifest_sha256=?, updated_at=? WHERE id=?",
                (m.name, m.version, json.dumps(v.raw), json.dumps(m.permissions), str(dest), v.fingerprint,
                 v.manifest_sha256, now, pid),
            )  # fmt: skip
        else:
            pid = new_id()
            await self.db.execute(
                "INSERT INTO plugins(id, plugin_key, name, version, manifest_json, granted_permissions_json,"
                " is_enabled, installed_at, install_path, publisher_fingerprint, manifest_sha256, updated_at)"
                " VALUES (?,?,?,?,?,?,0,?,?,?,?,?)",
                (pid, m.key, m.name, m.version, json.dumps(v.raw), json.dumps(m.permissions), now, str(dest),
                 v.fingerprint, v.manifest_sha256, now),
            )  # fmt: skip
        self.bus.publish("plugin.installed", {"plugin_id": pid, "key": m.key, "version": m.version})
        return await self.get(pid)

    # ---- registry
    async def list(self) -> list[dict[str, Any]]:
        rows = await self.db.fetchall("SELECT * FROM plugins ORDER BY name")
        return [self._public(r) for r in rows]

    def _public(self, r: dict[str, Any]) -> dict[str, Any]:
        manifest = json.loads(r["manifest_json"])
        return {
            "id": r["id"],
            "key": r["plugin_key"],
            "name": r["name"],
            "version": r["version"],
            "description": manifest.get("description", ""),
            "publisher": manifest.get("publisher", ""),
            "publisher_fingerprint": r["publisher_fingerprint"],
            "requested_permissions": manifest.get("permissions", []),
            "granted_permissions": json.loads(r["granted_permissions_json"]),
            "declared_tools": manifest.get("tools", []),
            "is_enabled": bool(r["is_enabled"]),
            "running": r["id"] in self.connections,
            "tools": self._tools.get(r["id"], []),
            "installed_at": r["installed_at"],
            "updated_at": r["updated_at"],
        }

    async def _row(self, pid: str) -> dict[str, Any]:
        row = await self.db.fetchone("SELECT * FROM plugins WHERE id = ?", (pid,))
        if not row:
            raise NotFound("Plugin not found.", details={"plugin_id": pid})
        return row

    async def get(self, pid: str) -> dict[str, Any]:
        return self._public(await self._row(pid))

    async def set_permissions(self, pid: str, granted: list[str]) -> dict[str, Any]:
        row = await self._row(pid)
        requested = set(json.loads(row["manifest_json"]).get("permissions", []))
        if not set(granted) <= requested:
            raise ValidationFailed("Only permissions the plugin requested can be granted.")
        await self.db.execute(
            "UPDATE plugins SET granted_permissions_json = ?, updated_at = ? WHERE id = ?",
            (json.dumps(sorted(set(granted))), now_iso(), pid),
        )
        if pid in self.connections:  # restart so the sandbox reflects the new grant
            await self.disable(pid)
            await self.enable(pid)
        return await self.get(pid)

    # ---- runtime
    async def enable(self, pid: str) -> dict[str, Any]:
        """Start the sandboxed plugin. Caller has obtained POL-13 consent."""
        row = await self._row(pid)
        if pid in self.connections:
            return await self.get(pid)
        if not shutil.which("bwrap"):
            raise CapabilityUnsupported("Plugins need bubblewrap (bwrap) for sandboxing; install it to enable plugins.")
        plugin_dir = Path(row["install_path"])
        v = await asyncio.to_thread(verify_dir, plugin_dir, set(await self.trusted_publishers()))
        if not v.ok or v.manifest is None or v.manifest_sha256 != row["manifest_sha256"]:
            raise PolicyDenied("Installed plugin failed verification; reinstall it.", details={"errors": v.errors})
        m = v.manifest
        if not await asyncio.to_thread(os.path.isfile, RUNTIMES[m.runtime.command][0]):
            raise CapabilityUnsupported(f"Runtime {m.runtime.command} is not installed at a system path.")
        granted = json.loads(row["granted_permissions_json"])
        argv = sandbox_argv(plugin_dir, m, granted, list(self.path_guard.roots))
        conn = MCPConnection(pid, f"plugin:{m.key}", argv)
        try:
            await conn.start()
            await self._register(pid, conn, m)
        except Exception as exc:
            await conn.close()
            for name in self._tools.pop(pid, []):
                self.registry.unregister(name)
            raise ToolFailed(f"Plugin failed to start: {exc}", details={"plugin": m.key}) from exc
        self.connections[pid] = conn
        await self.db.execute("UPDATE plugins SET is_enabled = 1, updated_at = ? WHERE id = ?", (now_iso(), pid))
        self.bus.publish("plugin.enabled", {"plugin_id": pid, "tools": self._tools.get(pid, [])})
        return await self.get(pid)

    async def _register(self, pid: str, conn: MCPConnection, m: Manifest) -> None:
        listing = await conn.request("tools/list", {})
        declared = {t.name: t for t in m.tools}
        names: list[str] = []
        for tool in listing.get("tools") or []:
            remote = str(tool.get("name", ""))
            decl = declared.get(remote)
            if decl is None:  # undeclared tools are ignored, never exposed
                continue
            full = f"plugin.{slug(m.key)}.{slug(remote)}"
            if full in self.registry:
                continue
            tier = RiskTier.HIGH if decl.risk_tier == "high" else RiskTier.MEDIUM
            self.registry.register(
                ToolSpec(
                    full,
                    f"[Plugin:{m.name}] {tool.get('description', '')!s}"[:290],
                    tier,
                    "POL-06",
                    model_from_schema(full, tool.get("inputSchema") or {}),
                    self._handler(pid, remote),
                    produces_untrusted=True,
                    timeout_seconds=REQUEST_TIMEOUT_S + 5,
                )
            )
            names.append(full)
        self._tools[pid] = names

    def _handler(self, pid: str, remote: str) -> Any:
        async def call(args: BaseModel, ctx: ToolContext) -> dict[str, Any]:
            conn = self.connections.get(pid)
            if conn is None:
                raise ToolFailed("Plugin is not running.")
            result = await conn.request("tools/call", {"name": remote, "arguments": args.model_dump(exclude_none=True)})
            texts = [c.get("text", "") for c in result.get("content", []) if isinstance(c, dict)]
            return {"is_error": bool(result.get("isError")), "content": wrap_untrusted("\n".join(texts)[:50_000])}

        return call

    async def disable(self, pid: str) -> dict[str, Any]:
        await self._row(pid)
        conn = self.connections.pop(pid, None)
        for name in self._tools.pop(pid, []):
            self.registry.unregister(name)
        if conn:
            await conn.close()
        await self.db.execute("UPDATE plugins SET is_enabled = 0, updated_at = ? WHERE id = ?", (now_iso(), pid))
        self.bus.publish("plugin.disabled", {"plugin_id": pid})
        return await self.get(pid)

    async def uninstall(self, pid: str) -> None:
        row = await self._row(pid)
        await self.disable(pid)
        path = Path(row["install_path"])
        if path.is_relative_to(self.root):
            await asyncio.to_thread(shutil.rmtree, path, True)
        await self.db.execute("DELETE FROM plugins WHERE id = ?", (pid,))
        self.bus.publish("plugin.uninstalled", {"plugin_id": pid})

    async def restore(self) -> None:
        for row in await self.db.fetchall("SELECT id, plugin_key FROM plugins WHERE is_enabled = 1"):
            try:
                await self.enable(row["id"])
            except Exception as exc:
                log.warning("plugin %s failed to start: %s", row["plugin_key"], exc)

    async def shutdown(self) -> None:
        for pid in list(self.connections):
            conn = self.connections.pop(pid)
            for name in self._tools.pop(pid, []):
                self.registry.unregister(name)
            await conn.close()
