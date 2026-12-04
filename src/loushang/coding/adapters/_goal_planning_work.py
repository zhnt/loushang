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
from ._goal_planning_response import capture_response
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

class PlanningWork(_SharedPlanningWork):
    """Legacy Coding evidence format over the shared reply handoff."""

    def __init__(
        self, delegate, *, session, blobs, allowance, prompt, input_ref,
        known_evidence, parser=parse_proposal,
    ):
        self.blobs, self.allowance = blobs, allowance
        super().__init__(
            delegate, session=session, read_transcript=lambda: session.session_manager,
            model_failed=lambda: allowance.failed, prompt=prompt, input_ref=input_ref,
            known_evidence=known_evidence, parser=parser, capture_response=capture_response,
            write_response=lambda operation, raw: put(blobs, raw, f"{operation.operation_id}/response.txt"),
            publish_report=partial(publish_report, blobs, role="goal_planning_report"),
            rejection_error=ProposalRejected,
        )
