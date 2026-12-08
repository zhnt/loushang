"""Coding profile for the original Work-scoped model-call allowance.

This is not a transport, scheduler or usage ledger. It delegates unchanged to
the standard AI stream and counts logical invocations within an admitted Work.
"""

from __future__ import annotations

from loushang.ai import stream
from loushang.harnesswork.goal import GoalError
from loushang.harnesswork.integrations.planning import PlanningModelAllowance

from ._goal_proposal import LIMITS


class PlanningCallLimit(GoalError):
    pass


class PlanningCallAllowance(PlanningModelAllowance):
    """Coding's phase and provider policy for the shared Work allowance."""

    _work_limits = LIMITS
    _work_error_type = PlanningCallLimit
    _work_retry_attempts: int | None = None
    _read_standard_stream = staticmethod(lambda: stream)

    def _error(self, message: str) -> Exception:
        return PlanningCallLimit(message.replace("model operation allowance already failed",
                                                 "model Work allowance already failed"))
