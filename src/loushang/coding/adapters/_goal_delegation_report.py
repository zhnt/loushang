"""Bind Coding's persisted delegated Work contract to the shared replay owner."""

from ._goal_delegation import DelegatedSessions

_EVIDENCE = DelegatedSessions.evidence_for_reports(domain_report_role="repository_report")

decode_selection = _EVIDENCE.decode_selection
observe_delegation = _EVIDENCE.observe
