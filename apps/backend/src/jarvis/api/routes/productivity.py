"""Productivity endpoints (OPENAPI.yaml: /productivity/*)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from jarvis.app import svc_of

router = APIRouter(tags=["productivity"])

Title = Annotated[str, Field(min_length=1, max_length=300)]
Ts = Annotated[str, Field(max_length=40)]


class TaskIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title
    description: Annotated[str, Field(max_length=4000)] = ""
    status: Literal["todo", "in_progress", "done", "snoozed"] = "todo"
    priority: Annotated[int, Field(ge=1, le=4)] = 2
    due_at: Ts | None = None
    remind_at: Ts | None = None


class TaskPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title | None = None
    description: Annotated[str, Field(max_length=4000)] | None = None
    status: Literal["todo", "in_progress", "done", "snoozed"] | None = None
    priority: Annotated[int, Field(ge=1, le=4)] | None = None
    due_at: Ts | None = None
    remind_at: Ts | None = None


@router.get("/productivity/tasks")
async def list_tasks(
    request: Request, status: Annotated[str | None, Query(pattern="^(todo|in_progress|done|snoozed)$")] = None
) -> dict[str, Any]:
    return {"tasks": await svc_of(request).productivity.list_tasks(status)}


@router.post("/productivity/tasks", status_code=201)
async def create_task(body: TaskIn, request: Request) -> dict[str, Any]:
    return await svc_of(request).productivity.create_task(body.model_dump())


@router.patch("/productivity/tasks/{task_id}")
async def patch_task(task_id: str, body: TaskPatch, request: Request) -> dict[str, Any]:
    return await svc_of(request).productivity.update_task(task_id, body.model_dump(exclude_unset=True))


@router.delete("/productivity/tasks/{task_id}", status_code=204)
async def delete_task(task_id: str, request: Request) -> Response:
    await svc_of(request).productivity.delete_task(task_id)
    return Response(status_code=204)


class NoteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title
    markdown_body: Annotated[str, Field(max_length=200_000)] = ""
    tags: Annotated[list[Annotated[str, Field(max_length=40)]], Field(max_length=20)] = []
    is_pinned: bool = False


class NotePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title | None = None
    markdown_body: Annotated[str, Field(max_length=200_000)] | None = None
    tags: Annotated[list[Annotated[str, Field(max_length=40)]], Field(max_length=20)] | None = None
    is_pinned: bool | None = None


@router.get("/productivity/notes")
async def list_notes(request: Request, q: Annotated[str | None, Query(max_length=200)] = None) -> dict[str, Any]:
    return {"notes": await svc_of(request).productivity.list_notes(q)}


@router.post("/productivity/notes", status_code=201)
async def create_note(body: NoteIn, request: Request) -> dict[str, Any]:
    return await svc_of(request).productivity.create_note(body.model_dump())


@router.get("/productivity/notes/{note_id}")
async def get_note(note_id: str, request: Request) -> dict[str, Any]:
    return await svc_of(request).productivity.get_note(note_id)


@router.patch("/productivity/notes/{note_id}")
async def patch_note(note_id: str, body: NotePatch, request: Request) -> dict[str, Any]:
    return await svc_of(request).productivity.update_note(note_id, body.model_dump(exclude_none=True))


@router.delete("/productivity/notes/{note_id}", status_code=204)
async def delete_note(note_id: str, request: Request) -> Response:
    await svc_of(request).productivity.delete_note(note_id)
    return Response(status_code=204)


class EventIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title
    starts_at: Ts
    ends_at: Ts | None = None
    all_day: bool = False
    location: Annotated[str, Field(max_length=300)] | None = None
    description: Annotated[str, Field(max_length=4000)] = ""


class EventPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title | None = None
    starts_at: Ts | None = None
    ends_at: Ts | None = None
    all_day: bool | None = None
    location: Annotated[str, Field(max_length=300)] | None = None
    description: Annotated[str, Field(max_length=4000)] | None = None


@router.get("/productivity/calendar")
async def list_events(
    request: Request,
    start: Annotated[str | None, Query(max_length=40)] = None,
    end: Annotated[str | None, Query(max_length=40)] = None,
) -> dict[str, Any]:
    return {"events": await svc_of(request).productivity.list_events(start, end)}


@router.post("/productivity/calendar", status_code=201)
async def create_event(body: EventIn, request: Request) -> dict[str, Any]:
    return await svc_of(request).productivity.create_event(body.model_dump())


@router.patch("/productivity/calendar/{event_id}")
async def patch_event(event_id: str, body: EventPatch, request: Request) -> dict[str, Any]:
    return await svc_of(request).productivity.update_event(event_id, body.model_dump(exclude_none=True))


@router.delete("/productivity/calendar/{event_id}", status_code=204)
async def delete_event(event_id: str, request: Request) -> Response:
    await svc_of(request).productivity.delete_event(event_id)
    return Response(status_code=204)


class IcsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ics: Annotated[str, Field(min_length=10, max_length=1_500_000)]


@router.post("/productivity/calendar/import")
async def import_ics(body: IcsIn, request: Request) -> dict[str, Any]:
    return await svc_of(request).productivity.import_ics(body.ics)


class FocusIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    minutes: Annotated[int, Field(ge=1, le=240)] = 25
    label: Annotated[str, Field(max_length=100)] = "Focus"
    mute_notifications: bool = True


@router.get("/productivity/focus")
async def focus_status(request: Request) -> dict[str, Any]:
    return svc_of(request).productivity.focus_status()


@router.post("/productivity/focus")
async def focus_start(body: FocusIn, request: Request) -> dict[str, Any]:
    return await svc_of(request).productivity.start_focus(body.minutes, body.label, body.mute_notifications)


@router.delete("/productivity/focus")
async def focus_stop(request: Request) -> dict[str, Any]:
    return await svc_of(request).productivity.stop_focus()


@router.post("/productivity/briefing")
async def briefing(request: Request) -> dict[str, Any]:
    return await svc_of(request).productivity.daily_briefing()
