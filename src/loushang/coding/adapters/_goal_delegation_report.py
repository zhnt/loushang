"""Bind Coding's persisted delegated Work contract to the shared replay owner."""

from loushang.harnesswork.integrations.delegation import DelegatedWorkEvidence

from ._goal_delegation import KEY
from ._goal_execution_context import (
    _CONTEXT_HISTORY,
    OPERATION_KIND,
    ROLE,
    SessionChoice,
)
from ._work_evidence import EVIDENCE_CODEC

_EVIDENCE = DelegatedWorkEvidence(
    history=_CONTEXT_HISTORY,
    choice_type=SessionChoice,
    evidence=EVIDENCE_CODEC,
    payload_key=KEY,
    operation_kind=OPERATION_KIND,
    phase="repair",
    report_role=ROLE,
    domain_report_role="repository_report",
)

decode_selection = _EVIDENCE.decode_selection
observe_delegation = _EVIDENCE.observe
