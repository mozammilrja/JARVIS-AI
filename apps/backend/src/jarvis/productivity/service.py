"""Personal productivity: tasks & reminders, notes (indexed into RAG), local calendar
with ICS import, focus mode and the personal daily briefing (PROD-001/003/004/006/007)."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import re
import sqlite3
from datetime import UTC, date, datetime, timedelta
from typing import Any

from jarvis.db.database import Database
from jarvis.desktop.platform import PlatformAdapter
from jarvis.errors import JarvisError, NotFound, ValidationFailed
from jarvis.events.bus import EventBus
from jarvis.memory.knowledge import KnowledgeService
from jarvis.security import safe_exec
from jarvis.system.monitor import SystemMonitor
from jarvis.util import new_id, now_iso

log = logging.getLogger(__name__)

TASK_FIELDS = {"title", "description", "status", "priority", "due_at", "remind_at"}
NOTE_FIELDS = {"title", "markdown_body", "tags", "is_pinned"}
EVENT_FIELDS = {"title", "starts_at", "ends_at", "all_day", "location", "description"}
REMINDER_POLL_S = 15.0


def _iso(value: str | None, field: str) -> str | None:
    if value is None:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationFailed(f"{field} must be an ISO-8601 timestamp.", details={"field": field}) from exc
    if dt.tzinfo is None:
        dt = dt.astimezone()  # interpret naive input as local time
    return dt.astimezone(UTC).isoformat()


# ---------------------------------------------------------------- ICS parsing
def _unfold(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.replace("\r\n", "\n").split("\n"):
        if raw.startswith((" ", "\t")) and lines:
            lines[-1] += raw[1:]
        elif raw:
            lines.append(raw)
    return lines


def _ics_unescape(v: str) -> str:
    return v.replace("\\n", "\n").replace("\\N", "\n").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\")


def _ics_dt(value: str, params: str) -> tuple[str, bool]:
    if "VALUE=DATE" in params or re.fullmatch(r"\d{8}", value):
        d = datetime.strptime(value[:8], "%Y%m%d").replace(tzinfo=UTC)
        return d.isoformat(), True
    if value.endswith("Z"):
        return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC).isoformat(), False
    local = datetime.strptime(value[:15], "%Y%m%dT%H%M%S")
    return local.astimezone().astimezone(UTC).isoformat(), False  # floating / TZID → local time


def parse_ics(text: str, limit: int = 5000) -> list[dict[str, Any]]:
    """Minimal RFC 5545 VEVENT reader (no recurrence expansion)."""
    events: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    for line in _unfold(text):
        if line == "BEGIN:VEVENT":
            cur = {}
            continue
        if line == "END:VEVENT":
            if cur and cur.get("starts_at") and cur.get("title"):
                events.append(cur)
                if len(events) >= limit:
                    break
            cur = None
            continue
        if cur is None or ":" not in line:
            continue
        head, value = line.split(":", 1)
        name, _, params = head.partition(";")
        name = name.upper()
        if name == "SUMMARY":
            cur["title"] = _ics_unescape(value)[:300]
        elif name == "DTSTART":
            cur["starts_at"], cur["all_day"] = _ics_dt(value, params)
        elif name == "DTEND":
            cur["ends_at"], _ = _ics_dt(value, params)
        elif name == "LOCATION":
            cur["location"] = _ics_unescape(value)[:300]
        elif name == "DESCRIPTION":
            cur["description"] = _ics_unescape(value)[:4000]
        elif name == "UID":
            cur["external_uid"] = value[:300]
    return events


class ProductivityService:
    def __init__(
        self,
        db: Database,
        bus: EventBus,
        platform: PlatformAdapter,
        knowledge: KnowledgeService,
        monitor: SystemMonitor,
    ) -> None:
        self.db = db
        self.bus = bus
        self.platform = platform
        self.knowledge = knowledge
        self.monitor = monitor
        self._reminder_task: asyncio.Task[None] | None = None
        self._focus: dict[str, Any] | None = None
        self._focus_task: asyncio.Task[None] | None = None

    # ------------------------------------------------------------ tasks
    async def list_tasks(self, status: str | None = None) -> list[dict[str, Any]]:
        if status:
            return await self.db.fetchall(
                "SELECT * FROM tasks_reminders WHERE status = ? ORDER BY due_at IS NULL, due_at, priority", (status,)
            )
        return await self.db.fetchall(
            "SELECT * FROM tasks_reminders ORDER BY status = 'done', due_at IS NULL, due_at, priority"
        )

    async def get_task(self, tid: str) -> dict[str, Any]:
        row = await self.db.fetchone("SELECT * FROM tasks_reminders WHERE id = ?", (tid,))
        if not row:
            raise NotFound("Task not found.", details={"task_id": tid})
        return row

    async def create_task(self, data: dict[str, Any]) -> dict[str, Any]:
        tid, now = new_id(), now_iso()
        await self.db.execute(
            "INSERT INTO tasks_reminders(id, title, description, status, priority, due_at, remind_at, created_at,"
            " updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (
                tid,
                data["title"],
                data.get("description", ""),
                data.get("status", "todo"),
                data.get("priority", 2),
                _iso(data.get("due_at"), "due_at"),
                _iso(data.get("remind_at"), "remind_at"),
                now,
                now,
            ),
        )
        self.bus.publish("productivity.task.updated", {"task_id": tid, "action": "created"})
        return await self.get_task(tid)

    async def update_task(self, tid: str, changes: dict[str, Any]) -> dict[str, Any]:
        await self.get_task(tid)
        fields = {k: v for k, v in changes.items() if k in TASK_FIELDS}
        for k in ("due_at", "remind_at"):
            if k in fields:
                fields[k] = _iso(fields[k], k)
        if "remind_at" in fields:
            fields["reminded_at"] = None  # re-arm
        if not fields:
            return await self.get_task(tid)
        fields["updated_at"] = now_iso()
        cols = ", ".join(f"{k} = ?" for k in fields)
        await self.db.execute(f"UPDATE tasks_reminders SET {cols} WHERE id = ?", (*fields.values(), tid))  # noqa: S608
        self.bus.publish("productivity.task.updated", {"task_id": tid, "action": "updated"})
        return await self.get_task(tid)

    async def delete_task(self, tid: str) -> None:
        await self.get_task(tid)
        await self.db.execute("DELETE FROM tasks_reminders WHERE id = ?", (tid,))
        self.bus.publish("productivity.task.updated", {"task_id": tid, "action": "deleted"})

    async def fire_due_reminders(self) -> list[dict[str, Any]]:
        due = await self.db.fetchall(
            "SELECT * FROM tasks_reminders WHERE remind_at IS NOT NULL AND remind_at <= ? AND reminded_at IS NULL"
            " AND status != 'done'",
            (now_iso(),),
        )
        for t in due:
            await self.db.execute("UPDATE tasks_reminders SET reminded_at = ? WHERE id = ?", (now_iso(), t["id"]))
            self.bus.publish("productivity.reminder.due", {"task_id": t["id"], "title": t["title"]})
            if not (self._focus and self._focus.get("mute_notifications")):
                with contextlib.suppress(JarvisError):
                    await self.platform.notify("Reminder", t["title"])
        return due

    async def _reminder_loop(self) -> None:
        while True:
            try:
                await self.fire_due_reminders()
            except Exception:
                log.exception("reminder loop error")
            await asyncio.sleep(REMINDER_POLL_S)

    async def start(self) -> None:
        if self._reminder_task is None:
            self._reminder_task = asyncio.create_task(self._reminder_loop())

    async def stop(self) -> None:
        for t in (self._reminder_task, self._focus_task):
            if t:
                t.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await t
        self._reminder_task = None

    # ------------------------------------------------------------ notes
    async def list_notes(self, q: str | None = None) -> list[dict[str, Any]]:
        if q:
            like = f"%{q}%"
            rows = await self.db.fetchall(
                "SELECT * FROM notes WHERE title LIKE ? OR markdown_body LIKE ?"
                " ORDER BY is_pinned DESC, updated_at DESC",
                (like, like),
            )
        else:
            rows = await self.db.fetchall("SELECT * FROM notes ORDER BY is_pinned DESC, updated_at DESC")
        return [_note(r) for r in rows]

    async def get_note(self, nid: str) -> dict[str, Any]:
        row = await self.db.fetchone("SELECT * FROM notes WHERE id = ?", (nid,))
        if not row:
            raise NotFound("Note not found.", details={"note_id": nid})
        return _note(row)

    async def create_note(self, data: dict[str, Any]) -> dict[str, Any]:
        nid, now = new_id(), now_iso()
        await self.db.execute(
            "INSERT INTO notes(id, title, markdown_body, tags_json, is_pinned, created_at, updated_at)"
            " VALUES (?,?,?,?,?,?,?)",
            (nid, data["title"], data.get("markdown_body", ""), json.dumps(data.get("tags", [])),
             int(bool(data.get("is_pinned", False))), now, now),
        )  # fmt: skip
        note = await self.get_note(nid)
        await self._index_note(note)
        return note

    async def update_note(self, nid: str, changes: dict[str, Any]) -> dict[str, Any]:
        await self.get_note(nid)
        fields = {k: v for k, v in changes.items() if k in NOTE_FIELDS}
        if "tags" in fields:
            fields["tags_json"] = json.dumps(fields.pop("tags"))
        if "is_pinned" in fields:
            fields["is_pinned"] = int(bool(fields["is_pinned"]))
        if fields:
            fields["updated_at"] = now_iso()
            cols = ", ".join(f"{k} = ?" for k in fields)
            await self.db.execute(f"UPDATE notes SET {cols} WHERE id = ?", (*fields.values(), nid))  # noqa: S608
        note = await self.get_note(nid)
        await self._index_note(note)
        return note

    async def delete_note(self, nid: str) -> None:
        await self.get_note(nid)
        await self.db.execute("DELETE FROM notes WHERE id = ?", (nid,))
        doc = await self.db.fetchone("SELECT id FROM knowledge_documents WHERE source_path = ?", (f"note://{nid}",))
        if doc:
            await self.knowledge.delete_document(doc["id"])

    async def _index_note(self, note: dict[str, Any]) -> None:
        """Notes are first-class RAG documents (PROD-004)."""
        await self.knowledge.index_text(
            f"note://{note['id']}", note["title"], f"# {note['title']}\n\n{note['markdown_body']}", "note"
        )

    # ------------------------------------------------------------ calendar
    async def list_events(self, start: str | None = None, end: str | None = None) -> list[dict[str, Any]]:
        start = _iso(start, "start") or "0000"
        end = _iso(end, "end") or "9999"
        rows = await self.db.fetchall(
            "SELECT * FROM calendar_events WHERE starts_at < ? AND coalesce(ends_at, starts_at) >= ?"
            " ORDER BY starts_at",
            (end, start),
        )
        return [r | {"all_day": bool(r["all_day"])} for r in rows]

    async def create_event(self, data: dict[str, Any]) -> dict[str, Any]:
        eid, now = new_id(), now_iso()
        starts = _iso(data["starts_at"], "starts_at")
        ends = _iso(data.get("ends_at"), "ends_at")
        if ends and starts and ends < starts:
            raise ValidationFailed("Event cannot end before it starts.")
        await self.db.execute(
            "INSERT INTO calendar_events(id, title, starts_at, ends_at, all_day, location, description, source,"
            " created_at, updated_at) VALUES (?,?,?,?,?,?,?,'local',?,?)",
            (eid, data["title"], starts, ends, int(bool(data.get("all_day", False))), data.get("location"),
             data.get("description", ""), now, now),
        )  # fmt: skip
        return await self._event(eid)

    async def _event(self, eid: str) -> dict[str, Any]:
        row = await self.db.fetchone("SELECT * FROM calendar_events WHERE id = ?", (eid,))
        if not row:
            raise NotFound("Event not found.", details={"event_id": eid})
        return row | {"all_day": bool(row["all_day"])}

    async def update_event(self, eid: str, changes: dict[str, Any]) -> dict[str, Any]:
        await self._event(eid)
        fields = {k: v for k, v in changes.items() if k in EVENT_FIELDS}
        for k in ("starts_at", "ends_at"):
            if k in fields:
                fields[k] = _iso(fields[k], k)
        if "all_day" in fields:
            fields["all_day"] = int(bool(fields["all_day"]))
        if fields:
            fields["updated_at"] = now_iso()
            cols = ", ".join(f"{k} = ?" for k in fields)
            await self.db.execute(f"UPDATE calendar_events SET {cols} WHERE id = ?", (*fields.values(), eid))  # noqa: S608
        return await self._event(eid)

    async def delete_event(self, eid: str) -> None:
        await self._event(eid)
        await self.db.execute("DELETE FROM calendar_events WHERE id = ?", (eid,))

    async def import_ics(self, text: str) -> dict[str, int]:
        events = await asyncio.to_thread(parse_ics, text)
        now = now_iso()

        def tx(conn: sqlite3.Connection) -> dict[str, int]:
            inserted = updated = 0
            for e in events:
                uid = e.get("external_uid") or f"{e['title']}|{e['starts_at']}"
                cur = conn.execute(
                    "INSERT INTO calendar_events(id, title, starts_at, ends_at, all_day, location, description,"
                    " source, external_uid, created_at, updated_at) VALUES (?,?,?,?,?,?,?,'ics',?,?,?)"
                    " ON CONFLICT(source, external_uid) DO UPDATE SET title=excluded.title,"
                    " starts_at=excluded.starts_at, ends_at=excluded.ends_at, location=excluded.location,"
                    " description=excluded.description, updated_at=excluded.updated_at",
                    (new_id(), e["title"], e["starts_at"], e.get("ends_at"), int(e.get("all_day", False)),
                     e.get("location"), e.get("description", ""), uid, now, now),
                )  # fmt: skip
                if cur.rowcount:
                    exists = conn.execute(
                        "SELECT created_at FROM calendar_events WHERE source='ics' AND external_uid = ?", (uid,)
                    ).fetchone()
                    if exists and exists[0] == now:
                        inserted += 1
                    else:
                        updated += 1
            return {"parsed": len(events), "inserted": inserted, "updated": updated}

        return dict(await self.db.atomic(tx))

    # ------------------------------------------------------------ focus mode
    def focus_status(self) -> dict[str, Any]:
        if not self._focus:
            return {"active": False}
        remaining = max(0, int(self._focus["ends_ts"] - datetime.now(UTC).timestamp()))
        return {"active": True, "remaining_s": remaining} | {k: v for k, v in self._focus.items() if k != "ends_ts"}

    async def _set_dnd(self, enabled: bool) -> bool:
        try:
            res = await safe_exec.run(
                ["gsettings", "set", "org.gnome.desktop.notifications", "show-banners", "false" if enabled else "true"]
            )
        except JarvisError:
            return False
        return res.returncode == 0

    async def start_focus(self, minutes: int, label: str, mute_notifications: bool) -> dict[str, Any]:
        if self._focus:
            await self.stop_focus(completed=False)
        dnd = await self._set_dnd(True) if mute_notifications else False
        ends = datetime.now(UTC) + timedelta(minutes=minutes)
        self._focus = {
            "label": label,
            "minutes": minutes,
            "started_at": now_iso(),
            "ends_at": ends.isoformat(),
            "ends_ts": ends.timestamp(),
            "mute_notifications": mute_notifications,
            "system_dnd": dnd,
        }
        self._focus_task = asyncio.create_task(self._focus_timer(minutes * 60))
        status = self.focus_status()
        self.bus.publish("productivity.focus.started", status)
        return status

    async def _focus_timer(self, seconds: float) -> None:
        await asyncio.sleep(seconds)
        await self.stop_focus(completed=True, from_timer=True)

    async def stop_focus(self, completed: bool = False, from_timer: bool = False) -> dict[str, Any]:
        focus, self._focus = self._focus, None
        if focus and focus.get("system_dnd"):
            await self._set_dnd(False)
        if self._focus_task and not from_timer:
            self._focus_task.cancel()
        self._focus_task = None
        if focus:
            self.bus.publish("productivity.focus.ended", {"label": focus["label"], "completed": completed})
            if completed:
                with contextlib.suppress(JarvisError):
                    await self.platform.notify("Focus session complete", focus["label"])
        return {"active": False}

    # ------------------------------------------------------------ briefing
    async def daily_briefing(self) -> dict[str, Any]:
        """Deterministic personal briefing from local data (PROD-006); no LLM required."""
        today = date.today()
        start = datetime.combine(today, datetime.min.time()).astimezone()
        end = start + timedelta(days=1)
        events = await self.list_events(start.isoformat(), end.isoformat())
        open_tasks = await self.db.fetchall(
            "SELECT * FROM tasks_reminders WHERE status != 'done' AND (due_at IS NULL OR due_at < ?)"
            " ORDER BY due_at IS NULL, due_at, priority LIMIT 15",
            (end.astimezone(UTC).isoformat(),),
        )
        overdue = [t for t in open_tasks if t["due_at"] and t["due_at"] < now_iso()]
        metrics = self.monitor.latest or await asyncio.to_thread(self.monitor.sample)
        alerts = await self.db.fetchall(
            "SELECT message AS title, severity FROM system_alerts WHERE is_acknowledged = 0"
            " ORDER BY created_at DESC LIMIT 5"
        )
        intel = await self.db.fetchall(
            "SELECT title, canonical_url, relevance_score FROM intel_items WHERE is_read = 0"
            " ORDER BY relevance_score DESC, published_at DESC LIMIT 5"
        )
        lines = [f"# Daily Briefing — {today.strftime('%A, %d %B %Y')}", "", "## Agenda"]
        lines += [f"- {e['starts_at'][11:16] if not e['all_day'] else 'All day'} — {e['title']}" for e in events] or [
            "- Nothing scheduled."
        ]
        lines += ["", "## Tasks"]
        lines += [f"- {'⚠️ overdue · ' if t in overdue else ''}{t['title']} (P{t['priority']})" for t in open_tasks] or [
            "- No open tasks."
        ]
        lines += ["", "## System"]
        if metrics:
            lines.append(
                f"- CPU {metrics.get('cpu_percent', 0):.0f}% · RAM {metrics.get('ram_percent', 0):.0f}%"
                f" · Disk {metrics.get('disk_used_percent', 0):.0f}%"
            )
        lines += [f"- Alert ({a['severity']}): {a['title']}" for a in alerts] or ["- No active alerts."]
        if intel:
            lines += ["", "## Tech news"]
            lines += [f"- [{i['title']}]({i['canonical_url']})" for i in intel]
        markdown = "\n".join(lines)
        bid = new_id()
        await self.db.execute(
            "INSERT INTO intel_briefings(id, briefing_type, title, markdown_content, item_ids_json, created_at)"
            " VALUES (?,?,?,?,?,?)",
            (bid, "personal_daily", f"Daily Briefing {today.isoformat()}", markdown, "[]", now_iso()),
        )
        return {
            "id": bid,
            "markdown": markdown,
            "events": events,
            "tasks": open_tasks,
            "overdue_count": len(overdue),
            "alerts": alerts,
            "intel": intel,
        }


def _note(row: dict[str, Any]) -> dict[str, Any]:
    out = dict(row)
    out["tags"] = json.loads(out.pop("tags_json") or "[]")
    out["is_pinned"] = bool(out["is_pinned"])
    return out
