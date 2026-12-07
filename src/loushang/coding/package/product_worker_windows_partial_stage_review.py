"""Offline review of one unlaunched, marker-absent Windows Worker stage.

This is a read-only recovery input. A retained payload directory alone is not
deletion authority; the review refuses any launch, native, or Supervisor
history and captures every direct member through Product-pinned handles.
"""

from __future__ import annotations

from loushang.harness.package_product._coding_windows_worker_retirement import (
    _STAGE_REVIEWS,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    CodingWindowsWorkerPartialStageReviewError as CodingWindowsWorkerPartialStageReviewError,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    CodingWindowsWorkerPartialStageReviewV1 as CodingWindowsWorkerPartialStageReviewV1,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)


def review_coding_windows_product_worker_partial_stage(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWindowsWorkerPartialStageReviewV1:
    """Review a marker-absent stage under exclusive Package quiescence."""

    return _STAGE_REVIEWS.review_partial(
        product,
        attempt_id=attempt_id,
        record_type=CodingWindowsWorkerPartialStageReviewV1,
    )


__all__ = [
    "CodingWindowsWorkerPartialStageReviewError",
    "CodingWindowsWorkerPartialStageReviewV1",
    "review_coding_windows_product_worker_partial_stage",
]
