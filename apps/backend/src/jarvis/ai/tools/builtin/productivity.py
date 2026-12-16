"""Productivity & intel tools (TOOL-REGISTRY.md §4.3 personal / tech_intel)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from jarvis.ai.prompts import wrap_untrusted
from jarvis.ai.tools.context import ToolContext
from jarvis.ai.tools.registry import RiskTier, ToolRegistry, ToolSpec

Strict = ConfigDict(extra="forbid", strict=True)
Iso = Annotated[str, Field(max_length=40, description="ISO-8601 timestamp, e.g. 2026-12-16T18:00:00")]


class TasksListArgs(BaseModel):
    model_config = Strict
    status: Literal["todo", "in_progress", "done", "snoozed"] | None = None


class TaskCreateArgs(BaseModel):
    model_config = Strict
    title: Annotated[str, Field(min_length=1, max_length=300)]
    description: Annotated[str, Field(max_length=2000)] = ""
    priority: Annotated[int, Field(ge=1, le=4)] = 2
    due_at: Iso | None = None
    remind_at: Iso | None = None


class TaskCompleteArgs(BaseModel):
    model_config = Strict
    task_id: Annotated[str, Field(min_length=1, max_length=64)]


class NotesListArgs(BaseModel):
    model_config = Strict
    query: Annotated[str, Field(max_length=200)] = ""


class NoteReadArgs(BaseModel):
    model_config = Strict
    note_id: Annotated[str, Field(min_length=1, max_length=64)]


class NoteCreateArgs(BaseModel):
    model_config = Strict
    title: Annotated[str, Field(min_length=1, max_length=300)]
    markdown_body: Annotated[str, Field(max_length=20000)] = ""
    tags: Annotated[list[Annotated[str, Field(max_length=40)]], Field(max_length=10)] = []


class CalendarReadArgs(BaseModel):
    model_config = Strict
    start: Iso | None = None
    end: Iso | None = None


class FocusArgs(BaseModel):
    model_config = Strict
    action: Literal["start", "stop"]
    minutes: Annotated[int, Field(ge=1, le=240)] = 25
    label: Annotated[str, Field(max_length=100)] = "Focus"


class IntelQueryArgs(BaseModel):
    model_config = Strict
    query: Annotated[str, Field(max_length=200)] = ""
    category: Annotated[str, Field(max_length=40)] | None = None
    limit: Annotated[int, Field(ge=1, le=30)] = 10


class NoArgs(BaseModel):
    model_config = Strict


def _p(ctx: ToolContext) -> Any:
    return ctx.services.productivity


async def _tasks_list(a: TasksListArgs, ctx: ToolContext) -> dict[str, Any]:
    tasks = await _p(ctx).list_tasks(a.status)
    return {"tasks": [{k: t[k] for k in ("id", "title", "status", "priority", "due_at", "remind_at")} for t in tasks]}


async def _task_create(a: TaskCreateArgs, ctx: ToolContext) -> dict[str, Any]:
    t = await _p(ctx).create_task(a.model_dump())
    return {"task_id": t["id"], "title": t["title"], "due_at": t["due_at"], "remind_at": t["remind_at"]}


async def _task_complete(a: TaskCompleteArgs, ctx: ToolContext) -> dict[str, Any]:
    t = await _p(ctx).update_task(a.task_id, {"status": "done"})
    return {"task_id": t["id"], "status": t["status"]}


async def _notes_list(a: NotesListArgs, ctx: ToolContext) -> dict[str, Any]:
    notes = await _p(ctx).list_notes(a.query or None)
    return {"notes": [{"id": n["id"], "title": n["title"], "tags": n["tags"]} for n in notes[:50]]}


async def _note_read(a: NoteReadArgs, ctx: ToolContext) -> dict[str, Any]:
    n = await _p(ctx).get_note(a.note_id)
    return {"id": n["id"], "title": n["title"], "markdown_body": n["markdown_body"]}


async def _note_create(a: NoteCreateArgs, ctx: ToolContext) -> dict[str, Any]:
    n = await _p(ctx).create_note(a.model_dump())
    return {"note_id": n["id"], "title": n["title"]}


async def _calendar_read(a: CalendarReadArgs, ctx: ToolContext) -> dict[str, Any]:
    events = await _p(ctx).list_events(a.start, a.end)
    return {
        "events": [
            {
                "title": wrap_untrusted(e["title"]) if e["source"] == "ics" else e["title"],
                "starts_at": e["starts_at"],
                "ends_at": e["ends_at"],
                "location": e["location"],
            }
            for e in events[:100]
        ]
    }


async def _focus(a: FocusArgs, ctx: ToolContext) -> dict[str, Any]:
    if a.action == "stop":
        return dict(await _p(ctx).stop_focus())
    return dict(await _p(ctx).start_focus(a.minutes, a.label, True))


async def _intel_query(a: IntelQueryArgs, ctx: ToolContext) -> dict[str, Any]:
    items = await ctx.services.intel.list_items(q=a.query or None, category=a.category, limit=a.limit)
    return {
        "items": [
            {
                "title": wrap_untrusted(i["title"]),
                "url": i["canonical_url"],
                "source": i["source_name"],
                "summary": wrap_untrusted((i["ai_summary"] or i["summary_raw"] or "")[:600]),
            }
            for i in items
        ],
        "note": "Cite the url for every item you mention.",
    }


async def _intel_briefing(_: NoArgs, ctx: ToolContext) -> dict[str, Any]:
    b = await ctx.services.intel.tech_briefing()
    return {"briefing_id": b["id"], "markdown": wrap_untrusted(b["markdown"])}


async def _intel_sync(_: NoArgs, ctx: ToolContext) -> dict[str, Any]:
    return dict(await ctx.services.intel.sync(force=False))


def register_productivity_tools(reg: ToolRegistry) -> None:
    T = RiskTier
    specs = [
        ToolSpec("productivity.tasks_list", "List the user's tasks and reminders.", T.LOW, "POL-01",
                 TasksListArgs, _tasks_list, is_read_only=True),
        ToolSpec("productivity.tasks_create", "Create a task, optionally with a due date and a desktop reminder.",
                 T.MEDIUM, "POL-06", TaskCreateArgs, _task_create),
        ToolSpec("productivity.tasks_complete", "Mark a task as done.", T.MEDIUM, "POL-06",
                 TaskCompleteArgs, _task_complete),
        ToolSpec("productivity.notes_list", "List or search the user's notes.", T.LOW, "POL-01",
                 NotesListArgs, _notes_list, is_read_only=True),
        ToolSpec("productivity.notes_read", "Read one note by id.", T.LOW, "POL-01",
                 NoteReadArgs, _note_read, is_read_only=True),
        ToolSpec("productivity.notes_create", "Create a Markdown note (indexed for later search).", T.MEDIUM,
                 "POL-06", NoteCreateArgs, _note_create),
        ToolSpec("productivity.calendar_read", "Read calendar events in a time range.", T.LOW, "POL-01",
                 CalendarReadArgs, _calendar_read, is_read_only=True, produces_untrusted=True),
        ToolSpec("productivity.focus_mode", "Start or stop a focus session (mutes desktop notifications).",
                 T.MEDIUM, "POL-05", FocusArgs, _focus),
        ToolSpec("intel.query_items", "Search collected tech news, GitHub projects and CVEs.", T.LOW, "POL-01",
                 IntelQueryArgs, _intel_query, is_read_only=True, produces_untrusted=True),
        ToolSpec("intel.compile_briefing", "Compile today's technology briefing from collected items.", T.LOW,
                 "POL-01", NoArgs, _intel_briefing, produces_untrusted=True),
        ToolSpec("intel.sync_sources", "Fetch new items from the user's enabled news sources.", T.LOW, "POL-01",
                 NoArgs, _intel_sync, produces_untrusted=True, timeout_seconds=120),
    ]  # fmt: skip
    for s in specs:
        reg.register(s)
