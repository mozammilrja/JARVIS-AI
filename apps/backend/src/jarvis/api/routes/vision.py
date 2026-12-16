from __future__ import annotations

import asyncio
import base64
import hashlib
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from jarvis.app import svc_of
from jarvis.errors import NotFound, ValidationFailed
from jarvis.util import new_id
from jarvis.vision.service import Excluded, purge, thumbnail, upload

router = APIRouter(prefix="/vision", tags=["vision"])


class Capture(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    capture_mode: Literal["upload", "fullscreen", "region", "window"]
    image: str = Field(default="", max_length=1900000)
    model: str = Field(default="", max_length=160)
    retain_days: int = Field(default=0, ge=0, le=30)


@router.post("/capture")
async def capture(body: Capture, request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    if body.capture_mode != "upload":
        await svc.audit.record(
            correlation_id=new_id(),
            actor="user",
            event_type="vision.capture.blocked",
            risk_tier="medium",
            outcome="denied",
            details={"reason": "unverified_window"},
        )
        raise Excluded("Cannot verify the selected application. Choose an image instead.")
    try:
        data = base64.b64decode(body.image, validate=True)
    except ValueError as exc:
        raise ValidationFailed("Invalid image encoding.") from exc
    if not data:
        raise ValidationFailed("Select an image.")
    marker = upload.set(data)
    try:
        result = await svc.executor.execute(
            "vision.run_ocr",
            {"digest": hashlib.sha256(data).hexdigest(), "model": body.model, "retain_days": body.retain_days},
            actor="user:vision",
        )
        return result["result"]
    finally:
        upload.reset(marker)


@router.get("/captures")
async def history(request: Request) -> dict[str, Any]:
    svc = svc_of(request)
    await purge(svc)
    rows = await svc.db.fetchall(
        "SELECT id,ocr_text,analysis_summary,created_at,expires_at FROM screen_captures "
        "WHERE was_excluded=0 ORDER BY created_at DESC LIMIT 50"
    )
    for row in rows:
        row["preview"] = await asyncio.to_thread(thumbnail, svc.settings.data_dir, row["id"])
    return {"captures": rows}


@router.delete("/captures/{capture_id}", status_code=204)
async def delete(capture_id: UUID, request: Request) -> Response:
    if not await purge(svc_of(request), identifier=str(capture_id)):
        raise NotFound("Capture not found.")
    return Response(status_code=204)


@router.delete("/captures", status_code=204)
async def wipe(request: Request) -> Response:
    await purge(svc_of(request), wipe=True)
    return Response(status_code=204)
