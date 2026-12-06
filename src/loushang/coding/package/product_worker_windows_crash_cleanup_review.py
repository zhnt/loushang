"""Read-only Product proof for a retained Windows LPAC crash cleanup attempt.

This review never carries a native spec or grants a cleanup effect. A writer
must repeat every observation while holding its Package and Product locks.
"""

from __future__ import annotations

from typing import cast

from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    CodingWindowsWorkerCrashCleanupReviewError,
    CodingWindowsWorkerCrashCleanupReviewV1,
)
from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    CodingWindowsWorkerOrphanRuntimeReviewV1 as CodingWindowsWorkerOrphanRuntimeReviewV1,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)


def review_coding_windows_product_worker_crash_cleanup(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWindowsWorkerCrashCleanupReviewV1:
    """Join an orphan, exact stage and current LPAC spec without an effect."""
    from .product_worker_windows_crash_recovery import _recovery_program

    return cast(
        "CodingWindowsWorkerCrashCleanupReviewV1",
        _recovery_program().review_cleanup(product, attempt_id=attempt_id),
    )


__all__ = [
    "CodingWindowsWorkerCrashCleanupReviewError",
    "CodingWindowsWorkerCrashCleanupReviewV1",
    "review_coding_windows_product_worker_crash_cleanup",
]
