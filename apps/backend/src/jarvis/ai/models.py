"""Model selection & lifecycle (MODEL-ROUTING.md, AI-006, PERF-008).

Default chat model comes from app_settings ``ai.default_chat_model``; otherwise the
hardware-aware recommendation picks the largest installed preferred model that fits
the detected VRAM/RAM budget. Models unload after ``ai.keep_alive`` idle time.
"""

from __future__ import annotations

import json
from typing import Any

import psutil

from jarvis.ai.providers.base import LLMProvider, ModelInfo
from jarvis.db.database import Database
from jarvis.errors import ProviderOffline
from jarvis.util import now_iso

# Preference order with approximate loaded size in MB (measured in POC-05 where available).
PREFERRED = [
    ("qwen2.5:7b", 4700),
    ("llama3.1:8b", 4900),
    ("qwen2.5:3b", 2063),
    ("llama3.2:3b", 2000),
    ("qwen2.5:1.5b", 1115),
    ("llama3.2:1b", 1300),
]
EMBEDDING_PREFERRED = ["nomic-embed-text", "mxbai-embed-large"]


class ModelService:
    def __init__(self, db: Database, provider: LLMProvider) -> None:
        self.db = db
        self.provider = provider

    async def get_setting(self, key: str, default: Any = None) -> Any:
        row = await self.db.fetchone("SELECT value_json FROM app_settings WHERE key = ?", (key,))
        return json.loads(row["value_json"]) if row else default

    async def set_setting(self, key: str, value: Any, category: str = "ai") -> None:
        await self.db.execute(
            "INSERT INTO app_settings(key, value_json, category, updated_at) VALUES (?,?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, updated_at = excluded.updated_at",
            (key, json.dumps(value), category, now_iso()),
        )

    async def keep_alive(self) -> str:
        return str(await self.get_setting("ai.keep_alive", "5m"))

    async def recommend(self, models: list[ModelInfo] | None = None) -> dict[str, Any]:
        installed = {
            m.name for m in (models if models is not None else await self.provider.list_models()) if m.is_local
        }
        health = await self.provider.health()
        ram_mb = psutil.virtual_memory().available / 1048576
        vram_mb = await self.get_setting("hardware.vram_mb", None)
        budget = max(float(vram_mb or 0) * 0.9, ram_mb * 0.5)
        choice = next((n for n, size in PREFERRED if n in installed and size <= budget), None)
        if choice is None:
            choice = next((n for n, _ in reversed(PREFERRED) if n in installed), None)
        if choice is None:
            chat_like = sorted(n for n in installed if not any(e in n for e in EMBEDDING_PREFERRED))
            choice = chat_like[0] if chat_like else None
        embed = next((n for n in installed if any(n.startswith(e) for e in EMBEDDING_PREFERRED)), None)
        return {
            "chat_model": choice,
            "embedding_model": embed,
            "budget_mb": round(budget),
            "available_ram_mb": round(ram_mb),
            "vram_mb": vram_mb,
            "installed": sorted(installed),
            "provider_online": health.get("online", False),
        }

    async def default_chat_model(self) -> str:
        configured = await self.get_setting("ai.default_chat_model")
        if configured:
            return str(configured)
        rec = await self.recommend()
        if not rec["chat_model"]:
            raise ProviderOffline("No local chat model is installed. Run `ollama pull qwen2.5:3b`.")
        return str(rec["chat_model"])
