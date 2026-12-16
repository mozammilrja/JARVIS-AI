"""Typed ToolRegistry (TOOL-REGISTRY.md, SEC-002, SEC-015, ADR-006).

Every side effect in JARVIS goes through a registered tool. Startup validation is
fail-fast: names, policy rows, tier consistency, ``extra="forbid"`` schemas and the
ban on DENY-policy categories are all enforced in ``register``.
"""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel

if TYPE_CHECKING:
    from jarvis.ai.tools.context import ToolContext


class RiskTier(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

    @property
    def rank(self) -> int:
        return ["low", "medium", "high", "critical"].index(self.value)


class PolicyAction(StrEnum):
    ALLOW = "allow"
    ALLOW_IN_SCOPE = "allow_in_scope"
    REQUIRE_APPROVAL = "require_approval"
    DENY = "deny"


# Canonical rows from docs/09-security/PERMISSION-MATRIX.md §3.
POLICIES: dict[str, tuple[RiskTier, PolicyAction]] = {
    "POL-01": (RiskTier.LOW, PolicyAction.ALLOW),
    "POL-02": (RiskTier.LOW, PolicyAction.ALLOW_IN_SCOPE),
    "POL-03": (RiskTier.CRITICAL, PolicyAction.DENY),
    "POL-04": (RiskTier.CRITICAL, PolicyAction.DENY),
    "POL-05": (RiskTier.MEDIUM, PolicyAction.ALLOW_IN_SCOPE),
    "POL-06": (RiskTier.MEDIUM, PolicyAction.ALLOW_IN_SCOPE),
    "POL-07": (RiskTier.HIGH, PolicyAction.REQUIRE_APPROVAL),
    "POL-08": (RiskTier.CRITICAL, PolicyAction.REQUIRE_APPROVAL),
    "POL-09": (RiskTier.MEDIUM, PolicyAction.ALLOW_IN_SCOPE),
    "POL-10": (RiskTier.HIGH, PolicyAction.REQUIRE_APPROVAL),
    "POL-11": (RiskTier.HIGH, PolicyAction.REQUIRE_APPROVAL),
    "POL-12": (RiskTier.CRITICAL, PolicyAction.REQUIRE_APPROVAL),
    "POL-13": (RiskTier.HIGH, PolicyAction.REQUIRE_APPROVAL),
    "POL-14": (RiskTier.CRITICAL, PolicyAction.REQUIRE_APPROVAL),
}

_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
MAX_TIMEOUT_S = 600.0

Handler = Callable[[Any, "ToolContext"], Awaitable[BaseModel | dict[str, Any]]]


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    risk_tier: RiskTier
    policy_id: str
    args_schema: type[BaseModel]
    handler: Handler
    is_read_only: bool = False
    produces_untrusted: bool = False
    timeout_seconds: float = 30.0
    requires_capability: str | None = None
    dynamic_risk: Callable[[BaseModel], RiskTier] | None = None
    agents: tuple[str, ...] = field(default_factory=tuple)

    @property
    def default_policy(self) -> PolicyAction:
        return POLICIES[self.policy_id][1]

    def effective_tier(self, args: BaseModel) -> RiskTier:
        tier = self.risk_tier
        if self.dynamic_risk:
            escalated = self.dynamic_risk(args)
            if escalated.rank > tier.rank:  # may only raise, never lower
                tier = escalated
        return tier

    def describe(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "risk_tier": self.risk_tier.value,
            "policy_id": self.policy_id,
            "default_policy": self.default_policy.value,
            "is_read_only": self.is_read_only,
            "produces_untrusted": self.produces_untrusted,
            "timeout_seconds": self.timeout_seconds,
            "requires_capability": self.requires_capability,
            "input_schema": self.args_schema.model_json_schema(),
        }

    def llm_schema(self) -> dict[str, Any]:
        """OpenAI/Ollama-compatible function schema."""
        schema = self.args_schema.model_json_schema()
        schema.pop("title", None)
        return {
            "type": "function",
            "function": {"name": self.name, "description": self.description, "parameters": schema},
        }


class RegistryError(RuntimeError):
    pass


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> ToolSpec:
        if not _NAME_RE.match(spec.name):
            raise RegistryError(f"invalid tool name {spec.name!r}")
        if spec.name in self._tools:
            raise RegistryError(f"duplicate tool {spec.name!r}")
        if spec.policy_id not in POLICIES:
            raise RegistryError(f"{spec.name}: unknown policy {spec.policy_id}")
        policy_tier, action = POLICIES[spec.policy_id]
        if action is PolicyAction.DENY:
            raise RegistryError(f"{spec.name}: DENY-policy categories cannot be registered as executable")
        if spec.risk_tier.rank < policy_tier.rank:
            raise RegistryError(f"{spec.name}: tier {spec.risk_tier} is below policy {spec.policy_id} tier")
        if spec.args_schema.model_config.get("extra") != "forbid":
            raise RegistryError(f"{spec.name}: args_schema must set extra='forbid'")
        if len(str(spec.args_schema.model_json_schema())) > 8192:
            raise RegistryError(f"{spec.name}: args schema exceeds 8 KB")
        if not 0 < spec.timeout_seconds <= MAX_TIMEOUT_S:
            raise RegistryError(f"{spec.name}: timeout must be in (0, {MAX_TIMEOUT_S}]")
        if len(spec.description) > 300:
            raise RegistryError(f"{spec.name}: description exceeds 300 chars")
        self._tools[spec.name] = spec
        return spec

    def unregister(self, name: str) -> None:
        """Only dynamic (MCP/plugin) tools may be removed at runtime."""
        if not name.startswith(("mcp.", "plugin.")):
            raise RegistryError(f"built-in tool {name!r} cannot be unregistered")
        self._tools.pop(name, None)

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def all(self) -> list[ToolSpec]:
        return sorted(self._tools.values(), key=lambda t: t.name)

    def __contains__(self, name: str) -> bool:
        return name in self._tools

    def __len__(self) -> int:
        return len(self._tools)
