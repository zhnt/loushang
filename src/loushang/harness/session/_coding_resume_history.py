"""Bounded retained Coding history records and the shared selected-path reader."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.harness.conversation import ConversationHeader
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.session._resume_continuation import (
    _ResumeHistoryPreviewRecord,
    _ResumeRecentPageRecord,
    read_resume_history_preview,
)
from loushang.harness.session.composition_evidence import (
    CodingCompositionProvenanceV1,
    CompositionStartupEvidence,
)
from loushang.harness.transcript._coding_resume_attempt import CodingActivationAttemptV1
from loushang.harness.transcript._coding_resume_binding import CodingRuntimeBindingV1
from loushang.harness.transcript._coding_resume_binding_v2 import CodingRuntimeBindingV2
from loushang.harness.transcript._coding_resume_projection import (
    project_coding_activation_attempt_path_v2,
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


_seen: set[int] = set()
for _value in (
    CodingResumeHeaderPreview,
    CodingResumeHistoryPreview,
    CodingResumeRecentPage,
):
    _restore_identity(_value, __name__, "loushang.coding.resume_history", _seen)
