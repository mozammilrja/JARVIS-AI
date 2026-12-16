"""SQLite (WAL) access layer with checksummed forward-only migrations.

One shared connection guarded by a lock; blocking calls are moved off the event
loop with ``asyncio.to_thread`` (CONCURRENCY-MODEL.md). sqlite-vec is loaded when
available; otherwise ``vec_available`` is False and vec0 statements are skipped so the
app still starts (POC-02 fallback: NumPy cosine search).
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import re
import sqlite3
import tempfile
import threading
from collections.abc import Iterable, Sequence
from importlib import resources
from pathlib import Path
from typing import Any

from jarvis.util import now_iso

log = logging.getLogger(__name__)

_MIGRATION_RE = re.compile(r"^(\d{4})_([a-z0-9_]+)\.sql$")


class Database:
    def __init__(self, path: Path | str) -> None:
        self.path = str(path)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        self.vec_available = self._load_vec()
        self.vector_mode: str | None = None  # "vec0" | "blob" | None — set by migrate()
        for pragma in (
            "PRAGMA journal_mode=WAL",
            "PRAGMA synchronous=NORMAL",
            "PRAGMA foreign_keys=ON",
            "PRAGMA busy_timeout=5000",
            "PRAGMA temp_store=MEMORY",
        ):
            self._conn.execute(pragma)

    def _load_vec(self) -> bool:
        try:
            import sqlite_vec

            self._conn.enable_load_extension(True)
            sqlite_vec.load(self._conn)
            self._conn.enable_load_extension(False)
            return True
        except (ImportError, AttributeError, sqlite3.OperationalError) as exc:
            log.warning("sqlite-vec unavailable, vector search falls back to NumPy: %s", exc)
            return False

    # ---- synchronous primitives (call via the async wrappers from request code) ----
    def execute_sync(self, sql: str, params: Sequence[Any] | dict[str, Any] = ()) -> int:
        with self._lock:
            cur = self._conn.execute(sql, params)
            return cur.rowcount

    def fetchall_sync(self, sql: str, params: Sequence[Any] | dict[str, Any] = ()) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(r) for r in self._conn.execute(sql, params).fetchall()]

    def fetchone_sync(self, sql: str, params: Sequence[Any] | dict[str, Any] = ()) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(sql, params).fetchone()
            return dict(row) if row else None

    def transaction_sync(self, statements: Iterable[tuple[str, Sequence[Any]]]) -> None:
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                for sql, params in statements:
                    self._conn.execute(sql, params)
                self._conn.execute("COMMIT")
            except Exception:
                self._conn.execute("ROLLBACK")
                raise

    def run_in_lock(self, fn: Any) -> Any:
        """Run ``fn(conn)`` atomically inside one IMMEDIATE transaction."""
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                result = fn(self._conn)
                self._conn.execute("COMMIT")
                return result
            except Exception:
                self._conn.execute("ROLLBACK")
                raise

    # ---- async wrappers ----
    async def execute(self, sql: str, params: Sequence[Any] | dict[str, Any] = ()) -> int:
        return await asyncio.to_thread(self.execute_sync, sql, params)

    async def fetchall(self, sql: str, params: Sequence[Any] | dict[str, Any] = ()) -> list[dict[str, Any]]:
        return await asyncio.to_thread(self.fetchall_sync, sql, params)

    async def fetchone(self, sql: str, params: Sequence[Any] | dict[str, Any] = ()) -> dict[str, Any] | None:
        return await asyncio.to_thread(self.fetchone_sync, sql, params)

    async def transaction(self, statements: list[tuple[str, Sequence[Any]]]) -> None:
        await asyncio.to_thread(self.transaction_sync, statements)

    async def atomic(self, fn: Any) -> Any:
        return await asyncio.to_thread(self.run_in_lock, fn)

    # ---- migrations ----
    def migrate(self) -> list[str]:
        """Apply pending migrations in order. Refuses to run if an applied file changed."""
        with self._lock:
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations ("
                "version INTEGER PRIMARY KEY, name TEXT NOT NULL, checksum TEXT NOT NULL, applied_at TEXT NOT NULL)"
            )
            applied = {
                r["version"]: r["checksum"]
                for r in self._conn.execute("SELECT version, checksum FROM schema_migrations")
            }
            done: list[str] = []
            migrations = _discover_migrations()
            if applied.keys() - {v for v, _, _ in migrations}:
                raise RuntimeError("unknown schema migration: install a compatible version or restore a backup")
            pending = [v for v, _, _ in migrations if v not in applied]
            if pending and applied and self.path != ":memory:":
                self._snapshot_before_migration(min(pending))
            for version, name, sql in migrations:
                checksum = hashlib.sha256(sql.encode()).hexdigest()
                if version in applied:
                    if applied[version] != checksum:
                        raise RuntimeError(f"migration {version:04d}_{name} was modified after being applied")
                    continue
                body = sql.replace("CREATE TABLE schema_migrations", "CREATE TABLE IF NOT EXISTS schema_migrations")
                if not self.vec_available:
                    body = _strip_vec0(body)
                self._conn.execute("BEGIN IMMEDIATE")
                try:
                    for stmt in _split_sql(body):
                        self._conn.execute(stmt)
                    self._conn.execute(
                        "INSERT INTO schema_migrations(version, name, checksum, applied_at) VALUES (?,?,?,?)",
                        (version, name, checksum, now_iso()),
                    )
                    self._conn.execute("COMMIT")
                except Exception:
                    self._conn.execute("ROLLBACK")
                    raise
                done.append(f"{version:04d}_{name}")
                log.info("applied migration %04d_%s", version, name)
            self.vector_mode = self._detect_vector_mode()
            return done

    def _detect_vector_mode(self) -> str | None:
        row = self._conn.execute("SELECT sql FROM sqlite_master WHERE name = 'memory_embeddings'").fetchone()
        if row is None:
            return None
        if "vec0" in (row["sql"] or ""):
            if self.vec_available:
                return "vec0"
            log.warning("database has sqlite-vec tables but the extension is unavailable; vector search disabled")
            return None
        return "blob"

    def _snapshot_before_migration(self, first_pending: int, keep: int = 5) -> Path:
        """Consistent online copy of the DB taken before schema changes (P01-T004)."""
        backups = Path(self.path).parent / "backups"
        backups.mkdir(mode=0o700, exist_ok=True)
        stamp = now_iso().replace(":", "").replace("-", "").split(".")[0]
        if backups.is_symlink():
            raise RuntimeError("refusing symlinked migration backup directory")
        with tempfile.NamedTemporaryFile(
            dir=backups, prefix=f"pre-migration-{first_pending:04d}-{stamp}-", suffix=".db", delete=False
        ) as file:
            dest = Path(file.name)
        self.backup_to(dest)
        with dest.open("rb") as snapshot:
            digest = hashlib.file_digest(snapshot, "sha256").hexdigest()
        with dest.with_suffix(".db.sha256").open("x") as checksum:
            checksum.write(f"{digest}  {dest.name}\n")
        log.info("pre-migration snapshot written to %s", dest)
        old = sorted(backups.glob("pre-migration-*.db"), key=lambda p: p.stat().st_mtime)
        for stale in old[:-keep]:
            stale.unlink(missing_ok=True)
            stale.with_suffix(".db.sha256").unlink(missing_ok=True)
        return dest

    def backup_to(self, dest: Path) -> None:
        with self._lock:
            target = sqlite3.connect(str(dest))
            try:
                self._conn.backup(target)
            finally:
                target.close()

    def close(self) -> None:
        with self._lock:
            self._conn.close()


def _discover_migrations() -> list[tuple[int, str, str]]:
    pkg = resources.files("jarvis.db") / "migrations"
    found = []
    for entry in pkg.iterdir():
        m = _MIGRATION_RE.match(entry.name)
        if m:
            found.append((int(m.group(1)), m.group(2), entry.read_text(encoding="utf-8")))
    return sorted(found)


def _split_sql(script: str) -> list[str]:
    """Split a script into statements, keeping trigger bodies (BEGIN ... END;) intact."""
    statements: list[str] = []
    buf: list[str] = []
    for line in script.splitlines():
        stripped = line.strip()
        if not buf and (not stripped or stripped.startswith("--")):
            continue
        buf.append(line)
        candidate = "\n".join(buf)
        if stripped.endswith(";") and sqlite3.complete_statement(candidate):
            statements.append(candidate)
            buf = []
    if "".join(buf).strip():
        statements.append("\n".join(buf))
    return statements


def _strip_vec0(script: str) -> str:
    return "\n".join(s for s in _split_sql(script) if "USING vec0" not in s)
