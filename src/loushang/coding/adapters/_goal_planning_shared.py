"""Coding profile and original Work preparation over the shared Goal selector."""
from __future__ import annotations

from loushang.harnesswork.integrations import _calculator_verifier as driver
from loushang.harnesswork.integrations.planning import (
    SessionBatchPlanningPolicy,
    trusted_planning_material,
)

from ._goal_calculator import put, read
from ._goal_planning_response import RESPONSE_PROOF
from ._goal_planning_work import ScopedSessionWork
from ._goal_proposal import (
    LIMITS,
    ProposalRejected,
    parse_proposal,
    planning_instructions,
)
from ._work_evidence import EVIDENCE_CODEC
from .harnesswork import CODING_WORK_PROFILE, project_coding_runtime_event


def planning_prompt(operation_id, content):
    return planning_instructions() + trusted_planning_material(operation_id, content)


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
    _planning_response_proof = RESPONSE_PROOF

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
