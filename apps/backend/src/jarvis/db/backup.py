"""Consistent SQLite snapshot with a SHA-256 sidecar (MEMORY-013, BACKUP-RESTORE.md)."""

from __future__ import annotations

import asyncio
import hashlib
from pathlib import Path
from typing import Any

from jarvis.db.database import Database
from jarvis.util import now_iso


async def create_backup(db: Database, data_dir: Path) -> dict[str, Any]:
    backups = data_dir / "backups"
    stamp = now_iso().replace(":", "").replace("-", "").split(".")[0]
    dest = backups / f"jarvis-{stamp}.db"

    def run() -> str:
        backups.mkdir(mode=0o700, exist_ok=True)
        db.backup_to(dest)
        dest.chmod(0o600)
        digest = hashlib.sha256(dest.read_bytes()).hexdigest()
        side = dest.with_suffix(".db.sha256")
        side.write_text(f"{digest}  {dest.name}\n")
        side.chmod(0o600)
        return digest

    digest = await asyncio.to_thread(run)
    return {"path": str(dest), "sha256": digest, "created_at": now_iso()}
