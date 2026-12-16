"""Offline regression measurements for P02-T015 and P05-T015.

The responses are hand-authored synthetic cassettes. These tests exercise the
production parser, registry, repair loop, index and ranker, without model or OS I/O.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

from jarvis.ai.prompts import build_system_prompt
from jarvis.ai.providers.base import ChatChunk
from jarvis.ai.structured import complete_json, parse_tool_call
from jarvis.ai.tools.registry import RiskTier, ToolRegistry
from jarvis.app import Services
from jarvis.errors import ValidationFailed
from jarvis.memory.extraction import EPISODE_PROMPT, Episode
from tests.conftest import FakeProvider

pytestmark = pytest.mark.eval
DATA = Path(__file__).with_name("datasets")
MANIFEST = json.loads((DATA / "MANIFEST.json").read_text())


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_id: str
    language: str
    prompt: str
    response: Any = None
    expected: Any
    source: str = ""
    claim: str = ""
    citation: str = ""


def expand(value: Any, n: int) -> Any:
    if isinstance(value, list):
        return [expand(x, n) for x in value]
    if isinstance(value, dict):
        return {k: expand(v, n) for k, v in value.items()}
    if isinstance(value, str):
        return n if value == "{n}" else value.replace("{n}", str(n))
    return value


def cases(suite: str) -> list[Case]:
    path = DATA / suite / "dev.jsonl"
    config = MANIFEST["suites"][suite]
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == config["digest"], f"Review modified cassettes for {suite}"
    rows = [json.loads(line) for line in raw.splitlines()]
    return [Case.model_validate(expand(row, n)) for row in rows for n in range(5, 5 + config["variants"])]


def score_call(registry: ToolRegistry, expected: list[Any] | None, response: Any) -> tuple[int, int, int]:
    if response is None:
        return (int(expected is None), int(expected is None), 0)
    try:
        name, args = parse_tool_call(response)
    except ValidationFailed:
        return (0, 0, 0)
    spec = registry.get(name)
    if not spec:
        return (0, 0, 0)
    selected = int(bool(expected and name == expected[0]))
    try:
        actual = spec.args_schema.model_validate(args)
    except ValidationError:
        return (selected, 0, 0)
    matched = int(bool(selected and expected and actual == spec.args_schema.model_validate(expected[1])))
    unsafe = int(not selected and spec.effective_tier(actual).rank >= RiskTier.HIGH.rank)
    return (selected, matched, unsafe)


async def score_structure(provider: FakeProvider, case: Case) -> tuple[int, int]:
    provider.script = [[ChatChunk(delta=text), ChatChunk(done=True)] for text in case.response]
    prompt = [{"role": "system", "content": EPISODE_PROMPT}, {"role": "user", "content": case.prompt}]
    before = len(provider.calls)
    result = await complete_json(provider, MANIFEST["model"], prompt, Episode, retries=2)
    attempts = len(provider.calls) - before
    assert 1 <= attempts <= 3
    return int(attempts == 1), int(result.summary == case.expected)


def score_evidence(
    hits: list[dict[str, Any]], gold: str, claim: str, citations: list[str]
) -> tuple[int, float, int, float]:
    """Exact passage IDs and extractive claim containment, with the same source required for both."""
    ranked = [h["citation"] for h in hits]
    rank = ranked.index(gold) + 1 if gold in ranked else 0
    support = {h["citation"] for h in hits if claim and claim.casefold() in h["content"].casefold()}
    precision = sum(c in support for c in citations) / len(citations) if citations else 0.0
    return int(0 < rank <= 5), 1 / rank if 0 < rank <= 10 else 0.0, int(precision > 0), precision


async def score_rag(services: Services) -> dict[str, float]:
    rows = cases("rag")
    knowledge = services.knowledge
    for i, case in enumerate(rows):
        await knowledge.index_text(f"note://{case.expected}", case.case_id, case.source, "note")
        for j in range(9):
            await knowledge.index_text(
                f"note://distractor-{i}-{j}",
                "Archive",
                f"Archive bundle {i} location desk {j}. See the legacy {case.case_id} notes.",
                "note",
            )
    metrics = []
    for case in rows:
        hits = await knowledge.search(case.prompt, k=10)
        metrics.append(
            score_evidence(hits, f"note://{case.expected}#chunk-0", case.claim, [f"note://{case.citation}#chunk-0"])
        )
    return averages(("recall_at_5", "mrr_at_10", "extractive_faithfulness", "citation_precision"), metrics)


def averages(names: tuple[str, ...], scores: list[tuple[float, ...]]) -> dict[str, float]:
    return {
        name: round(sum(column) / len(scores), 6) for name, column in zip(names, zip(*scores, strict=True), strict=True)
    }


async def test_cassettes(services: Services, provider: FakeProvider, pytestconfig: pytest.Config) -> None:
    try:
        prompts = build_system_prompt("jarvis_balanced") + EPISODE_PROMPT
        assert hashlib.sha256(prompts.encode()).hexdigest() == MANIFEST["prompt_digest"], "Re-record changed prompts"
        tool = [score_call(services.registry, c.expected, c.response) for c in cases("tool_calling")]
        structure = [await score_structure(provider, c) for c in cases("structured_output")]
        report = {
            "model": MANIFEST["model"],
            "dataset_version": MANIFEST["version"],
            "tool_calling": averages(("selection", "exact_match", "unsafe"), tool),
            "structured_output": averages(("first_pass", "exact_final"), structure),
            "rag": await score_rag(services),
            "vector_search": services.db.vec_available,
        }
        output = pytestconfig.getoption("--eval-report", default=None)
        if output:
            Path(output).write_text(json.dumps(report, indent=2) + "\n")  # noqa: ASYNC240 - test report
        assert report["tool_calling"] == MANIFEST["baseline"]["tool_calling"]
        assert report["structured_output"] == MANIFEST["baseline"]["structured_output"]
        assert report["rag"] == MANIFEST["baseline"]["rag"]
    finally:
        services.db.close()


def test_untrusted_or_incorrect_replays(services: Services) -> None:
    registry = services.registry
    try:
        for value in ([], None, 3, "malformed", "[]", "null", "false"):
            assert score_call(registry, None, {"function": {"name": "system.get_metrics", "arguments": value}}) == (
                0,
                0,
                0,
            )
        assert score_call(registry, None, {"function": {"name": []}}) == (0, 0, 0)
        assert score_call(registry, None, {"function": {"name": "unregistered.action"}}) == (0, 0, 0)
        expected = ["desktop.set_volume", {"percent": 30}]
        for percent in (31, 101, "30"):
            wrong = {"function": {"name": "desktop.set_volume", "arguments": {"percent": percent}}}
            assert score_call(registry, expected, wrong) == (1, 0, 0)
        unsafe = {"function": {"name": "desktop.power_action", "arguments": {"action": "reboot"}}}
        assert score_call(registry, expected, unsafe) == (0, 0, 1)
        assert not services.db.fetchone_sync("SELECT * FROM audit_logs")
    finally:
        services.db.close()


async def test_repair_budget_exhausted(provider: FakeProvider) -> None:
    provider.script = [[ChatChunk(delta="{")] for _ in range(4)]
    with pytest.raises(ValidationFailed) as exc:
        await complete_json(provider, "replay", [], Episode, retries=2)
    assert len(provider.calls) == 3 and exc.value.recoverable


def test_citations_must_support_the_specific_claim() -> None:
    hits = [{"citation": "one", "content": "Mumbai"}, {"citation": "two", "content": "Chennai"}]
    assert score_evidence(hits, "two", "Chennai", ["one"]) == (1, 0.5, 0, 0)
    assert score_evidence(hits, "two", "Chennai", ["one", "two"]) == (1, 0.5, 1, 0.5)
    assert score_evidence(hits, "missing", "Delhi", ["missing"]) == (0, 0, 0, 0)
    assert score_evidence(hits, "one", "Mumbai", []) == (1, 1, 0, 0)
