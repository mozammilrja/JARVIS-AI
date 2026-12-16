"""ApprovalEngine (APPROVAL-ENGINE.md, SEC-009).

An approval is bound to (tool_name, sha256 of canonical args). It expires after a TTL,
can be consumed exactly once, and is rejected if the arguments differ from what the
user approved.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Any

from jarvis.db.database import Database
from jarvis.errors import NotFound, PolicyDenied, ValidationFailed
from jarvis.events.bus import EventBus
from jarvis.logging_setup import redact
from jarvis.util import new_id, now_iso


def args_hash(tool_name: str, args: dict[str, Any]) -> str:
    canonical = json.dumps({"tool": tool_name, "args": args}, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


class ApprovalEngine:
    def __init__(self, db: Database, bus: EventBus, ttl_s: int = 300) -> None:
        self.db = db
        self.bus = bus
        self.ttl_s = ttl_s

    async def request(
        self,
        *,
        correlation_id: str,
        tool_name: str,
        risk_tier: str,
        summary: str,
        args: dict[str, Any],
        ttl_s: int | None = None,
    ) -> dict[str, Any]:
        now = datetime.now(UTC)
        row = {
            "id": new_id(),
            "correlation_id": correlation_id,
            "tool_name": tool_name,
            "risk_tier": risk_tier,
            "action_summary": redact(summary),
            "args_redacted_json": redact(json.dumps(args, ensure_ascii=False, default=str)),
            "status": "pending",
            "requested_at": now.isoformat(timespec="milliseconds"),
            "expires_at": (now + timedelta(seconds=ttl_s or self.ttl_s)).isoformat(timespec="milliseconds"),
            "args_hash": args_hash(tool_name, args),
        }
        await self.db.execute(
            f"INSERT INTO approval_requests({','.join(row)}) VALUES ({','.join('?' * len(row))})",  # noqa: S608
            tuple(row.values()),
        )
        public = self._public(row)
        self.bus.publish("approval.requested", public, correlation_id)
        return public

    async def decide(self, approval_id: str, approve: bool, note: str | None = None) -> dict[str, Any]:
        await self.expire_stale()
        row = await self.db.fetchone("SELECT * FROM approval_requests WHERE id = ?", (approval_id,))
        if not row:
            raise NotFound("Approval request not found.")
        if row["status"] != "pending":
            raise ValidationFailed(f"Approval is already {row['status']}.", details={"status": row["status"]})
        status = "approved" if approve else "rejected"
        now = now_iso()
        changed = await self.db.execute(
            "UPDATE approval_requests SET status=?, decision_note=?, resolved_at=? "
            "WHERE id=? AND status='pending' AND expires_at>?",
            (status, note, now, approval_id, now),
        )
        if changed != 1:
            raise ValidationFailed("Approval already resolved or expired.")
        row.update(status=status, decision_note=note)
        public = self._public(row)
        self.bus.publish("approval.resolved", public, row["correlation_id"])
        return public

    async def consume(self, approval_id: str, tool_name: str, args: dict[str, Any]) -> None:
        """Validate and atomically consume an approved request for this exact call."""
        expected = args_hash(tool_name, args)
        now = now_iso()

        def _consume(conn: Any) -> str | None:
            row = conn.execute("SELECT * FROM approval_requests WHERE id = ?", (approval_id,)).fetchone()
            if row is None:
                return "Approval request not found."
            if row["tool_name"] != tool_name or row["args_hash"] != expected:
                return "Approval does not match this tool call's exact arguments."
            if row["status"] != "approved":
                return f"Approval is {row['status']}, not approved."
            if row["consumed_at"]:
                return "Approval was already used."
            if row["expires_at"] < now:
                conn.execute("UPDATE approval_requests SET status='expired' WHERE id=?", (approval_id,))
                return "Approval has expired."
            conn.execute("UPDATE approval_requests SET consumed_at=? WHERE id=?", (now, approval_id))
            return None

        problem = await self.db.atomic(_consume)
        if problem:
            raise PolicyDenied(problem, details={"approval_id": approval_id})

    async def expire_stale(self) -> int:
        return await self.db.execute(
            "UPDATE approval_requests SET status='expired', resolved_at=? WHERE status='pending' AND expires_at < ?",
            (now_iso(), now_iso()),
        )

    async def cancel_all_pending(self) -> int:
        return await self.db.execute(
            "UPDATE approval_requests SET status='cancelled', resolved_at=? WHERE status='pending'", (now_iso(),)
        )

    async def list(self, status: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        await self.expire_stale()
        if status:
            rows = await self.db.fetchall(
                "SELECT * FROM approval_requests WHERE status=? ORDER BY requested_at DESC LIMIT ?", (status, limit)
            )
        else:
            rows = await self.db.fetchall(
                "SELECT * FROM approval_requests ORDER BY requested_at DESC LIMIT ?", (limit,)
            )
        return [self._public(r) for r in rows]

    @staticmethod
    def _public(row: dict[str, Any]) -> dict[str, Any]:
        out = {k: v for k, v in row.items() if k not in ("args_hash",)}
        out["args"] = json.loads(out.pop("args_redacted_json"))
        return out
