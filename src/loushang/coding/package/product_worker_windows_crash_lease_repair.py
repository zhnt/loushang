"""Repair a crashed Windows Worker lease after both native and process settlement."""

from __future__ import annotations

from typing import cast

from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    CodingWindowsWorkerCrashLeaseRepairReviewV1,
)
from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    CodingWindowsWorkerOrphanRuntimeReviewV1 as CodingWindowsWorkerOrphanRuntimeReviewV1,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
    PackageEpochRuntimeLeaseV1,
)


def review_coding_windows_product_worker_crash_lease_repair(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWindowsWorkerCrashLeaseRepairReviewV1:
    """Observe an orphan with complete native and Supervisor settlement."""
    from .product_worker_windows_crash_recovery import _recovery_program

    return cast(
        "CodingWindowsWorkerCrashLeaseRepairReviewV1",
        _recovery_program().review_lease(product, attempt_id=attempt_id),
    )


def repair_coding_windows_product_worker_crash_orphan_runtime(
    product: WindowsLocalWheelProductSessionOwner,
    *,
    expected_review: CodingWindowsWorkerCrashLeaseRepairReviewV1,
) -> PackageEpochRuntimeLeaseV1:
    """Recheck settlement under Package→Product locks before lease repair."""
    from .product_worker_windows_crash_recovery import _recovery_program

    return _recovery_program().repair_lease(product, expected_review=expected_review)


__all__ = [
    "CodingWindowsWorkerCrashLeaseRepairReviewV1",
    "repair_coding_windows_product_worker_crash_orphan_runtime",
    "review_coding_windows_product_worker_crash_lease_repair",
]
