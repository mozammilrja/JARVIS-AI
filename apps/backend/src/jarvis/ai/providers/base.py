"""Provider-independent LLM interface (LLM-PROVIDER-ARCHITECTURE.md, AI-006)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ChatChunk:
    """One streamed unit: a text delta, tool calls, or the final usage record."""

    delta: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    done: bool = False
    prompt_tokens: int = 0
    completion_tokens: int = 0
    model: str = ""


@dataclass
class ModelInfo:
    name: str
    provider_id: str
    size_bytes: int | None = None
    parameter_size: str | None = None
    family: str | None = None
    capabilities: tuple[str, ...] = ()
    is_local: bool = True


class LLMProvider(ABC):
    provider_id: str
    provider_type: str
    is_local: bool

    @abstractmethod
    async def health(self) -> dict[str, Any]: ...

    @abstractmethod
    async def list_models(self) -> list[ModelInfo]: ...

    @abstractmethod
    def chat_stream(
        self,
        model: str,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        options: dict[str, Any] | None = None,
        keep_alive: str | int | None = None,
    ) -> AsyncIterator[ChatChunk]: ...

    @abstractmethod
    async def embed(self, model: str, texts: list[str]) -> list[list[float]]: ...

    @abstractmethod
    async def unload(self, model: str) -> None: ...
