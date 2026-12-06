"""Coding Product Profile and compatibility entry for the existing Windows recovery owner."""

from __future__ import annotations

from functools import partial
from typing import cast

from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    bind_coding_windows_worker_crash_recovery,
)
from loushang.harness.package_product._windows_worker_recovery import (
    WindowsProductWorkerCrashRecovery,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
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
    from .product_worker_windows_cleanup_evidence import (
        CodingWindowsWorkerCleanupEvidenceAuthority,
    )
    from .product_worker_windows_stage_retirement import _CRASH_STAGE

    return bind_coding_windows_worker_crash_recovery(
        evidence_type=CodingWindowsWorkerCleanupEvidenceAuthority,
        stage_retirement=_CRASH_STAGE,
    )


_RECOVER_CRASH = partial(
    WindowsProductWorkerCrashRecovery.open_and_recover,
    product_id="coding",
    open_program=_recovery_program,
    unavailable="Windows Worker crash recovery requires its Coding Product",
)


__all__ = ["recover_coding_windows_product_worker_crash_attempt"]
