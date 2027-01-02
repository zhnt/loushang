"""Bounded retained Coding history records and the shared selected-path reader."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.harness.conversation import ConversationHeader
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.session._resume_history import (
    _ResumeHistoryPreviewRecord,
    _ResumeRecentPageRecord,
    read_resume_history_header,
    read_resume_history_preview,
    read_resume_recent_page,
)
from loushang.harness.session.composition_evidence import (
    CODING_COMPOSITION_STARTUP_EVIDENCE,
    CodingCompositionProvenanceV1,
    CompositionStartupEvidence,
    read_coding_composition_provenance,
)
from loushang.harness.transcript._coding_resume_attempt import CodingActivationAttemptV1
from loushang.harness.transcript._coding_resume_binding import CodingRuntimeBindingV1
from loushang.harness.transcript._coding_resume_binding_v2 import CodingRuntimeBindingV2
from loushang.harness.transcript._coding_resume_projection import (
    project_coding_activation_attempt_path_v2,
)
from loushang.harness.transcript.runtime_profile import (
    CODING_CAPABILITY_PROFILE_METADATA_KEY,
    CODING_RUNTIME_PROFILE_METADATA_KEY,
    read_product_profile_snapshot,
)

MAX_CODING_RESUME_HISTORY_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class CodingResumeHeaderPreview:
    """A bounded Header observation, never proof of a writable Session."""

    header: ConversationHeader
    product_identity: Literal["coding", "unknown"]
    composition: CodingCompositionProvenanceV1 | None


@dataclass(frozen=True, slots=True)
class CodingResumeHistoryPreview(
    _ResumeHistoryPreviewRecord[
        CodingResumeHeaderPreview, CodingRuntimeBindingV1 | CodingRuntimeBindingV2, CodingActivationAttemptV1
    ]
):
    """A bounded read-only transcript snapshot, never an execution snapshot."""

    header_preview: CodingResumeHeaderPreview
    binding: CodingRuntimeBindingV1 | CodingRuntimeBindingV2 | None
    pending_activation_attempt: CodingActivationAttemptV1 | None = None


@dataclass(frozen=True, slots=True)
class CodingResumeRecentPage(_ResumeRecentPageRecord[CodingResumeHeaderPreview]):
    """A bounded tail display; its records are not a selected ancestry."""

    header_preview: CodingResumeHeaderPreview


def read_coding_history_snapshot(
    path: str | Path,
    *,
    max_bytes: int,
    selected_leaf_id: str | None = None,
    expected_source_fingerprint: str | None,
    inspect_header: Callable[[ConversationHeader], CodingResumeHeaderPreview],
    startup: CompositionStartupEvidence,
) -> CodingResumeHistoryPreview:
    """Read a bounded historical snapshot without acquiring transcript authority."""

    return read_resume_history_preview(
        path, max_bytes=max_bytes, selected_leaf_id=selected_leaf_id,
        maximum_budget=MAX_CODING_RESUME_HISTORY_BYTES,
        invalid_budget="Coding Resume snapshot budget must be within 1 to 64 MiB",
        expected_source_fingerprint=expected_source_fingerprint,
        label="Coding Resume", inspect_header=inspect_header,
        composition_identity=lambda preview: (
            None if preview.composition is None
            else (preview.composition.set_id, preview.composition.plan_fingerprint)
        ),
        startup=startup,
        project_path=project_coding_activation_attempt_path_v2,
        construct=CodingResumeHistoryPreview,
    )


def inspect_coding_resume_header(
    header: ConversationHeader,
) -> CodingResumeHeaderPreview:
    """Classify historical evidence without resolving the installed composition."""

    runtime = read_product_profile_snapshot(
        header.metadata.get(CODING_RUNTIME_PROFILE_METADATA_KEY),
        product_id="coding", product_name="Coding", profile_kind="runtime", action="resume",
    )
    capability = read_product_profile_snapshot(
        header.metadata.get(CODING_CAPABILITY_PROFILE_METADATA_KEY),
        product_id="coding", product_name="Coding", profile_kind="capability", action="view",
    )
    return CodingResumeHeaderPreview(
        header=header,
        product_identity=(
            "coding" if runtime is not None or capability is not None else "unknown"
        ),
        composition=read_coding_composition_provenance(header.metadata),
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

    return read_coding_history_snapshot(
        path, max_bytes=max_bytes, selected_leaf_id=selected_leaf_id,
        expected_source_fingerprint=expected_source_fingerprint,
        inspect_header=inspect_coding_resume_header, startup=CODING_COMPOSITION_STARTUP_EVIDENCE,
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


_seen: set[int] = set()
for _value in (
    CodingResumeHeaderPreview,
    CodingResumeHistoryPreview,
    CodingResumeRecentPage,
    inspect_coding_resume_header,
    read_coding_resume_header,
    read_coding_resume_snapshot,
    read_coding_resume_recent_page,
):
    _restore_identity(_value, __name__, "loushang.coding.resume_history", _seen)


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
