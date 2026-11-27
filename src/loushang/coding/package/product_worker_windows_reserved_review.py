"""Offline proof that a Windows Worker reservation began no native effect.

The Product reads its pinned payload, launch intent, provisioning reservation,
and absence of Supervisor history together. This review has no settlement or
cleanup authority by itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._windows_stage_review_wire import (
    _WindowsReservedStageReviewMethods,
)

from .product_worker_windows_launch_intent import (
    CodingWindowsWorkerLaunchIntentV1,
)
from .product_worker_windows_recovery_inventory import (
    CodingWindowsWorkerRecoveryAttemptV1,
)
from .product_worker_windows_stage_review import _STAGE_REVIEWS
from .product_worker_windows_stage_review import FileIdentity as FileIdentity


class CodingWindowsWorkerReservedReviewError(WorkerOperationError):
    pass


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerReservedNoEffectReviewV1(_WindowsReservedStageReviewMethods):
    _fingerprint_domain = b"loushang.coding-windows-worker-reserved-review/v1\x00"
    _attempt_type = CodingWindowsWorkerRecoveryAttemptV1
    _intent_type = CodingWindowsWorkerLaunchIntentV1
    _record_error = CodingWindowsWorkerReservedReviewError
    _record_error_code = "coding_worker_reserved_review_invalid"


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
_capture_reserved_stage = partial(
    _STAGE_REVIEWS.capture_reserved,
    record_type=CodingWindowsWorkerReservedNoEffectReviewV1,
    error_prefix="coding_worker_reserved",
)


_review_reserved_under_gc_guard = partial(
    _STAGE_REVIEWS.review_no_effect_under_guard,
    settled=False,
    record_type=CodingWindowsWorkerReservedNoEffectReviewV1,
)


__all__ = [
    "CodingWindowsWorkerReservedNoEffectReviewV1",
    "CodingWindowsWorkerReservedReviewError",
    "review_coding_windows_product_worker_reserved_no_effect",
    "review_coding_windows_product_worker_settled_unlaunched",
]


CodingWindowsWorkerReservedNoEffectReviewV1._bind_record_schema()
