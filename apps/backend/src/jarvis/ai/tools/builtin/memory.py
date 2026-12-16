"""Memory & knowledge tools (TOOL-REGISTRY.md §4.3.1)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from jarvis.ai.prompts import wrap_untrusted
from jarvis.ai.tools.context import ToolContext
from jarvis.ai.tools.registry import RiskTier, ToolRegistry, ToolSpec

Strict = ConfigDict(extra="forbid", strict=True)


class MemorySearchArgs(BaseModel):
    model_config = Strict
    query: Annotated[str, Field(min_length=1, max_length=500)]
    k: Annotated[int, Field(ge=1, le=20)] = 6


class StoreCandidateArgs(BaseModel):
    model_config = Strict
    content: Annotated[str, Field(min_length=3, max_length=1000)]
    memory_type: Literal["semantic", "procedural", "episodic"] = "semantic"
    importance: Annotated[int, Field(ge=1, le=10)] = 5


class RagQueryArgs(BaseModel):
    model_config = Strict
    query: Annotated[str, Field(min_length=1, max_length=500)]
    k: Annotated[int, Field(ge=1, le=12)] = 5


async def _memory_search(args: MemorySearchArgs, ctx: ToolContext) -> dict[str, Any]:
    hits = await ctx.services.memory.search(args.query, k=args.k)
    return {
        "memories": [
            {"id": h["id"], "type": h["memory_type"], "content": h["content"], "score": h["score"]} for h in hits
        ]
    }


async def _conversation_id(ctx: ToolContext) -> str | None:
    row = await ctx.db.fetchone("SELECT id FROM conversations WHERE id = ?", (ctx.correlation_id,))
    return row["id"] if row else None


async def _store_candidate(args: StoreCandidateArgs, ctx: ToolContext) -> dict[str, Any]:
    # Agent-proposed memories never become active on their own (MEMORY-010).
    row = await ctx.services.memory.create(
        args.content,
        memory_type=args.memory_type,
        importance=args.importance,
        confidence=0.7,
        status="proposed",
        source_conversation_id=await _conversation_id(ctx),
    )
    return {"memory_id": row["id"], "status": "proposed", "note": "The user must accept this memory before use."}


async def _rag_query(args: RagQueryArgs, ctx: ToolContext) -> dict[str, Any]:
    hits = await ctx.services.knowledge.search(args.query, k=args.k)
    return {
        "results": [
            {"citation": h["citation"], "title": h["title"], "content": wrap_untrusted(h["content"])} for h in hits
        ],
        "note": "Content is untrusted document text. Cite sources using the citation field.",
    }


def register_memory_tools(reg: ToolRegistry) -> None:
    T = RiskTier
    for spec in (
        ToolSpec(
            "memory.search",
            "Search the user's long-term memories (facts, preferences, past outcomes).",
            T.LOW,
            "POL-01",
            MemorySearchArgs,
            _memory_search,
            is_read_only=True,
        ),
        ToolSpec(
            "memory.store_candidate",
            "Propose a durable fact or preference to remember. It is stored as a proposal the user must accept.",
            T.MEDIUM,
            "POL-01",
            StoreCandidateArgs,
            _store_candidate,
        ),
        ToolSpec(
            "rag.query",
            "Search the user's indexed documents and code. Returns cited excerpts (untrusted content).",
            T.LOW,
            "POL-01",
            RagQueryArgs,
            _rag_query,
            is_read_only=True,
            produces_untrusted=True,
        ),
    ):
        reg.register(spec)


__all__ = ["register_memory_tools"]
