"""Authenticated voice commands. No endpoint accepts file paths or raw microphone data."""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Request

from jarvis.app import svc_of
from jarvis.voice import models, pipewire
from jarvis.voice.models import VoiceProfile
from jarvis.voice.service import Control

router = APIRouter(prefix="/voice", tags=["voice"])


@router.get("/status")
async def status(request: Request) -> dict[str, Any]:
    voice = svc_of(request).voice
    devices, installed = await asyncio.gather(pipewire.devices(), asyncio.to_thread(models.inventory, voice.root))
    return {**voice.status(), "devices": devices, "models": installed}


@router.post("/control")
async def control(request: Request, body: Control) -> dict[str, Any]:
    return await svc_of(request).voice.control(body)


@router.get("/profiles")
async def profiles(request: Request) -> dict[str, list[VoiceProfile]]:
    return {"profiles": await svc_of(request).voice.profiles()}


@router.post("/profiles", status_code=201)
async def profile(request: Request, body: VoiceProfile) -> VoiceProfile:
    return await svc_of(request).voice.save(body)
