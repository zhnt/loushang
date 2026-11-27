"""Receipt-backed offline retirement for an unlaunched Windows Worker stage."""

from __future__ import annotations

from loushang.harness.worker.contracts import WorkerOperationError

from .product_worker_windows_partial_stage_review import (
    CodingWindowsWorkerPartialStageReviewV1,
    _review_partial_tree,
)
from .product_worker_windows_stage_retirement import (
    _operations as _complete_stage_retirement,
)


class CodingWindowsWorkerPartialStageRetirementError(WorkerOperationError):
    pass


_operations = _complete_stage_retirement.partial_stage(
    CodingWindowsWorkerPartialStageReviewV1,
    _review_partial_tree,
    error_type=CodingWindowsWorkerPartialStageRetirementError,
    error_prefix="coding_worker_partial_retirement",
)
retire_coding_windows_product_worker_partial_stage = _operations.retire


__all__ = [
    "CodingWindowsWorkerPartialStageRetirementError",
    "retire_coding_windows_product_worker_partial_stage",
]
