"""Receipt-backed retirement of a settled, never-launched Windows Worker stage."""

from __future__ import annotations

from loushang.harness.worker.contracts import WorkerOperationError

from .product_worker_windows_reserved_review import (
    CodingWindowsWorkerReservedNoEffectReviewV1,
)
from .product_worker_windows_stage_retirement import (
    _operations as _complete_stage_retirement,
)


class CodingWindowsWorkerUnlaunchedRetirementError(WorkerOperationError):
    pass


_operations = _complete_stage_retirement.unlaunched_stage(
    CodingWindowsWorkerReservedNoEffectReviewV1,
    error_type=CodingWindowsWorkerUnlaunchedRetirementError,
    error_prefix="coding_worker_unlaunched_retirement",
)
retire_coding_windows_product_worker_settled_unlaunched_stage = _operations.retire


__all__ = [
    "CodingWindowsWorkerUnlaunchedRetirementError",
    "retire_coding_windows_product_worker_settled_unlaunched_stage",
]
