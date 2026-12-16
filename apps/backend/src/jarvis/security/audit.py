"""Append-only, hash-chained audit log (SEC-012, AUDIT-LOGGING.md).

entry_hash = sha256(prev_hash + canonical_json(fields)). ``verify_chain`` recomputes
every hash so any edited, inserted or reordered row is detected. Details are passed
through secret redaction before storage.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from typing import Any, Literal

from jarvis.db.database import Database
from jarvis.logging_setup import redact
from jarvis.util import new_id, now_iso

Outcome = Literal["allowed", "approved", "denied", "failed", "emergency_stopped"]
Tier = Literal["low", "medium", "high", "critical"]

_FIELDS = (
    "id",
    "seq",
    "correlation_id",
    "actor",
    "event_type",
    "risk_tier",
    "target_resource",
    "outcome",
    "details_redacted_json",
    "created_at",
)


def _digest(prev_hash: str, row: dict[str, Any]) -> str:
    canonical = json.dumps({k: row[k] for k in _FIELDS}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256((prev_hash + canonical).encode()).hexdigest()


class AuditLog:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def record(
        self,
        *,
        correlation_id: str,
        actor: str,
        event_type: str,
        risk_tier: Tier,
        outcome: Outcome,
        target_resource: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        details_json = redact(json.dumps(details or {}, ensure_ascii=False, default=str))

        def _append(conn: sqlite3.Connection) -> dict[str, Any]:
            last = conn.execute("SELECT seq, entry_hash FROM audit_logs ORDER BY seq DESC LIMIT 1").fetchone()
            prev_hash = last["entry_hash"] if last else ""
            row = {
                "id": new_id(),
                "seq": (last["seq"] + 1) if last else 1,
                "correlation_id": correlation_id,
                "actor": actor,
                "event_type": event_type,
                "risk_tier": risk_tier,
                "target_resource": target_resource,
                "outcome": outcome,
                "details_redacted_json": details_json,
                "created_at": now_iso(),
            }
            row["prev_hash"] = prev_hash
            row["entry_hash"] = _digest(prev_hash, row)
            cols = ",".join(row)
            conn.execute(
                f"INSERT INTO audit_logs({cols}) VALUES ({','.join('?' * len(row))})",  # noqa: S608
                tuple(row.values()),
            )
            return row

        return await self.db.atomic(_append)

    async def list(self, limit: int = 100, before_seq: int | None = None) -> list[dict[str, Any]]:
        if before_seq is None:
            return await self.db.fetchall("SELECT * FROM audit_logs ORDER BY seq DESC LIMIT ?", (limit,))
        return await self.db.fetchall(
            "SELECT * FROM audit_logs WHERE seq < ? ORDER BY seq DESC LIMIT ?", (before_seq, limit)
        )

    async def verify_chain(self) -> dict[str, Any]:
        rows = await self.db.fetchall("SELECT * FROM audit_logs ORDER BY seq ASC")
        prev = rows[0]["prev_hash"] if rows else ""  # retention may have pruned older rows
        for i, row in enumerate(rows):
            if row["prev_hash"] != prev or _digest(prev, row) != row["entry_hash"]:
                return {"valid": False, "checked": i, "broken_at_seq": row["seq"]}
            if i and row["seq"] != rows[i - 1]["seq"] + 1:
                return {"valid": False, "checked": i, "broken_at_seq": row["seq"]}
            prev = row["entry_hash"]
        return {"valid": True, "checked": len(rows), "broken_at_seq": None}
