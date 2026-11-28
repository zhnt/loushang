"""Product-private planning and inspection bindings for the original Work runtime."""

from __future__ import annotations

import ast

from loushang.harnesswork.goal import GoalError
from loushang.harnesswork.goal.records import goal_work_report_fields
from loushang.harnesswork.integrations.planning import (
    PlanningWork as _SharedPlanningWork,
)
from loushang.harnesswork.integrations.planning import WorkScopeToolPolicy
from loushang.harnesswork.integrations.planning import (
    _ScopedSessionWork as _SharedScopedSessionWork,
)
from loushang.harnesswork.integrations.session_goal import publish_goal_report
from loushang.harnesswork.integrations.verification import (
    ScopedVerificationWork as ScopedVerificationWork,
)

from . import _goal_driver as driver
from ._goal_calculator import put
from ._goal_planning_response import capture_response
from ._goal_proposal import ProposalRejected, parse_proposal
from ._work_evidence import EVIDENCE_CODEC


def publish_report(blobs, context, value, *, role, session_id):
    publish_goal_report(
        blobs, context, value, role=role, session_id=session_id,
        evidence=EVIDENCE_CODEC, write_blob=put,
    )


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
            publish_report=lambda context, report, session_id: publish_report(
                blobs, context, report, role="goal_planning_report", session_id=session_id,
            ),
            rejection_error=ProposalRejected,
        )


class InspectionWork:
    def __init__(self, *, source: bytes, tests: bytes, targets, blobs, confirm):
        self.source, self.tests, self.targets = source, tests, tuple(targets)
        self.blobs, self.confirm = blobs, confirm

    async def execute(self, operation, context):
        if not self.confirm():
            raise GoalError("inspection inputs changed after admission")
        tree = driver.validate_source(self.source)
        cases = driver.validate_tests(self.tests)
        names = {"subtract" if t == "subtraction" else "clamp" for t in self.targets}
        report: dict[str, object] = {
            **goal_work_report_fields(operation.operation_id, context.run_id),
            "source_sha256": driver.digest(self.source),
            "tests_sha256": driver.digest(self.tests),
            "targets": self.targets,
            "functions": {
                node.name: ast.get_source_segment(self.source.decode(), node)
                for node in tree.body
                if isinstance(node, ast.FunctionDef) and node.name in names
            },
            "tests": [case for case in cases if case["function"] in names],
        }
        publish_report(
            self.blobs,
            context,
            report,
            role="goal_inspection_report",
            session_id=operation.session_id,
        )
