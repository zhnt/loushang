"""Read-only Resume transcript previews over the original bounded readers."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, Literal, TypeVar

from loushang.harness.conversation import ConversationHeader
from loushang.harness.transcript._resume_continuation import (
    _ResumeHistoryHeader,
    _ResumeIntentRead,
    _ResumeProjector,
)
from loushang.harness.transcript.jsonl_file import load_agent_transcript_header
from loushang.harness.transcript.profile import create_transcript_branch_repository
from loushang.harness.transcript.session_catalog import (
    capture_transcript_history_snapshot,
    read_agent_transcript_bounded_preview,
)
from loushang.harness.transcript.types import AgentTranscriptRecord

from .composition_evidence import (
    CompositionStartupEvidence,
    composition_receipt_matches,
)

IntentT = TypeVar("IntentT", bound=_ResumeIntentRead)
_HistoryHeaderT = TypeVar("_HistoryHeaderT", bound=_ResumeHistoryHeader)
_HistoryPreviewT = TypeVar("_HistoryPreviewT")
_HistoryBindingT = TypeVar("_HistoryBindingT")


@dataclass(frozen=True, slots=True)
class _ResumeHistoryPreviewRecord(Generic[_HistoryHeaderT, _HistoryBindingT, IntentT]):
    """Read-only history and the evidence for the selected intent."""

    header_preview: _HistoryHeaderT
    records: tuple[AgentTranscriptRecord, ...]
    selected_records: tuple[AgentTranscriptRecord, ...]
    selected_leaf_id: str | None
    startup: dict[str, object] | None
    provenance_conflict: bool
    binding_status: Literal["none", "bound", "unknown_version", "invalid"]
    binding: _HistoryBindingT | None
    selected_ancestry_digest: str | None
    source_fingerprint: str
    source_content_digest: str
    activation_status: Literal["none", "pending", "unknown_version", "invalid"] = "none"
    pending_activation_attempt: IntentT | None = None
    pending_activation_record_id: str | None = None
    status: Literal["preview"] = "preview"


@dataclass(frozen=True, slots=True)
class _ResumeRecentPageRecord(Generic[_HistoryHeaderT]):
    """Bounded tail display with the original source fingerprint."""

    header_preview: _HistoryHeaderT
    records: tuple[AgentTranscriptRecord, ...]
    source_fingerprint: str
    bytes_read: int
    status: Literal["unverified_tail_preview"] = "unverified_tail_preview"


def read_resume_history_header(
    path: str | Path,
    *,
    inspect_header: Callable[[ConversationHeader], _HistoryHeaderT],
) -> _HistoryHeaderT:
    """Project the original Header with read-only transcript access."""
    return inspect_header(load_agent_transcript_header(Path(path), read_only=True))


def read_resume_recent_page(
    path: str | Path,
    *,
    segment_bytes: int,
    inspect_header: Callable[[ConversationHeader], _HistoryHeaderT],
    construct: Callable[..., _HistoryPreviewT],
) -> _HistoryPreviewT:
    """Project a bounded transcript tail without selecting its ancestry."""
    bounded = read_agent_transcript_bounded_preview(path, segment_bytes=segment_bytes)
    return construct(
        header_preview=inspect_header(bounded.header),
        records=bounded.tail_records,
        source_fingerprint=bounded.source_fingerprint,
        bytes_read=bounded.bytes_read,
    )


def read_resume_history_preview(
    path: str | Path,
    *,
    max_bytes: int,
    maximum_budget: int,
    invalid_budget: str,
    selected_leaf_id: str | None,
    expected_source_fingerprint: str | None,
    label: str,
    inspect_header: Callable[[ConversationHeader], _HistoryHeaderT],
    composition_identity: Callable[[_HistoryHeaderT], tuple[str, str] | None],
    startup: CompositionStartupEvidence,
    project_path: _ResumeProjector[IntentT],
    construct: Callable[..., _HistoryPreviewT],
) -> _HistoryPreviewT:
    """Read one read-only branch preview with its original Product codecs."""
    if type(max_bytes) is not int or not 1 <= max_bytes <= maximum_budget:
        raise ValueError(invalid_budget)
    header, records, content_digest, fingerprint = capture_transcript_history_snapshot(
        path,
        max_bytes=max_bytes,
        expected_source_fingerprint=expected_source_fingerprint,
        label=label,
    )
    header_preview = inspect_header(header)
    repository = create_transcript_branch_repository(
        header=header,
        records=records,
        leaf_id=selected_leaf_id,
        mode="strict",
    )
    receipt = startup.read_receipt(records)
    composition = composition_identity(header_preview)
    selected = repository.active_records()
    try:
        projection = project_path(selected, current_session_id=header.conversation_id)
    except ValueError:
        # Keep history viewable when the selected path has unusable Resume facts.
        projection = None
    return construct(
        header_preview=header_preview,
        records=tuple(records),
        selected_records=selected,
        selected_leaf_id=repository.leaf_id,
        startup=receipt,
        provenance_conflict=(
            receipt is not None
            and composition is not None
            and not composition_receipt_matches(receipt, *composition)
        ),
        binding_status="invalid" if projection is None else projection.binding_status,
        binding=None if projection is None else projection.binding,
        selected_ancestry_digest=None
        if projection is None
        else projection.ancestry_digest,
        source_fingerprint=fingerprint,
        source_content_digest=content_digest,
        activation_status="invalid" if projection is None else projection.status,
        pending_activation_attempt=None if projection is None else projection.attempt,
        pending_activation_record_id=None
        if projection is None
        else projection.record_id,
    )
