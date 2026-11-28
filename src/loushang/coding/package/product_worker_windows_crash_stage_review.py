"""Read-only, exact stage review after a Windows Worker crash lease is repaired."""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.worker.history._base_codec import bind_history_schema
from loushang.harness.worker.history._windows_stage_review_wire import (
    _WindowsCrashStageReviewMethods,
)

from .product_worker_windows_stage_review import FileIdentity as FileIdentity


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerCrashStageReviewV1(_WindowsCrashStageReviewMethods):
    _fingerprint_domain = b"loushang.coding-windows-worker-crash-stage-review/v1\x00"


def review_coding_windows_product_worker_crash_stage(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWindowsWorkerCrashStageReviewV1:
    """Capture a fully settled crash stage while Package leases are quiescent."""
    from .product_worker_windows_crash_recovery import _recovery_program

    return cast(
        "CodingWindowsWorkerCrashStageReviewV1",
        _recovery_program().review_stage(product, attempt_id=attempt_id),
    )


__all__ = [
    "CodingWindowsWorkerCrashStageReviewV1",
    "review_coding_windows_product_worker_crash_stage",
]
