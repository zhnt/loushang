"""Coding profile and original Work preparation over the shared Goal selector."""
from __future__ import annotations

from loushang.harnesswork.integrations.planning import SessionBatchPlanningPolicy

from . import _goal_driver as driver
from ._goal_calculator import put, read
from ._goal_planning_response import verify_response
from ._goal_planning_work import PlanningWork, ScopedSessionWork
from ._goal_proposal import (
    LIMITS,
    ProposalRejected,
    parse_proposal,
    planning_instructions,
)
from ._work_evidence import EVIDENCE_CODEC
from .harnesswork import CODING_WORK_PROFILE, project_coding_runtime_event


def planning_prompt(operation_id, content):
    return (
        planning_instructions()
        + f"\nTrusted planning operation: {operation_id}; input sha256: {driver.digest(content)}\n"
        + content.decode("utf-8")
    )


class BatchPlanningPolicy(SessionBatchPlanningPolicy):
    """Coding planning vocabulary and evidence over the shared Session binding."""

    limits = LIMITS
    rejection_error = ProposalRejected
    parse_proposal = staticmethod(parse_proposal)
    make_prompt = staticmethod(planning_prompt)
    decode_planning_document = staticmethod(driver.strict_json)
    _work_profile = CODING_WORK_PROFILE
    _project_event_facts = staticmethod(project_coding_runtime_event)
    _write_planning_blob = staticmethod(put)
    _read_planning_manifest = staticmethod(read)
    _evidence_codec = EVIDENCE_CODEC
    _scoped_work_type = ScopedSessionWork
    _planning_work_type = PlanningWork

    def planning_material(self, snapshot):
        return {}

    def planning_session_id(self):
        return self.session.session_id

    def planning_input_pending(self):
        return self.session.pending_message_count

    def planning_context(self, basis):
        snapshot, source, tests, code = self._current_inputs(basis)
        return snapshot, (source, tests, code)

    def bind_planned_action(self, basis, proposal, snapshot, context, evidence):
        return self._implementation(basis, proposal, snapshot, *context, evidence)

    def verify_planning_reply(self, batch, report, content, raw):
        verify_response(
            self.session.session_manager, report["response_proof"],
            session_id=self.session.session_id,
            prompt=self.make_prompt(batch.operation_id, content), raw=raw,
        )
