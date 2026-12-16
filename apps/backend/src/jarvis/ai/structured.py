"""Structured LLM output: JSON-mode completion validated against a Pydantic schema with
a bounded repair/retry loop (AI-011, P02-T008)."""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import BaseModel, ValidationError

from jarvis.ai.providers.base import LLMProvider
from jarvis.errors import ValidationFailed

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


async def complete_text(
    provider: LLMProvider, model: str, messages: list[dict[str, Any]], *, options: dict[str, Any] | None = None
) -> str:
    parts: list[str] = []
    async for chunk in provider.chat_stream(model, messages, tools=None, options=options):
        parts.append(chunk.delta)
    return "".join(parts)


def parse_json_model[M: BaseModel](text: str, schema: type[M]) -> M:
    cleaned = _FENCE.sub("", text.strip())
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object found")
    return schema.model_validate(json.loads(cleaned[start : end + 1]))


async def complete_json[M: BaseModel](
    provider: LLMProvider,
    model: str,
    messages: list[dict[str, Any]],
    schema: type[M],
    *,
    retries: int = 1,
) -> M:
    """Ask for JSON matching ``schema``; on invalid output, feed the error back once."""
    convo = list(messages)
    last_error = ""
    for _ in range(retries + 1):
        text = await complete_text(provider, model, convo, options={"temperature": 0.1})
        try:
            return parse_json_model(text, schema)
        except (ValueError, ValidationError) as exc:
            last_error = str(exc)[:500]
            convo = [
                *convo,
                {"role": "assistant", "content": text[:2000]},
                {
                    "role": "user",
                    "content": "That was not valid JSON for the required schema. Error: "
                    f"{last_error}\nReply with ONLY the corrected JSON object.",
                },
            ]
    raise ValidationFailed("The model did not return valid structured output.", details={"error": last_error})


def parse_tool_call(call: object) -> tuple[str, dict[str, Any]]:
    """Parse a model function envelope before registry lookup. Invalid arguments never become defaults."""
    fn = call.get("function") if isinstance(call, dict) else None
    if not isinstance(fn, dict) or not isinstance(fn.get("name"), str) or not fn["name"].strip():
        raise ValidationFailed("A tool call requires a function name.")
    args = fn.get("arguments", {})
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except (ValueError, RecursionError) as exc:
            raise ValidationFailed("Tool arguments contain invalid JSON.") from exc
    if not isinstance(args, dict):
        raise ValidationFailed("Tool arguments must be an object.")
    return fn["name"], args
