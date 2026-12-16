"""Ollama adapter (local, default provider). Uses the documented REST API only:
/api/version, /api/tags, /api/show, /api/ps, /api/chat (streaming NDJSON), /api/embed.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from jarvis.ai.providers.base import ChatChunk, LLMProvider, ModelInfo
from jarvis.errors import PolicyDenied, ProviderOffline, ToolFailed


class OllamaProvider(LLMProvider):
    provider_type = "ollama"
    is_local = True

    def __init__(self, base_url: str, provider_id: str = "ollama-local") -> None:
        url = httpx.URL(base_url)
        if url.scheme not in ("http", "https") or url.host not in ("127.0.0.1", "::1", "localhost") or url.userinfo:
            raise PolicyDenied("Ollama must use a loopback address without credentials.")
        self.provider_id = provider_id
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(
            base_url=self.base_url, trust_env=False, timeout=httpx.Timeout(10.0, read=300.0)
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def health(self) -> dict[str, Any]:
        try:
            r = await self._client.get("/api/version", timeout=3.0)
            r.raise_for_status()
            ps = (await self._client.get("/api/ps", timeout=3.0)).json()
            return {
                "online": True,
                "version": r.json().get("version"),
                "loaded_models": [
                    {
                        "name": m["name"],
                        "size_mb": m.get("size", 0) // 1048576,
                        "vram_mb": m.get("size_vram", 0) // 1048576,
                        "expires_at": m.get("expires_at"),
                    }
                    for m in ps.get("models", [])
                ],
            }
        except (httpx.HTTPError, ValueError) as exc:
            return {"online": False, "error": type(exc).__name__}

    async def list_models(self) -> list[ModelInfo]:
        try:
            r = await self._client.get("/api/tags", timeout=5.0)
            r.raise_for_status()
        except httpx.HTTPError as exc:
            raise ProviderOffline("Ollama is not reachable. Start it with `ollama serve`.") from exc
        out = []
        for m in r.json().get("models", []):
            details = m.get("details") or {}
            caps: tuple[str, ...] = ()
            remote = bool(m.get("remote_host") or m.get("remote_model"))
            try:
                show = (await self._client.post("/api/show", json={"model": m["name"]}, timeout=5.0)).json()
                caps = tuple(show.get("capabilities") or ())
                remote = remote or bool(show.get("remote_host") or show.get("remote_model"))
            except (httpx.HTTPError, ValueError):
                pass
            out.append(
                ModelInfo(
                    name=m["name"],
                    provider_id=self.provider_id,
                    size_bytes=m.get("size"),
                    parameter_size=details.get("parameter_size"),
                    family=details.get("family"),
                    capabilities=caps,
                    is_local=not remote,
                )
            )
        return out

    async def _require_local(self, model: str) -> None:
        # A loopback daemon can itself forward inference to a remote provider.
        if model.casefold().endswith(("-cloud", ":cloud")):
            raise PolicyDenied("Remote inference is disabled.")
        try:
            response = await self._client.post("/api/show", json={"model": model}, timeout=5.0)
            response.raise_for_status()
            metadata = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderOffline("Cannot verify the installed model.") from exc
        if (
            not isinstance(metadata, dict)
            or not metadata.get("model_info")
            or metadata.get("remote_host")
            or metadata.get("remote_model")
        ):
            raise PolicyDenied("Model is remote or local weights could not be verified.")

    async def chat_stream(
        self,
        model: str,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        options: dict[str, Any] | None = None,
        keep_alive: str | int | None = None,
    ) -> AsyncIterator[ChatChunk]:
        await self._require_local(model)
        body: dict[str, Any] = {"model": model, "messages": messages, "stream": True}
        if tools:
            body["tools"] = tools
        if options:
            body["options"] = options
        if keep_alive is not None:
            body["keep_alive"] = keep_alive
        try:
            async with self._client.stream("POST", "/api/chat", json=body) as resp:
                if resp.status_code >= 400:
                    detail = (await resp.aread()).decode(errors="replace")[:300]
                    raise ToolFailed(f"Ollama returned {resp.status_code}: {detail}")
                async for line in resp.aiter_lines():
                    if not line:
                        continue
                    data = json.loads(line)
                    if "error" in data:
                        raise ToolFailed(f"Ollama error: {data['error']}")
                    msg = data.get("message") or {}
                    chunk = ChatChunk(
                        delta=msg.get("content") or "",
                        tool_calls=msg.get("tool_calls") or [],
                        model=data.get("model", model),
                    )
                    if data.get("done"):
                        chunk.done = True
                        chunk.prompt_tokens = data.get("prompt_eval_count") or 0
                        chunk.completion_tokens = data.get("eval_count") or 0
                    yield chunk
        except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
            raise ProviderOffline("Ollama is not reachable. Start it with `ollama serve`.") from exc

    async def embed(self, model: str, texts: list[str]) -> list[list[float]]:
        await self._require_local(model)
        try:
            r = await self._client.post("/api/embed", json={"model": model, "input": texts})
            r.raise_for_status()
        except httpx.ConnectError as exc:
            raise ProviderOffline("Ollama is not reachable.") from exc
        return r.json()["embeddings"]

    async def unload(self, model: str) -> None:
        await self._require_local(model)
        try:
            await self._client.post("/api/generate", json={"model": model, "keep_alive": 0}, timeout=10.0)
        except httpx.HTTPError as exc:
            raise ProviderOffline("Ollama is not reachable.") from exc
