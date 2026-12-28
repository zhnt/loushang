"""Record a Product-approved Plugin subject with its original journal owner."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from loushang.harness.approval.plugin_activation import (
    PluginActivationApprovalSubject,
    PluginActivationDecisionJournal,
    PluginActivationDecisionRecordV1,
    PluginActivationDecisionSnapshotV1,
)
from loushang.harness.approval.plugin_execution import (
    PluginApprovalAuthorizationV1,
    PluginApprovalDecisionRecordV1,
    PluginExecutionDecisionJournal,
)
from loushang.harness.resources.plugins.selection import (
    PluginExecutionApprovalSubject,
)


@dataclass(frozen=True, slots=True)
class PluginApprovalWindow:
    """Time and explicit authority supplied by the issuer after Product admission."""

    issued_at: int
    ttl_ms: int
    authorization: Callable[[], PluginApprovalAuthorizationV1]

    @staticmethod
    def read_session_clock(clock: Callable[[], int], *, label: str) -> int:
        """Read one Session approval timestamp before touching either journal."""
        value = clock()
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{label} Plugin clock must return an integer")
        if value < 0:
            raise ValueError(f"{label} Plugin time cannot be negative")
        return value

    def issue_definition(
        self,
        journal: PluginExecutionDecisionJournal,
        subject: PluginExecutionApprovalSubject,
        *,
        revocation_epoch: int,
    ) -> PluginApprovalDecisionRecordV1:
        return journal.issue_current_execution_approval(
            subject,
            authorization=self.authorization(),
            revocation_epoch=revocation_epoch,
            issued_at_unix_ms=self.issued_at,
            expires_at_unix_ms=self.issued_at + self.ttl_ms,
        )

    def issue_activation(
        self,
        journal: PluginActivationDecisionJournal,
        subject: PluginActivationApprovalSubject,
        *,
        observed: PluginActivationDecisionSnapshotV1 | None = None,
    ) -> PluginActivationDecisionRecordV1:
        return journal.issue_activation_decision(
            subject,
            disposition="approved",
            authorization=self.authorization(),
            issued_at_unix_ms=self.issued_at,
            expires_at_unix_ms=self.issued_at + self.ttl_ms,
            expected_journal_revision=(
                journal.snapshot() if observed is None else observed
            ).journal_revision,
        )

    def reuse_or_issue_activation(
        self,
        journal: PluginActivationDecisionJournal,
        subject: PluginActivationApprovalSubject,
    ) -> PluginActivationDecisionRecordV1:
        snapshot = journal.snapshot()
        for decision in snapshot.decisions:
            if (
                decision.subject_digest == subject.digest
                and decision.disposition == "approved"
                and decision.consumption_state == "AVAILABLE"
                and self.issued_at < decision.expires_at_unix_ms
            ):
                return decision
        return self.issue_activation(journal, subject, observed=snapshot)
