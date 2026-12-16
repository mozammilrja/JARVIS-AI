from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from jarvis.app import svc_of

router = APIRouter(tags=["chat"])


class ConversationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Annotated[str, Field(max_length=200)] | None = None
    personality_preset: Annotated[str, Field(pattern=r"^[a-z_]{1,40}$")] = "jarvis_balanced"


class ConversationPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    is_pinned: bool | None = None
    is_archived: bool | None = None
    personality_preset: Annotated[str, Field(pattern=r"^[a-z_]{1,40}$")] | None = None


class MessageCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: Annotated[str, Field(min_length=1, max_length=32000)]
    model: Annotated[str, Field(max_length=200)] | None = None


@router.get("/conversations")
async def list_conversations(
    request: Request, include_archived: bool = False, q: Annotated[str | None, Query(max_length=200)] = None
) -> dict[str, Any]:
    return {"conversations": await svc_of(request).chat.list_conversations(include_archived, q)}


@router.post("/conversations", status_code=201)
async def create_conversation(body: ConversationCreate, request: Request) -> dict[str, Any]:
    return await svc_of(request).chat.create_conversation(body.title, body.personality_preset)


@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str, request: Request) -> dict[str, Any]:
    return await svc_of(request).chat.get_conversation(conversation_id)


@router.patch("/conversations/{conversation_id}")
async def patch_conversation(conversation_id: str, body: ConversationPatch, request: Request) -> dict[str, Any]:
    return await svc_of(request).chat.update_conversation(conversation_id, body.model_dump(exclude_none=True))


@router.delete("/conversations/{conversation_id}", status_code=204)
async def delete_conversation(conversation_id: str, request: Request) -> None:
    await svc_of(request).chat.delete_conversation(conversation_id)


@router.post("/conversations/{conversation_id}/messages", status_code=202)
async def send_message(conversation_id: str, body: MessageCreate, request: Request) -> dict[str, Any]:
    return await svc_of(request).chat.send_message(conversation_id, body.content, body.model)


@router.post("/conversations/{conversation_id}/cancel")
async def cancel(conversation_id: str, request: Request) -> dict[str, Any]:
    return {"cancelled": await svc_of(request).chat.cancel(conversation_id)}
