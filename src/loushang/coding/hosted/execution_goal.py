"""Keep the trusted Coding binding and error selection for Hosted Goal."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.coding.hosted.resume import CodingDeferredHostedSessionV1
from loushang.coding.hosted.service_adapter import _HostedInteractiveGoalExecution
from loushang.coding.hosted.session import CodingRealHostedSessionV1

if TYPE_CHECKING:
    from loushang.coding.adapters.goal import GoalConstructionError


class _HostedExecutionGoal(_HostedInteractiveGoalExecution):
    if TYPE_CHECKING:
        _product_binding: CodingRealHostedSessionV1 | CodingDeferredHostedSessionV1

    def _live_goal_binding(self) -> CodingRealHostedSessionV1 | None:
        binding = self._product_binding
        return binding if type(binding) is CodingRealHostedSessionV1 else None

    def _detached_goal_binding(self) -> CodingDeferredHostedSessionV1 | None:
        binding = self._product_binding
        return binding if isinstance(binding, CodingDeferredHostedSessionV1) else None

    @staticmethod
    def _goal_construction_error() -> type[GoalConstructionError]:
        from loushang.coding.adapters.goal import GoalConstructionError

        return GoalConstructionError
