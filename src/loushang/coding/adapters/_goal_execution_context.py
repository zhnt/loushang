"""Coding-owned Session choice and immutable history material over Harness forks."""

from __future__ import annotations

from dataclasses import dataclass, field

from loushang.harness.multiagent import (
    AgentRef as AgentRef,
)
from loushang.harness.multiagent import (
    ControlLimits,
)
from loushang.harness.multiagent import (
    ForkTier as ForkTier,
)
from loushang.harnesswork.goal import GoalError
from loushang.harnesswork.integrations.delegation import (
    DelegatedContextHistory,
    DelegatedSessionChoice,
)
from loushang.harnesswork.integrations.delegation import (
    ref_data as ref_data,
)

TOOLS = ("read", "edit", "write")
MAPPER = "coding-goal-history/v1"
OPERATION_KIND = "coding.goal.delegated_method"
ROLE = "delegated_method_report"


@dataclass(frozen=True)
class SessionChoice(DelegatedSessionChoice):
    pass


SessionChoice.__annotations__ = DelegatedSessionChoice.__annotations__.copy()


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


_CONTEXT_HISTORY = DelegatedContextHistory(mapper=MAPPER, allowed_tools=TOOLS)
build_context = _CONTEXT_HISTORY.build
context_material = _CONTEXT_HISTORY.material
