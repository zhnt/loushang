"""Offline, read-only review of a cleanly stopped Windows Worker payload.

This captures exact retained bytes and identities for a later retirement
transaction. It does not claim that deletion, Job recovery, or rotation has
occurred, and it grants no filesystem mutation authority by itself.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.foundation.windows_private_acl import (
    WindowsPrivateDirectoryAcl as WindowsPrivateDirectoryAcl,
)
from loushang.harness.package_product._windows_worker_recovery import (
    WindowsProductWorkerStageReviews,
)
from loushang.harness.package_product._worker_windows_attempt import (
    CapturedWindowsWorkerStage as _CapturedStageBytesV1,  # noqa: F401
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._windows_stage_review_wire import (
    FileIdentity as FileIdentity,
)
from loushang.harness.worker.history._windows_stage_review_wire import (
    _WindowsCompleteStageReviewMethods,
)

from .product_worker_windows_launch_intent import (
    CodingWindowsWorkerLaunchIntentV1,
    _read_intent_under_gc_guard,
)
from .product_worker_windows_recovery_inventory import _HISTORY_INVENTORY


class CodingWindowsWorkerStageReviewError(WorkerOperationError):
    pass


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerStageReviewV1(_WindowsCompleteStageReviewMethods):
    _fingerprint_domain = b"loushang.coding-windows-worker-stage-review/v1\x00"
    _record_error = CodingWindowsWorkerStageReviewError
    _record_error_code = "coding_worker_stage_review_record_invalid"


def review_coding_windows_product_worker_complete_stage(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWindowsWorkerStageReviewV1:
    """Review one retained, cleanly stopped stage under offline Product locks."""

    return _STAGE_REVIEWS.review_complete(product, attempt_id=attempt_id)


__all__ = [
    "CodingWindowsWorkerStageReviewError",
    "CodingWindowsWorkerStageReviewV1",
    "review_coding_windows_product_worker_complete_stage",
]


_STAGE_REVIEWS = WindowsProductWorkerStageReviews(
    histories=_HISTORY_INVENTORY,
    read_intent=_read_intent_under_gc_guard,
    intent_type=CodingWindowsWorkerLaunchIntentV1,
    complete_type=CodingWindowsWorkerStageReviewV1,
    complete_error_prefix="coding_worker_stage_review",
)
_inspection = _STAGE_REVIEWS.inspection
_capture_stage_bytes = _STAGE_REVIEWS.capture_complete
_review_complete_stage_under_gc_guard = _STAGE_REVIEWS.review_complete_under_guard

CodingWindowsWorkerStageReviewV1._bind_record_schema()
