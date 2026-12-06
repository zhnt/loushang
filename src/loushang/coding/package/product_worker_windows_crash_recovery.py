"""Coding Product Profile and compatibility entry for the existing Windows recovery owner."""

from __future__ import annotations

from typing import cast

from loushang.harness.package_product._windows_worker_recovery import (
    WindowsProductWorkerCrashRecovery,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
)

from .product_worker_windows_recovery_inventory import (
    _RECOVER_CRASH,
    _open_crash_recovery,
)


def recover_coding_windows_product_worker_crash_attempt(
    product: WindowsLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingProductWorkerRetainedAttemptV1:
    """Resume each completed edge without granting authority from a stale review."""
    return cast(
        CodingProductWorkerRetainedAttemptV1,
        _RECOVER_CRASH(product, attempt_id=attempt_id),
    )


def _recovery_program() -> WindowsProductWorkerCrashRecovery:
    return _open_crash_recovery()


__all__ = ["recover_coding_windows_product_worker_crash_attempt"]
