"""Long-term memory (MEMORY-001..013, SEC-014).

* Types: working (short-lived), episodic, semantic (facts + preferences), procedural.
* Writes refuse content containing secrets/payment data (SEC-014).
* Row, FTS (trigger) and vector are written/removed atomically (MEMORY-011).
* Retrieval: hybrid FTS5 + sqlite-vec fused with RRF; pinned memories always included
  in chat context (MEMORY-009).
* Proposals (MEMORY-010): extracted memories land as ``status='proposed'`` and are
  only used for context after the user accepts them.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from jarvis.db.database import Database
from jarvis.errors import NotFound, PolicyDenied
from jarvis.events.bus import EventBus
from jarvis.memory.retrieval import CANDIDATES, Embedder, blob_knn, find_sensitive, fts_query, rrf_merge, serialize_vec
from jarvis.util import new_id, now_iso

MemoryType = Literal["working", "episodic", "semantic", "procedural"]
WORKING_TTL = timedelta(hours=24)
EDITABLE = {"content", "summary", "importance", "is_pinned", "memory_type", "expires_at", "workspace_id"}


class MemoryService:
    def __init__(self, db: Database, bus: EventBus, embedder: Embedder) -> None:
        self.db = db
        self.bus = bus
        self.embedder = embedder

    # ---- write ----
    @staticmethod
    def _check_sensitive(*texts: str | None) -> None:
        kinds = sorted({k for t in texts if t for k in find_sensitive(t)})
        if kinds:
            raise PolicyDenied(
                "Memory content looks like a secret or payment data and was not stored.",
                details={"policy": "SEC-014", "kinds": kinds},
            )

    async def create(
        self,
        content: str,
        *,
        memory_type: MemoryType = "semantic",
        summary: str | None = None,
        importance: int = 5,
        is_pinned: bool = False,
        workspace_id: str | None = None,
        source_conversation_id: str | None = None,
        expires_at: str | None = None,
        confidence: float = 1.0,
        status: Literal["active", "proposed"] = "active",
    ) -> dict[str, Any]:
        content = content.strip()
        self._check_sensitive(content, summary)
        if memory_type == "working" and expires_at is None:
            expires_at = (datetime.now(UTC) + WORKING_TTL).isoformat()
        mid = new_id()
        now = now_iso()
        vecs = await self.embedder.embed([content])

        def tx(conn: sqlite3.Connection) -> None:
            conn.execute(
                "INSERT INTO memories(id, memory_type, content, summary, source_conversation_id, workspace_id,"
                " confidence, importance, is_pinned, expires_at, created_at, updated_at, status)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    mid,
                    memory_type,
                    content,
                    summary,
                    source_conversation_id,
                    workspace_id,
                    confidence,
                    importance,
                    int(is_pinned),
                    expires_at,
                    now,
                    now,
                    status,
                ),
            )
            if vecs and self.db.vector_mode:
                conn.execute(
                    "INSERT INTO memory_embeddings(memory_id, embedding) VALUES (?, ?)", (mid, serialize_vec(vecs[0]))
                )

        await self.db.atomic(tx)
        row = await self.get(mid)
        self.bus.publish("memory.updated", {"memory_id": mid, "action": "created", "status": status})
        return row

    async def get(self, mid: str) -> dict[str, Any]:
        row = await self.db.fetchone("SELECT * FROM memories WHERE id = ?", (mid,))
        if not row:
            raise NotFound("Memory not found.", details={"memory_id": mid})
        return _public(row)

    async def update(self, mid: str, changes: dict[str, Any]) -> dict[str, Any]:
        await self.get(mid)
        fields = {k: v for k, v in changes.items() if k in EDITABLE and v is not None}
        if "is_pinned" in fields:
            fields["is_pinned"] = int(bool(fields["is_pinned"]))
        self._check_sensitive(fields.get("content"), fields.get("summary"))
        vecs = await self.embedder.embed([fields["content"]]) if "content" in fields else None
        if not fields:
            return await self.get(mid)
        fields["updated_at"] = now_iso()

        def tx(conn: sqlite3.Connection) -> None:
            cols = ", ".join(f"{k} = ?" for k in fields)
            conn.execute(f"UPDATE memories SET {cols} WHERE id = ?", (*fields.values(), mid))  # noqa: S608 — keys allowlisted
            if "content" in fields and self.db.vector_mode:
                conn.execute("DELETE FROM memory_embeddings WHERE memory_id = ?", (mid,))
                if vecs:
                    conn.execute(
                        "INSERT INTO memory_embeddings(memory_id, embedding) VALUES (?, ?)",
                        (mid, serialize_vec(vecs[0])),
                    )

        await self.db.atomic(tx)
        self.bus.publish("memory.updated", {"memory_id": mid, "action": "updated"})
        return await self.get(mid)

    async def set_status(self, mid: str, status: Literal["active", "proposed"]) -> dict[str, Any]:
        await self.get(mid)
        await self.db.execute("UPDATE memories SET status = ?, updated_at = ? WHERE id = ?", (status, now_iso(), mid))
        self.bus.publish("memory.updated", {"memory_id": mid, "action": f"status:{status}"})
        return await self.get(mid)

    def _delete_ids_tx(self, ids: list[str]) -> Any:
        def tx(conn: sqlite3.Connection) -> int:
            n = 0
            for mid in ids:
                if self.db.vector_mode:
                    conn.execute("DELETE FROM memory_embeddings WHERE memory_id = ?", (mid,))
                n += conn.execute("DELETE FROM memories WHERE id = ?", (mid,)).rowcount
            return n

        return tx

    async def delete(self, mid: str) -> None:
        await self.get(mid)
        await self.db.atomic(self._delete_ids_tx([mid]))
        self.bus.publish("memory.updated", {"memory_id": mid, "action": "deleted"})

    async def purge_all(self) -> int:
        """Instant purge of every memory (MEMORY-012)."""
        ids = [r["id"] for r in await self.db.fetchall("SELECT id FROM memories")]
        n = int(await self.db.atomic(self._delete_ids_tx(ids)))
        self.bus.publish("memory.updated", {"action": "purged", "count": n})
        return n

    async def expire(self) -> int:
        """Retention: remove unpinned memories past ``expires_at`` (MEMORY-012)."""
        rows = await self.db.fetchall(
            "SELECT id FROM memories WHERE expires_at IS NOT NULL AND expires_at < ? AND is_pinned = 0", (now_iso(),)
        )
        if not rows:
            return 0
        return int(await self.db.atomic(self._delete_ids_tx([r["id"] for r in rows])))

    # ---- read ----
    async def list(
        self,
        *,
        memory_type: str | None = None,
        status: str = "active",
        workspace_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        where, params = ["status = ?"], [status]
        if memory_type:
            where.append("memory_type = ?")
            params.append(memory_type)
        if workspace_id:
            where.append("workspace_id = ?")
            params.append(workspace_id)
        rows = await self.db.fetchall(
            f"SELECT * FROM memories WHERE {' AND '.join(where)} "  # noqa: S608 — fixed clauses
            "ORDER BY is_pinned DESC, updated_at DESC LIMIT ? OFFSET ?",
            (*params, limit, offset),
        )
        return [_public(r) for r in rows]

    async def search(
        self,
        query: str,
        *,
        k: int = 8,
        memory_types: list[str] | None = None,
        workspace_id: str | None = None,
        include_proposed: bool = False,
    ) -> list[dict[str, Any]]:
        fts_ids: list[str] = []
        q = fts_query(query)
        if q:
            fts_ids = [
                r["memory_id"]
                for r in await self.db.fetchall(
                    "SELECT memory_id FROM memories_fts WHERE memories_fts MATCH ? ORDER BY bm25(memories_fts) LIMIT ?",
                    (q, CANDIDATES),
                )
            ]
        vec_ids: list[str] = []
        if self.db.vector_mode:
            vecs = await self.embedder.embed([query])
            if vecs and self.db.vector_mode == "blob":
                rows = await self.db.fetchall("SELECT memory_id, embedding FROM memory_embeddings")
                vec_ids = blob_knn([(r["memory_id"], r["embedding"]) for r in rows], vecs[0], CANDIDATES)
            elif vecs:
                vec_ids = [
                    r["memory_id"]
                    for r in await self.db.fetchall(
                        "SELECT memory_id FROM memory_embeddings WHERE embedding MATCH ? AND k = ? ORDER BY distance",
                        (serialize_vec(vecs[0]), CANDIDATES),
                    )
                ]
        fused = rrf_merge(fts_ids, vec_ids)
        if not fused:
            return []
        rows = {
            r["id"]: r
            for r in await self.db.fetchall(
                f"SELECT * FROM memories WHERE id IN ({','.join('?' * len(fused))})",  # noqa: S608 — placeholders only
                [i for i, _, _ in fused],
            )
        }
        out: list[dict[str, Any]] = []
        for mid, score, hits in fused:
            row = rows.get(mid)
            if row is None:
                continue
            if not include_proposed and row["status"] != "active":
                continue
            if memory_types and row["memory_type"] not in memory_types:
                continue
            if workspace_id and row["workspace_id"] not in (None, workspace_id):
                continue
            item = _public(row)
            item["score"] = round(score, 5)
            item["matched_by"] = [("fts", "vector")[h] for h in hits]
            out.append(item)
            if len(out) >= k:
                break
        return out

    async def context_for(self, query: str, *, k: int = 5) -> str:
        """Pinned + relevant active memories formatted for the system prompt."""
        pinned = await self.db.fetchall(
            "SELECT * FROM memories WHERE is_pinned = 1 AND status = 'active' ORDER BY importance DESC LIMIT 10"
        )
        relevant = await self.search(query, k=k) if query.strip() else []
        seen: set[str] = set()
        lines: list[str] = []
        for r in [*(_public(p) for p in pinned), *relevant]:
            if r["id"] in seen:
                continue
            seen.add(r["id"])
            lines.append(f"- [{r['memory_type']}] {r['content']}")
        return "\n".join(lines)

    async def export(self, fmt: Literal["json", "markdown"] = "json") -> str:
        rows = [_public(r) for r in await self.db.fetchall("SELECT * FROM memories ORDER BY created_at")]
        if fmt == "json":
            return json.dumps({"exported_at": now_iso(), "memories": rows}, ensure_ascii=False, indent=2)
        out = ["# JARVIS Memory Export", "", f"Exported: {now_iso()}", ""]
        for mtype in ("semantic", "procedural", "episodic", "working"):
            group = [r for r in rows if r["memory_type"] == mtype]
            if not group:
                continue
            out += [f"## {mtype.capitalize()}", ""]
            out += [f"- {'📌 ' if r['is_pinned'] else ''}{r['content']} _(status: {r['status']})_" for r in group]
            out.append("")
        return "\n".join(out)

    async def import_json(self, payload: dict[str, Any]) -> int:
        n = 0
        for m in payload.get("memories", []):
            if not isinstance(m, dict) or not str(m.get("content", "")).strip():
                continue
            await self.create(
                str(m["content"]),
                memory_type=m.get("memory_type", "semantic"),
                summary=m.get("summary"),
                importance=int(m.get("importance", 5)),
                is_pinned=bool(m.get("is_pinned", False)),
                status="active" if m.get("status", "active") == "active" else "proposed",
            )
            n += 1
        return n


def _public(row: dict[str, Any]) -> dict[str, Any]:
    out = dict(row)
    out["is_pinned"] = bool(out.get("is_pinned"))
    return out
