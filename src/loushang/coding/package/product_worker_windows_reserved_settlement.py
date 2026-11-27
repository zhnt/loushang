"""Settle a reviewed Windows Worker reservation before any native effect.

The native bridge commits ``profile_effect`` before it invokes profile
creation. A retained revision-one ``reserved`` record therefore proves that
no native profile operation began, provided the exact Product attempt, launch
intent, payload, and absent Supervisor history still match. This operation
only advances that native journal; payload retirement is separate.
"""

from __future__ import annotations

import os

from loushang.harness.package_product._windows_worker_recovery import (
    settle_windows_product_worker_reserved_no_effect,
)
from loushang.harness.package_product._worker_windows_attempt import is_windows_product
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.worker.contracts import WorkerOperationError

from .product_worker_windows_reserved_review import (
    CodingWindowsWorkerReservedNoEffectReviewV1,
)
from .product_worker_windows_stage_review import _STAGE_REVIEWS


class CodingWindowsWorkerReservedSettlementError(WorkerOperationError):
    pass


def settle_coding_windows_product_worker_reserved_no_effect(
    product: WindowsLocalWheelProductSessionOwner,
    *,
    expected_review: CodingWindowsWorkerReservedNoEffectReviewV1,
) -> None:
    """Durably close an exact no-effect reservation under Product custody."""
    if not is_windows_product(product, "coding", os.name) or (
        type(expected_review) is not CodingWindowsWorkerReservedNoEffectReviewV1
    ):
        raise OSError("Windows Worker reserved settlement requires a Product review")
    settle_windows_product_worker_reserved_no_effect(
        product,
        expected_review=expected_review,
        reviews=_STAGE_REVIEWS,
        error_type=CodingWindowsWorkerReservedSettlementError,
        error_prefix="coding_worker_reserved_settlement",
    )


__all__ = [
    "CodingWindowsWorkerReservedSettlementError",
    "settle_coding_windows_product_worker_reserved_no_effect",
]
