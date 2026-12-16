"""Workflow tools (TOOL-REGISTRY.md §4.3.6).

``workflow.trigger_run`` is MEDIUM but escalates to HIGH (approval required) when the
workflow contains a HIGH or CRITICAL step, so an agent can never launch a dangerous
automation without the user's decision.
"""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field

from jarvis.ai.tools.context import ToolContext
from jarvis.ai.tools.registry import RiskTier, ToolRegistry, ToolSpec
from jarvis.errors import ValidationFailed

Strict = ConfigDict(extra="forbid")
Id = Annotated[str, Field(min_length=1, max_length=64)]


class ValidateArgs(BaseModel):
    model_config = Strict
    dag: dict[str, Any]
    trigger: dict[str, Any] = {"type": "manual"}


class RunStatusArgs(BaseModel):
    model_config = Strict
    run_id: Id


class SaveDraftArgs(BaseModel):
    model_config = Strict
    name: Annotated[str, Field(min_length=1, max_length=120)]
    description: Annotated[str, Field(max_length=1000)] = ""
    dag: dict[str, Any]
    trigger: dict[str, Any] = {"type": "manual"}


class TriggerArgs(BaseModel):
    model_config = Strict
    workflow_id: Id
    input: dict[str, Any] = {}


def _wf(ctx: ToolContext) -> Any:
    return ctx.services.workflows


async def _validate(a: ValidateArgs, ctx: ToolContext) -> dict[str, Any]:
    try:
        _, tier = _wf(ctx).validate(a.dag, a.trigger)
    except ValidationFailed as exc:
        return {"valid": False, "errors": exc.details.get("errors", [])}
    return {"valid": True, "errors": [], "max_risk_tier": tier.value}


async def _status(a: RunStatusArgs, ctx: ToolContext) -> dict[str, Any]:
    run = await _wf(ctx).get_run(a.run_id)
    return {
        "run_id": run["id"],
        "workflow": run["workflow_name"],
        "status": run["status"],
        "error": run["error_message"],
        "steps": [{"step": s["step_id"], "status": s["status"], "error": s["error_message"]} for s in run["steps"]],
    }


async def _save(a: SaveDraftArgs, ctx: ToolContext) -> dict[str, Any]:
    wf = await _wf(ctx).create(name=a.name, description=a.description, dag=a.dag, trigger=a.trigger, is_enabled=False)
    return {"workflow_id": wf["id"], "enabled": False, "note": "Saved disabled; the user enables it after review."}


async def _trigger(a: TriggerArgs, ctx: ToolContext) -> dict[str, Any]:
    run = await _wf(ctx).trigger(a.workflow_id, source="agent", run_input=a.input)
    return {"run_id": run["id"], "status": run["status"]}


def register_workflow_tools(reg: ToolRegistry, service: Any) -> None:
    def trigger_risk(args: BaseModel) -> RiskTier:
        tier = service.max_tier.get(getattr(args, "workflow_id", ""))
        if tier is None:  # unknown workflow: be conservative
            return RiskTier.HIGH
        return RiskTier.HIGH if tier.rank >= RiskTier.HIGH.rank else RiskTier.MEDIUM

    T = RiskTier
    for spec in (
        ToolSpec("workflow.validate_dag", "Validate a workflow definition (DAG + trigger) without saving it.",
                 T.LOW, "POL-01", ValidateArgs, _validate, is_read_only=True),
        ToolSpec("workflow.get_run_status", "Get the status and step results of a workflow run.", T.LOW, "POL-01",
                 RunStatusArgs, _status, is_read_only=True),
        ToolSpec("workflow.save_draft", "Save a validated workflow as a disabled draft for the user to review.",
                 T.MEDIUM, "POL-06", SaveDraftArgs, _save),
        ToolSpec("workflow.trigger_run", "Start a run of an enabled workflow. Needs approval if it has risky steps.",
                 T.MEDIUM, "POL-06", TriggerArgs, _trigger, dynamic_risk=trigger_risk),
    ):  # fmt: skip
        reg.register(spec)
