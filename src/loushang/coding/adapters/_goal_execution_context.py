"""Coding-owned Session choice and immutable history material over Harness forks."""

from __future__ import annotations

from dataclasses import dataclass, field

from loushang.harness.multiagent import (
    AgentRef,
    ControlLimits,
    ForkTier,
)
from loushang.harnesswork.goal import GoalError
from loushang.harnesswork.integrations.delegation import DelegatedContextHistory

TOOLS = ("read", "edit", "write")
MAPPER = "coding-goal-history/v1"
OPERATION_KIND = "coding.goal.delegated_method"
ROLE = "delegated_method_report"


@dataclass(frozen=True)
class SessionChoice:
    mode: str
    target: AgentRef | None = None
    tier: ForkTier = field(default_factory=ForkTier.none)
    allow_empty: bool = False
    reason: str = "host_policy"

    def __post_init__(self):
        if not isinstance(self.mode, str) or self.mode not in {
            "reuse",
            "fresh",
            "inherit",
        }:
            raise GoalError("unsupported Goal Session choice")
        if not isinstance(self.tier, ForkTier) or type(self.allow_empty) is not bool:
            raise GoalError("invalid Goal history selection")
        if (
            not isinstance(self.reason, str)
            or not self.reason
            or len(self.reason) > 2048
        ):
            raise GoalError("invalid Goal context selection reason")
        if self.mode == "reuse":
            if not isinstance(self.target, AgentRef):
                raise GoalError("reuse requires an exact AgentRef")
        elif self.target is not None:
            raise GoalError("new Session must not name an existing child")
        if (self.mode == "inherit") != (self.tier.mode != "none"):
            raise GoalError("only inherit selects nonempty history tiers")
        if self.mode != "inherit" and self.allow_empty:
            raise GoalError("empty-history fallback applies only to inherit")


@dataclass(frozen=True)
class SessionExecutionPolicy:
    """None choice: fresh initially, then reuse the last verified live child."""

    choice: SessionChoice | None = None
    limits: ControlLimits = field(default_factory=ControlLimits)

    def __post_init__(self):
        if self.choice is not None and not isinstance(self.choice, SessionChoice):
            raise GoalError("invalid Goal execution policy")
        if not isinstance(self.limits, ControlLimits):
            raise GoalError("invalid child control limits")


def ref_data(ref):
    return {"path": str(ref.path), "incarnation": ref.incarnation}


_CONTEXT_HISTORY = DelegatedContextHistory(mapper=MAPPER, allowed_tools=TOOLS)
build_context = _CONTEXT_HISTORY.build
context_material = _CONTEXT_HISTORY.material
