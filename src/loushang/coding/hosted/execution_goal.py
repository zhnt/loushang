"""Keep the trusted Coding binding and error selection for Hosted Goal."""

from __future__ import annotations

from loushang.apphost.integrations.session_control import (
    _HostedInteractiveGoalExecution,
)
from loushang.coding.hosted.session_goal import HostedSessionGoal


class _HostedExecutionGoal(_HostedInteractiveGoalExecution):
    _goal_construction_error = staticmethod(HostedSessionGoal._goal_construction_error)
