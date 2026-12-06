"""Offline proof that a Windows Worker reservation began no native effect.

The Product reads its pinned payload, launch intent, provisioning reservation,
and absence of Supervisor history together. This review has no settlement or
cleanup authority by itself.
"""

from __future__ import annotations

from functools import partial

from loushang.harness.package_product._coding_windows_worker_launch_intent import (
    CodingWindowsWorkerLaunchIntentV1 as CodingWindowsWorkerLaunchIntentV1,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    CodingWindowsWorkerReservedNoEffectReviewV1,
    CodingWindowsWorkerReservedReviewError,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    CodingWindowsWorkerReservedSettlementError as CodingWindowsWorkerReservedSettlementError,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)

from .product_worker_windows_recovery_inventory import _STAGE_REVIEWS
from .product_worker_windows_recovery_inventory import (
    CodingWindowsWorkerRecoveryAttemptV1 as CodingWindowsWorkerRecoveryAttemptV1,
)


def review_coding_windows_product_worker_reserved_no_effect(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWindowsWorkerReservedNoEffectReviewV1:
    """Capture one exact Product stage while all Package runtimes are closed."""

    return _review_no_effect(product, attempt_id=attempt_id, settled=False)


def review_coding_windows_product_worker_settled_unlaunched(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWindowsWorkerReservedNoEffectReviewV1:
    """Capture a settled reservation with no Supervisor or native effect."""

    return _review_no_effect(product, attempt_id=attempt_id, settled=True)


_review_no_effect = partial(
    _STAGE_REVIEWS.review_no_effect,
    record_type=CodingWindowsWorkerReservedNoEffectReviewV1,
)


__all__ = [
    "CodingWindowsWorkerReservedNoEffectReviewV1",
    "CodingWindowsWorkerReservedReviewError",
    "review_coding_windows_product_worker_reserved_no_effect",
    "review_coding_windows_product_worker_settled_unlaunched",
]
