"""Offline review of one unlaunched, marker-absent Windows Worker stage.

This is a read-only recovery input. A retained payload directory alone is not
deletion authority; the review refuses any launch, native, or Supervisor
history and captures every direct member through Product-pinned handles.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._windows_stage_review_wire import (
    _WindowsPartialStageReviewMethods,
)

from .product_worker_windows_stage_review import _STAGE_REVIEWS
from .product_worker_windows_stage_review import FileIdentity as FileIdentity


class CodingWindowsWorkerPartialStageReviewError(WorkerOperationError):
    pass


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerPartialStageReviewV1(_WindowsPartialStageReviewMethods):
    _fingerprint_domain = b"loushang.coding-windows-worker-partial-stage-review/v1\x00"
    _record_error = CodingWindowsWorkerPartialStageReviewError
    _record_error_code = "coding_worker_partial_stage_review_invalid"


def review_coding_windows_product_worker_partial_stage(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWindowsWorkerPartialStageReviewV1:
    """Review a marker-absent stage under exclusive Package quiescence."""

    return _STAGE_REVIEWS.review_partial(
        product,
        attempt_id=attempt_id,
        record_type=CodingWindowsWorkerPartialStageReviewV1,
        error_prefix="coding_worker_partial_stage",
    )


_review_partial_tree = partial(
    _STAGE_REVIEWS.capture_partial,
    record_type=CodingWindowsWorkerPartialStageReviewV1,
    error_prefix="coding_worker_partial_stage",
)


__all__ = [
    "CodingWindowsWorkerPartialStageReviewError",
    "CodingWindowsWorkerPartialStageReviewV1",
    "review_coding_windows_product_worker_partial_stage",
]


CodingWindowsWorkerPartialStageReviewV1._bind_record_schema()
