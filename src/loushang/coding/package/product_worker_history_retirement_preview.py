"""Read-only structural preview for a first Worker history stream cutover.

This does not provide a semantic base, publish a manifest, or delete bytes.
"""

from __future__ import annotations

from loushang.harness.worker._segmented_history import (
    CodingWorkerSegmentedHistoryV1 as CodingWorkerSegmentedHistoryV1,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._preview import _PreviewMethods

from .product_worker_history_checkpoint import CodingWorkerHistoryCheckpointV1
from .product_worker_history_checkpoint_anchor import CodingWorkerCheckpointAnchorV1


class CodingWorkerRetirementPreviewError(WorkerOperationError):
    pass


@history_record
class CodingWorkerStreamRetirementPreviewV2(_PreviewMethods):
    _anchor_type = CodingWorkerCheckpointAnchorV1
    _checkpoint_type = CodingWorkerHistoryCheckpointV1
    _error_type = CodingWorkerRetirementPreviewError


preview_first_coding_worker_stream_retirement_v2 = (
    CodingWorkerStreamRetirementPreviewV2._from_sources
)


__all__ = [
    "CodingWorkerRetirementPreviewError",
    "CodingWorkerStreamRetirementPreviewV2",
    "preview_first_coding_worker_stream_retirement_v2",
]
