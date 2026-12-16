"""Canonical workflow DAG + trigger schema (WORKFLOW-SCHEMA.md, TRIGGER-CATALOG.md).

Structural validation (Pydantic) happens here; registry-aware validation (tool exists,
arguments match the tool schema, maximum risk tier) is done by :func:`check_against_registry`.
"""

from __future__ import annotations

import fnmatch
from collections import deque
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from jarvis.ai.tools.registry import RiskTier, ToolRegistry
from jarvis.automation import cron
from jarvis.automation.expr import ExprError, compile_expr, has_placeholders, placeholder_paths

Strict = ConfigDict(extra="forbid")
NodeId = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{0,47}$")]
Expr = Annotated[str, Field(min_length=1, max_length=300)]
MAX_NODES = 50
MAX_PARALLEL = 3
# Tools a workflow step may never call (recursion / self-modification).
FORBIDDEN_STEP_TOOLS = ("workflow.trigger_run", "workflow.save_draft")
# Event-trigger topics that could cause feedback loops or fire on every metrics tick.
FORBIDDEN_TOPIC_PREFIXES = ("workflow.", "chat.", "approval.", "audit.", "system.metrics")


class RetryPolicy(BaseModel):
    model_config = Strict
    max_attempts: Annotated[int, Field(ge=1, le=5)] = 1
    backoff_base_sec: Annotated[float, Field(ge=0.0, le=60.0)] = 2.0
    max_backoff_sec: Annotated[float, Field(ge=0.0, le=300.0)] = 30.0


class _Node(BaseModel):
    model_config = Strict
    id: NodeId
    label: Annotated[str, Field(max_length=80)] = ""


class ToolCallNode(_Node):
    type: Literal["tool_call"] = "tool_call"
    tool_name: Annotated[str, Field(min_length=3, max_length=120)]
    args: dict[str, Any] = {}
    timeout_seconds: Annotated[float, Field(gt=0, le=3600)] = 120
    retry_policy: RetryPolicy = RetryPolicy()
    on_error: Literal["fail", "continue"] = "fail"


class AgentTaskNode(_Node):
    type: Literal["agent_task"]
    prompt: Annotated[str, Field(min_length=1, max_length=4000)]
    max_tokens: Annotated[int, Field(ge=16, le=2048)] = 512
    timeout_seconds: Annotated[float, Field(gt=0, le=600)] = 180
    retry_policy: RetryPolicy = RetryPolicy()
    on_error: Literal["fail", "continue"] = "fail"


class ConditionNode(_Node):
    type: Literal["condition"]
    expression: Expr


class ParallelNode(_Node):
    type: Literal["parallel"]
    steps: Annotated[list[ToolCallNode], Field(min_length=1, max_length=MAX_PARALLEL)]
    on_error: Literal["fail", "continue"] = "fail"


class ApprovalNode(_Node):
    type: Literal["approval"]
    summary: Annotated[str, Field(min_length=1, max_length=300)]
    timeout_seconds: Annotated[int, Field(ge=30, le=86400)] = 3600


class DelayNode(_Node):
    type: Literal["delay"]
    seconds: Annotated[int, Field(ge=1, le=86400)]


Node = Annotated[
    ToolCallNode | AgentTaskNode | ConditionNode | ParallelNode | ApprovalNode | DelayNode,
    Field(discriminator="type"),
]


