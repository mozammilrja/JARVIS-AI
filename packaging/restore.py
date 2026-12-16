"""Offline JARVIS SQLite rollback. Run only with the desktop and backend stopped."""

from __future__ import annotations

import hashlib
import os
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path


def restore(source: Path, data: Path) -> None:
    dest = data / "jarvis.db"
    if (
        not source.is_file()
        or source.is_symlink()
        or dest.is_symlink()
        or data.is_symlink()
    ):
        raise ValueError("missing snapshot or unsafe path")
    if dest.exists() and source.samefile(dest):
        raise ValueError("cannot restore an open database into itself")
    for ext in ("-wal", "-journal"):
        side = source.with_name(source.name + ext)
        if side.is_file() and side.stat().st_size:
            raise ValueError("use a consistent standalone snapshot")
    checksum = source.with_suffix(source.suffix + ".sha256")
    if source.name.startswith("pre-migration-") or checksum.exists():
        with source.open("rb") as file:
            digest = hashlib.file_digest(file, "sha256").hexdigest()
        if checksum.read_text().split()[0] != digest:
            raise ValueError("backup checksum mismatch")
    data.mkdir(parents=True, mode=0o700, exist_ok=True)
    uri = source.resolve().as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(uri, uri=True)) as backup:
        backup.execute("PRAGMA trusted_schema = OFF")
        if backup.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("backup failed integrity check")
        if not backup.execute("SELECT 1 FROM schema_migrations LIMIT 1").fetchone():
            raise ValueError("backup has no JARVIS schema")
        exists = dest.exists()
        with closing(sqlite3.connect(dest)) as db:
            dest.chmod(0o600)
            if exists:
                with tempfile.NamedTemporaryFile(
                    dir=data,
                    prefix="jarvis.db.pre-restore-",
                    suffix=".db",
                    delete=False,
                ) as file:
                    with closing(sqlite3.connect(file.name)) as safety:
                        db.backup(safety)
                    print("Previous database saved to", file.name)
            # SQLite's backup transaction also accounts for uncheckpointed WAL data.
            backup.backup(db)


if __name__ == "__main__":
    if os.geteuid() == 0:
        raise SystemExit("run as a regular user")
    os.umask(0o077)
    restore(Path(sys.argv[1]), Path(sys.argv[2]))
