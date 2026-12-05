"""Product-private planning and inspection bindings for the original Work runtime."""

from __future__ import annotations

from functools import partial

from loushang.harnesswork.goal import GoalError
from loushang.harnesswork.integrations.fixed_verification_goal import (
    read_calculator_inspection as read_calculator_inspection,
)
from loushang.harnesswork.integrations.planning import (
    PlanningWork as _SharedPlanningWork,
)
from loushang.harnesswork.integrations.planning import WorkScopeToolPolicy
from loushang.harnesswork.integrations.planning import (
    _ScopedSessionWork as _SharedScopedSessionWork,
)
from loushang.harnesswork.integrations.session_goal import publish_goal_operation_report
from loushang.harnesswork.integrations.verification import (
    ScopedVerificationWork as ScopedVerificationWork,
)

from ._goal_calculator import put
from ._goal_planning_response import RESPONSE_PROOF
from ._goal_proposal import ProposalRejected, parse_proposal
from ._work_evidence import EVIDENCE_CODEC

publish_report = partial(publish_goal_operation_report, evidence=EVIDENCE_CODEC, write_blob=put)


class PlanningToolPolicy(WorkScopeToolPolicy):
    """Use the Coding calculator fixture's default write boundary."""

    default_write_names = ("calculator.py",)


class ScopedSessionWork(_SharedScopedSessionWork):
    """Bind Coding model steps to the original admitted Work lifetime."""

    _scoped_phase = "repair"
    _step_tools = WorkScopeToolPolicy.filesystem_step_tools
    _error_type = GoalError
    _binding_error = "Goal model Work requires a Session execution binding"
    _unsupported_step = "unsupported Method step in model-planning profile"
    _failed_allowance = "repair model allowance failed"

PlanningWork = partial(
    _SharedPlanningWork, parser=parse_proposal, response_proof=RESPONSE_PROOF,
    write_blob=put, evidence=EVIDENCE_CODEC, rejection_error=ProposalRejected,
)
