"""ToolExecutor: the single enforcement pipeline for side effects.

Intent -> ToolRegistry lookup -> schema validation -> capability check -> policy
(PermissionEngine) -> ApprovalEngine -> execution (timeout, cancellable, E-Stop
tracked) -> result -> hash-chained audit log. See TOOL-CALLING.md and
SECURITY-ARCHITECTURE.md.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from jarvis.ai.tools.context import ToolContext
from jarvis.ai.tools.registry import PolicyAction, RiskTier, ToolRegistry, ToolSpec
from jarvis.errors import (
    ApprovalRequired,
    CapabilityUnsupported,
    JarvisError,
    NotFound,
    PolicyDenied,
    ToolFailed,
    ToolTimeout,
    ValidationFailed,
)
from jarvis.security.approvals import ApprovalEngine
from jarvis.security.audit import AuditLog
from jarvis.security.emergency_stop import EmergencyStop
from jarvis.util import new_id

log = logging.getLogger(__name__)


@dataclass
class PolicyOverrides:
    """User tightening of tool policies (TOOL-REGISTRY.md §4.2 step 4). Never loosens."""

    force_approval: set[str]
    disabled: set[str]


class ToolExecutor:
    def __init__(
        self,
        registry: ToolRegistry,
        approvals: ApprovalEngine,
        audit: AuditLog,
        estop: EmergencyStop,
        context_factory: Any,
    ) -> None:
        self.registry = registry
        self.approvals = approvals
        self.audit = audit
        self.estop = estop
        self._ctx = context_factory
        self.overrides = PolicyOverrides(force_approval=set(), disabled=set())
        # approval_id -> (tool, canonical args, actor, correlation id). In memory only so raw
        # arguments never persist; a restart drops them and the approval simply expires.
        self._pending: dict[str, tuple[str, dict[str, Any], str, str]] = {}

    async def run_approved(self, approval_id: str) -> dict[str, Any] | None:
        """Execute the exact call an approval was created for. Returns None if nothing is pending."""
        pending = self._pending.get(approval_id)
        if pending is None:
            return None
        tool_name, args, actor, cid = pending
        return await self.execute(tool_name, args, actor=actor, approval_id=approval_id, correlation_id=cid)

    def forget(self, approval_id: str) -> None:
        self._pending.pop(approval_id, None)

    def decide_policy(self, spec: ToolSpec, tier: RiskTier) -> PolicyAction:
        if spec.name in self.overrides.disabled:
            return PolicyAction.DENY
        action = spec.default_policy
        if tier in (RiskTier.HIGH, RiskTier.CRITICAL) or spec.name in self.overrides.force_approval:
            action = PolicyAction.REQUIRE_APPROVAL
        return action

    async def execute(
        self,
        tool_name: str,
        raw_args: dict[str, Any],
        *,
        actor: str = "user",
        approval_id: str | None = None,
        correlation_id: str | None = None,
    ) -> dict[str, Any]:
        cid = correlation_id or new_id()
        spec = self.registry.get(tool_name)
        if spec is None:
            await self.audit.record(
                correlation_id=cid,
                actor=actor,
                event_type="tool.rejected",
                risk_tier="high",
                outcome="denied",
                target_resource=tool_name,
                details={"reason": "unregistered_tool"},
            )
            raise NotFound(f"Tool {tool_name!r} is not registered.", details={"tool": tool_name})

        if self.estop.engaged:
            await self.audit.record(
                correlation_id=cid,
                actor=actor,
                event_type="tool.rejected",
                risk_tier=spec.risk_tier.value,
                outcome="emergency_stopped",
                target_resource=tool_name,
            )
            self.estop.guard()

        try:
            args: BaseModel = spec.args_schema.model_validate(raw_args)
        except ValidationError as exc:
            await self.audit.record(
                correlation_id=cid,
                actor=actor,
                event_type="tool.rejected",
                risk_tier=spec.risk_tier.value,
                outcome="denied",
                target_resource=tool_name,
                details={"reason": "schema_validation", "errors": exc.errors(include_url=False)},
            )
            raise ValidationFailed(
                "Tool arguments failed schema validation.",
                details={"errors": exc.errors(include_url=False, include_context=False)},
            ) from exc
        canonical_args = args.model_dump(mode="json")

        ctx: ToolContext = self._ctx(cid, actor)
        if spec.requires_capability and not ctx.platform.capabilities().get(spec.requires_capability, False):
            raise CapabilityUnsupported(
                f"{tool_name} requires capability {spec.requires_capability!r}, unavailable on this desktop.",
                details={"capability": spec.requires_capability},
            )

        tier = spec.effective_tier(args)
        action = self.decide_policy(spec, tier)
        outcome = "allowed"
        if action is PolicyAction.DENY:
            await self.audit.record(
                correlation_id=cid,
                actor=actor,
                event_type="tool.rejected",
                risk_tier=tier.value,
                outcome="denied",
                target_resource=tool_name,
            )
            raise PolicyDenied(
                f"{tool_name} is blocked by policy {spec.policy_id}.", details={"policy": spec.policy_id}
            )
        if action is PolicyAction.REQUIRE_APPROVAL:
            if approval_id is None:
                req = await self.approvals.request(
                    correlation_id=cid,
                    tool_name=tool_name,
                    risk_tier=tier.value,
                    summary=_summarize(spec, canonical_args),
                    args=canonical_args,
                )
                self._pending[req["id"]] = (tool_name, canonical_args, actor, cid)
                await self.audit.record(
                    correlation_id=cid,
                    actor=actor,
                    event_type="approval.requested",
                    risk_tier=tier.value,
                    outcome="denied",
                    target_resource=tool_name,
                    details={"approval_id": req["id"]},
                )
                raise ApprovalRequired(
                    f"{tool_name} requires your approval.",
                    details={"approval_id": req["id"], "risk_tier": tier.value, "policy": spec.policy_id},
                )
            try:
                await self.approvals.consume(approval_id, tool_name, canonical_args)
            except PolicyDenied as exc:
                await self.audit.record(
                    correlation_id=cid,
                    actor=actor,
                    event_type="tool.rejected",
                    risk_tier=tier.value,
                    outcome="denied",
                    target_resource=tool_name,
                    details={"reason": exc.message, "approval_id": approval_id},
                )
                raise
            outcome = "approved"

        task = asyncio.create_task(spec.handler(args, ctx), name=f"tool:{tool_name}:{cid}")
        self.estop.track(task)
        try:
            result = await asyncio.wait_for(task, timeout=spec.timeout_seconds)
        except TimeoutError as exc:
            await self.audit.record(
                correlation_id=cid,
                actor=actor,
                event_type="tool.executed",
                risk_tier=tier.value,
                outcome="failed",
                target_resource=tool_name,
                details={"reason": "timeout", "timeout_s": spec.timeout_seconds},
            )
            raise ToolTimeout(f"{tool_name} exceeded {spec.timeout_seconds}s.") from exc
        except asyncio.CancelledError:
            stopped = self.estop.engaged
            await self.audit.record(
                correlation_id=cid,
                actor=actor,
                event_type="tool.executed",
                risk_tier=tier.value,
                outcome="emergency_stopped" if stopped else "failed",
                target_resource=tool_name,
                details={"reason": "cancelled"},
            )
            if stopped:
                self.estop.guard()
            raise
        except JarvisError as exc:
            await self.audit.record(
                correlation_id=cid,
                actor=actor,
                event_type="tool.executed",
                risk_tier=tier.value,
                outcome="denied" if exc.status == 403 else "failed",
                target_resource=tool_name,
                details={"error": exc.code, "message": exc.message},
            )
            raise
        except Exception as exc:
            log.exception("tool %s failed", tool_name)
            await self.audit.record(
                correlation_id=cid,
                actor=actor,
                event_type="tool.executed",
                risk_tier=tier.value,
                outcome="failed",
                target_resource=tool_name,
                details={"error": type(exc).__name__},
            )
            raise ToolFailed(f"{tool_name} failed: {exc}") from exc

        self._pending.pop(approval_id or "", None)
        payload = result.model_dump(mode="json") if isinstance(result, BaseModel) else result
        await self.audit.record(
            correlation_id=cid,
            actor=actor,
            event_type="tool.executed",
            risk_tier=tier.value,
            outcome=outcome,
            target_resource=tool_name,
            details={"args": canonical_args},
        )
        return {
            "tool": tool_name,
            "correlation_id": cid,
            "risk_tier": tier.value,
            "outcome": outcome,
            "untrusted": spec.produces_untrusted,
            "result": payload,
        }


def _summarize(spec: ToolSpec, args: dict[str, Any]) -> str:
    preview = ", ".join(f"{k}={v!r}" for k, v in list(args.items())[:4])
    return f"{spec.name}({preview})"[:500]
