"""Coding Product Profile and compatibility entry for the existing Windows recovery owner."""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, cast

from loushang.harness.package_product._windows_worker_recovery import (
    WindowsProductWorkerCrashRecovery,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)

from .product_worker_activation_history import CodingProductWorkerRetainedAttemptV1

if TYPE_CHECKING:
    from loushang.harness.package_product._windows_worker_recovery import (
        CrashStageRetirementProfile,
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
    from . import product_worker_windows_cleanup_evidence as evidence
    from . import product_worker_windows_crash_cleanup_review as cleanup
    from . import product_worker_windows_crash_lease_repair as lease
    from . import product_worker_windows_crash_native_settlement as native
    from . import product_worker_windows_crash_stage_retirement as retirement
    from . import product_worker_windows_installed_backend as backend
    from .product_worker_activation_state import (
        open_coding_windows_product_worker_activation_state_store,
    )

    return WindowsProductWorkerCrashRecovery(
        record_type=lease.CodingWindowsWorkerCrashLeaseRepairReviewV1,
        cleanup_type=cleanup.CodingWindowsWorkerCrashCleanupReviewV1,
        cleanup_error=cleanup.CodingWindowsWorkerCrashCleanupReviewError,
        cleanup_error_prefix="coding_worker_crash_cleanup",
        read_backend=backend.read_coding_windows_worker_installed_backend_release,
        settlement_type=native.CodingWindowsWorkerCrashNativeSettlementV1,
        evidence_type=evidence.CodingWindowsWorkerCleanupEvidenceAuthority,
        state_store=open_coding_windows_product_worker_activation_state_store,
        stage_retirement=cast(
            "CrashStageRetirementProfile",
            retirement._operations,
        ),
    )


_RECOVER_CRASH = partial(
    WindowsProductWorkerCrashRecovery.open_and_recover,
    product_id="coding",
    open_program=_recovery_program,
    unavailable="Windows Worker crash recovery requires its Coding Product",
)


__all__ = ["recover_coding_windows_product_worker_crash_attempt"]