class Edge(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    source: NodeId = Field(alias="from")
    to: NodeId
    condition: Expr | None = None


class Dag(BaseModel):
    model_config = Strict
    schema_version: Literal["1.0"] = "1.0"
    nodes: Annotated[list[Node], Field(min_length=1, max_length=MAX_NODES)]
    edges: Annotated[list[Edge], Field(max_length=200)] = []

    @model_validator(mode="after")
    def _structure(self) -> Dag:
        ids = [n.id for n in self.nodes]
        child_ids = [s.id for n in self.nodes if isinstance(n, ParallelNode) for s in n.steps]
        if len(set(ids + child_ids)) != len(ids) + len(child_ids):
            raise ValueError("node ids must be unique (including parallel child steps)")
        known = set(ids)
        seen: set[tuple[str, str]] = set()
        for e in self.edges:
            if e.source not in known or e.to not in known:
                raise ValueError(f"edge {e.source}->{e.to} references an unknown node")
            if e.source == e.to:
                raise ValueError(f"self-loop on {e.source}")
            if (e.source, e.to) in seen:
                raise ValueError(f"duplicate edge {e.source}->{e.to}")
            seen.add((e.source, e.to))
            if e.condition:
                _check_expr(e.condition)
        for n in self.nodes:
            if isinstance(n, ConditionNode):
                _check_expr(n.expression)
        topo_order(self)  # raises on cycles
        return self

    def node(self, node_id: str) -> Any:
        return next(n for n in self.nodes if n.id == node_id)

    def to_json(self) -> dict[str, Any]:
        return self.model_dump(mode="json", by_alias=True, exclude_defaults=False)


def _check_expr(expr: str) -> None:
    try:
        compile_expr(expr)
    except ExprError as exc:
        raise ValueError(str(exc)) from exc


def topo_order(dag: Dag) -> list[str]:
    """Kahn's algorithm; raises ValueError when the graph has a cycle."""
    indeg = {n.id: 0 for n in dag.nodes}
    out: dict[str, list[str]] = {n.id: [] for n in dag.nodes}
    for e in dag.edges:
        indeg[e.to] += 1
        out[e.source].append(e.to)
    queue = deque(n for n, d in indeg.items() if d == 0)
    order: list[str] = []
    while queue:
        n = queue.popleft()
        order.append(n)
        for m in out[n]:
            indeg[m] -= 1
            if indeg[m] == 0:
                queue.append(m)
    if len(order) != len(indeg):
        raise ValueError("workflow graph contains a cycle")
    return order


class ManualTrigger(BaseModel):
    model_config = Strict
    type: Literal["manual"] = "manual"


class CronTrigger(BaseModel):
    model_config = Strict
    type: Literal["cron"]
    expression: Annotated[str, Field(min_length=9, max_length=100)]
    timezone: Annotated[str, Field(max_length=64)] = "local"

    @model_validator(mode="after")
    def _valid(self) -> CronTrigger:
        if self.expression.startswith("@every"):
            raise ValueError("use an interval trigger for @every")
        try:
            cron.validate(self.expression, self.timezone)
        except cron.CronError as exc:
            raise ValueError(str(exc)) from exc
        return self


class IntervalTrigger(BaseModel):
    model_config = Strict
    type: Literal["interval"]
    seconds: Annotated[int, Field(ge=cron.MIN_INTERVAL_S, le=cron.MAX_INTERVAL_S)]


class EventTrigger(BaseModel):
    model_config = Strict
    type: Literal["event_bus"]
    topic: Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)*(\.\*)?$", max_length=100)]
    filter: Expr | None = None
    min_interval_sec: Annotated[int, Field(ge=30, le=86400)] = 60

    @model_validator(mode="after")
    def _valid(self) -> EventTrigger:
        if self.topic.startswith(FORBIDDEN_TOPIC_PREFIXES):
            raise ValueError(f"topic {self.topic!r} cannot trigger workflows")
        if self.filter:
            _check_expr(self.filter)
        return self

    def matches(self, topic: str) -> bool:
        return fnmatch.fnmatchcase(topic, self.topic)


class FileWatchTrigger(BaseModel):
    model_config = Strict
    type: Literal["file_watch"]
    workspace_id: Annotated[str, Field(min_length=1, max_length=64)]
    glob: Annotated[str, Field(min_length=1, max_length=200)] = "**/*"
    debounce_ms: Annotated[int, Field(ge=500, le=60_000)] = 1000
    min_interval_sec: Annotated[int, Field(ge=30, le=86400)] = 60

    @model_validator(mode="after")
    def _valid(self) -> FileWatchTrigger:
        if self.glob.startswith("/") or ".." in self.glob.split("/"):
            raise ValueError("glob must be relative to the workspace")
        return self


Trigger = Annotated[
    ManualTrigger | CronTrigger | IntervalTrigger | EventTrigger | FileWatchTrigger, Field(discriminator="type")
]


class Definition(BaseModel):
    model_config = Strict
    dag: Dag
    trigger: Trigger = ManualTrigger()


def parse_definition(dag: Any, trigger: Any) -> Definition:
    return Definition.model_validate({"dag": dag, "trigger": trigger or {"type": "manual"}})


def tool_nodes(dag: Dag) -> list[ToolCallNode]:
    out: list[ToolCallNode] = []
    for n in dag.nodes:
        if isinstance(n, ToolCallNode):
            out.append(n)
        elif isinstance(n, ParallelNode):
            out.extend(n.steps)
    return out


def check_against_registry(dag: Dag, registry: ToolRegistry) -> tuple[list[str], RiskTier]:
    """Return (errors, maximum risk tier). Static args are validated now; args containing
    ``${...}`` placeholders are validated after interpolation at run time."""
    errors: list[str] = []
    tier = RiskTier.LOW
    ids = {n.id for n in dag.nodes}
    for n in dag.nodes:
        if isinstance(n, ApprovalNode) and tier.rank < RiskTier.MEDIUM.rank:
            tier = RiskTier.MEDIUM
    for node in tool_nodes(dag):
        if node.tool_name in FORBIDDEN_STEP_TOOLS:
            errors.append(f"{node.id}: {node.tool_name} cannot be used inside a workflow")
            continue
        spec = registry.get(node.tool_name)
        if spec is None:
            errors.append(f"{node.id}: tool {node.tool_name!r} is not registered")
            continue
        if spec.risk_tier.rank > tier.rank:
            tier = spec.risk_tier
        for path in placeholder_paths(node.args):
            head = path.split(".")
            if head[0] not in ("input", "steps", "trigger"):
                errors.append(f"{node.id}: placeholder ${{{path}}} must start with input., steps. or trigger.")
            elif head[0] == "steps" and (len(head) < 2 or head[1] not in ids):
                errors.append(f"{node.id}: placeholder ${{{path}}} references an unknown step")
        if not has_placeholders(node.args):
            try:
                args = spec.args_schema.model_validate(node.args)
            except ValidationError as exc:
                errors.append(f"{node.id}: invalid args for {node.tool_name}: {exc.errors(include_url=False)[:3]}")
                continue
            eff = spec.effective_tier(args)
            if eff.rank > tier.rank:
                tier = eff
    return errors, tier
