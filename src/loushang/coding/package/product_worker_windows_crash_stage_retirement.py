"""Receipt-backed deletion of a fully settled Windows Worker crash stage."""

from __future__ import annotations

from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)

from .product_worker_windows_crash_stage_review import (
    CodingWindowsWorkerCrashStageReviewV1,
)
from .product_worker_windows_stage_retirement import (
    CodingWindowsWorkerStageRetirementReceiptV1,
)
from .product_worker_windows_stage_retirement import (
    _operations as _complete_stage_retirement,
)


def retire_coding_windows_product_worker_crash_stage(
    product: WindowsLocalWheelProductSessionOwner,
    *,
    expected_review: CodingWindowsWorkerCrashStageReviewV1,
) -> CodingWindowsWorkerStageRetirementReceiptV1:
    """Recheck durable crash proof, then delete only reviewed stage members."""
    return _operations.retire(product, expected_review=expected_review)


_operations = _complete_stage_retirement.crash_stage(
    CodingWindowsWorkerCrashStageReviewV1,
)


__all__ = ["retire_coding_windows_product_worker_crash_stage"]
