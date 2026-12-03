"""Read-only Coding Resume Header projection, without execution admission."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.coding.composition.plan import (
    CODING_CAPABILITY_PROFILE_METADATA_KEY,
    CODING_TRANSCRIPT_RUNTIME,
)
from loushang.coding.composition.provenance import (
    _COMPOSITION_STARTUP,
    CodingCompositionProvenanceV1,
    historical_composition_provenance,
)
from loushang.coding.composition.provenance import (
    historical_startup_composition_record as historical_startup_composition_record,
)
from loushang.coding.resume.activation_attempt import CodingActivationAttemptV1
from loushang.coding.resume.activation_projection_v2 import (
    project_coding_activation_attempt_path_v2 as project_coding_activation_attempt_path_v2,
)
from loushang.coding.resume.binding import CodingRuntimeBindingV1
from loushang.coding.resume.binding_v2 import CodingRuntimeBindingV2
from loushang.harness.conversation import ConversationHeader
from loushang.harness.conversation import (
    ConversationRepository as ConversationRepository,
)
from loushang.harness.session._resume_continuation import (
    read_resume_history_header,
    read_resume_history_preview,
    read_resume_recent_page,
)
from loushang.harness.transcript.session_catalog import (
    read_agent_transcript_bounded_preview as read_agent_transcript_bounded_preview,
)
from loushang.harness.transcript.types import AgentTranscriptRecord

MAX_CODING_RESUME_HISTORY_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class CodingResumeHeaderPreview:
    """A bounded Header observation, never proof of a writable Session."""

    header: ConversationHeader
    product_identity: Literal["coding", "unknown"]
    composition: CodingCompositionProvenanceV1 | None


@dataclass(frozen=True, slots=True)
class CodingResumeHistoryPreview:
    """A bounded read-only transcript snapshot, never an execution snapshot."""

    header_preview: CodingResumeHeaderPreview
    records: tuple[AgentTranscriptRecord, ...]
    selected_records: tuple[AgentTranscriptRecord, ...]
    selected_leaf_id: str | None
    startup: dict[str, object] | None
    provenance_conflict: bool
    binding_status: Literal["none", "bound", "unknown_version", "invalid"]
    binding: CodingRuntimeBindingV1 | CodingRuntimeBindingV2 | None
    selected_ancestry_digest: str | None
    source_fingerprint: str
    source_content_digest: str
    activation_status: Literal["none", "pending", "unknown_version", "invalid"] = "none"
    pending_activation_attempt: CodingActivationAttemptV1 | None = None
    pending_activation_record_id: str | None = None
    status: Literal["preview"] = "preview"


@dataclass(frozen=True, slots=True)
class CodingResumeRecentPage:
    """A bounded tail display; its records are not a selected ancestry."""

    header_preview: CodingResumeHeaderPreview
    records: tuple[AgentTranscriptRecord, ...]
    source_fingerprint: str
    bytes_read: int
    status: Literal["unverified_tail_preview"] = "unverified_tail_preview"


def inspect_coding_resume_header(
    header: ConversationHeader,
) -> CodingResumeHeaderPreview:
    """Classify historical evidence without resolving the installed composition."""

    runtime = CODING_TRANSCRIPT_RUNTIME.read_snapshot(header.metadata)
    capability = CODING_TRANSCRIPT_RUNTIME.read_capability_snapshot(
        header.metadata, metadata_key=CODING_CAPABILITY_PROFILE_METADATA_KEY, action="view"
    )
    return CodingResumeHeaderPreview(
        header=header,
        product_identity=(
            "coding" if runtime is not None or capability is not None else "unknown"
        ),
        composition=historical_composition_provenance(header.metadata),
    )


def read_coding_resume_header(path: str | Path) -> CodingResumeHeaderPreview:
    """Read an admitted Session path without a Writer, repair, or lock file."""

    return read_resume_history_header(path, inspect_header=inspect_coding_resume_header)


def read_coding_resume_snapshot(
    path: str | Path,
    *,
    max_bytes: int,
    selected_leaf_id: str | None = None,
    expected_source_fingerprint: str | None = None,
) -> CodingResumeHistoryPreview:
    """Read a bounded historical snapshot without acquiring transcript authority."""

    return read_resume_history_preview(
        path, max_bytes=max_bytes, selected_leaf_id=selected_leaf_id,
        maximum_budget=MAX_CODING_RESUME_HISTORY_BYTES,
        invalid_budget="Coding Resume snapshot budget must be within 1 to 64 MiB",
        expected_source_fingerprint=expected_source_fingerprint,
        label="Coding Resume", inspect_header=inspect_coding_resume_header,
        composition_identity=lambda preview: (
            None if preview.composition is None
            else (preview.composition.set_id, preview.composition.plan_fingerprint)
        ),
        startup=_COMPOSITION_STARTUP,
        project_path=project_coding_activation_attempt_path_v2,
        construct=CodingResumeHistoryPreview,
    )


def read_coding_resume_recent_page(
    path: str | Path,
    *,
    segment_bytes: int = 64 * 1024,
) -> CodingResumeRecentPage:
    """Show recent decoded tail records without proving their selected branch."""

    return read_resume_recent_page(
        path, segment_bytes=segment_bytes,
        inspect_header=inspect_coding_resume_header, construct=CodingResumeRecentPage,
    )


__all__ = [
    "CodingResumeHeaderPreview",
    "CodingResumeHistoryPreview",
    "CodingResumeRecentPage",
    "MAX_CODING_RESUME_HISTORY_BYTES",
    "inspect_coding_resume_header",
    "read_coding_resume_header",
    "read_coding_resume_recent_page",
    "read_coding_resume_snapshot",
]
