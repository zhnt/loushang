"""Client-owned presentation state for the explicit Hosted Mux Profile."""

from __future__ import annotations

from dataclasses import dataclass, field

from loushang.appserver import protocol
from loushang.appserver.execution.recovery import (
    SubmissionDeliveryV1,
    SubmissionRecoveryV1,
)

from ..conversation.request_presentation import ConversationRequestPresentation


@dataclass(slots=True)
class HarnessWindowState:
    """One hosted Session window; none of these fields are AppService state."""

    window_id: str
    member_id: str
    session_id: str
    title: str
    identity: protocol.SessionIdentityV1 = field(kw_only=True)
    records: list[protocol.TranscriptRecordV1] = field(default_factory=list)
    last_cursor: int = 0
    unread: bool = False
    draft: str = ""
    model_label: str | None = field(default=None, kw_only=True)
    draft_revision: int = field(default=0, kw_only=True)
    request_id: int = field(default=0, kw_only=True)
    request_presentation: ConversationRequestPresentation | None = field(default=None, kw_only=True)
    assistant_draft: str = ""
    pending_interaction_id: str | None = None
    pending_interaction_text: str | None = None
    waiting_approvals: dict[str, tuple[str | None, int]] = field(default_factory=dict, kw_only=True)
    approval_epoch: int = field(default=0, kw_only=True)
    draft_approval_epoch: int | None = field(default=None, kw_only=True)
    has_user_choice: bool = field(default=False, kw_only=True)
    scroll_anchor: int | None = None
    running: bool = False
    joined_running: bool = field(default=False, kw_only=True)
    lookup_status: str = field(default="", kw_only=True)
    submission_id: str | None = field(default=None, kw_only=True)
    submission_instance: str | None = field(default=None, kw_only=True)
    execution_id: str | None = field(default=None, kw_only=True)
    submission_mode: protocol.SessionSubmissionModeV1 = field(default=protocol.SessionSubmissionModeV1.LEGACY, kw_only=True)

    @property
    def local_key(self) -> tuple[str, str, protocol.SessionIdentityV1]:
        return self.member_id, self.session_id, self.identity

    def retry_submission(self, prior: SubmissionRecoveryV1 | None, instance: str | None) -> SubmissionRecoveryV1 | None:
        """An unresolved send cannot become a new request after reattachment."""
        if prior is None or prior.delivery in {SubmissionDeliveryV1.REJECTED, SubmissionDeliveryV1.KNOWN}:
            return None
        if (self.submission_mode is protocol.SessionSubmissionModeV1.LEGACY
                or instance != prior.pending.service_instance_id
                or prior.delivery not in {SubmissionDeliveryV1.UNKNOWN, SubmissionDeliveryV1.NOT_FOUND}):
            raise protocol.AppServiceError(protocol.AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return prior

    def mark_submission(self, recovery: SubmissionRecoveryV1 | None) -> None:
        self.submission_id = recovery.pending.submission_id if recovery else None
        self.submission_instance = recovery.pending.service_instance_id if recovery else None
        self.execution_id = None


@dataclass(slots=True)
class HostedMuxState:
    """Mutable Harnesstui state reconstructed from one attachment barrier."""

    mux_space_id: str
    mux_name: str
    membership_revision: int
    attachment_id: str
    controller_generation: int
    windows: list[HarnessWindowState]
    active_index: int = 0
    snapshot_required: bool = False
    status_message: str | None = None
    waiting_approval_bytes: int = field(default=0, kw_only=True)

    @property
    def active_window(self) -> HarnessWindowState | None:
        if not self.windows:
            return None
        self.active_index %= len(self.windows)
        return self.windows[self.active_index]


__all__ = ["HarnessWindowState", "HostedMuxState"]
