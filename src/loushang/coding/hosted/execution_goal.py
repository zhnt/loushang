"""Keep the trusted Coding binding and error selection for Hosted Goal."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.apphost.integrations.session_control import (
    _HostedInteractiveGoalExecution,
)
from loushang.coding.hosted.resume import CodingDeferredHostedSessionV1
from loushang.coding.hosted.session import CodingRealHostedSessionV1
from loushang.coding.hosted.session_goal import HostedSessionGoal


class _HostedExecutionGoal(_HostedInteractiveGoalExecution):
    if TYPE_CHECKING:
        _product_binding: CodingRealHostedSessionV1 | CodingDeferredHostedSessionV1

    def _live_goal_binding(self) -> CodingRealHostedSessionV1 | None:
        binding = self._product_binding
        return binding if type(binding) is CodingRealHostedSessionV1 else None

    def _detached_goal_binding(self) -> CodingDeferredHostedSessionV1 | None:
        binding = self._product_binding
        return binding if isinstance(binding, CodingDeferredHostedSessionV1) else None

    _goal_construction_error = staticmethod(HostedSessionGoal._goal_construction_error)
