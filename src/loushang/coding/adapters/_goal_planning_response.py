"""Coding profile compatibility over shared committed-response verification."""

from __future__ import annotations

from loushang.harness.session.response_proof import ResponseBoundary as ResponseBoundary
from loushang.harness.session.response_proof import ResponseProofError
from loushang.harnesswork.integrations.planning import PlanningResponseProof

from ._goal_proposal import LIMITS, ProposalRejected


def _profile_error(error: ResponseProofError) -> ProposalRejected:
    return ProposalRejected(str(error).replace("response", "planning", 1))


RESPONSE_PROOF = PlanningResponseProof(lambda: LIMITS["provider_attempts"], _profile_error)
capture_response = RESPONSE_PROOF.capture
verify_response = RESPONSE_PROOF.verify
