"""Coding entry for the shared Windows Worker stage retirement operations."""

from loushang.harness.package_product._coding_windows_worker_retirement import (
    CodingWindowsWorkerPartialStageRetirementError as CodingWindowsWorkerPartialStageRetirementError,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    CodingWindowsWorkerStageRetirementError as CodingWindowsWorkerStageRetirementError,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    CodingWindowsWorkerStageRetirementReceiptV1 as CodingWindowsWorkerStageRetirementReceiptV1,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    CodingWindowsWorkerUnlaunchedRetirementError as CodingWindowsWorkerUnlaunchedRetirementError,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    bind_stage_retirement,
)
from loushang.harness.package_product._windows_worker_recovery import (
    WindowsWorkerRetirementProofs,
)

from .product_worker_windows_reserved_review import (
    CodingWindowsWorkerReservedNoEffectReviewV1,
)
from .product_worker_windows_stage_review import _STAGE_REVIEWS

_retirements = bind_stage_retirement(_STAGE_REVIEWS, CodingWindowsWorkerReservedNoEffectReviewV1)
_operations = _retirements.complete
_PARTIAL_STAGE = _retirements.partial
_CRASH_STAGE = _retirements.crash
_UNLAUNCHED_STAGE = _retirements.unlaunched
retire_coding_windows_product_worker_complete_stage = _operations.retire

__all__ = [
    "CodingWindowsWorkerStageRetirementError",
    "CodingWindowsWorkerStageRetirementReceiptV1",
    "retire_coding_windows_product_worker_complete_stage",
]


def _retirement_proofs() -> WindowsWorkerRetirementProofs:
    return WindowsWorkerRetirementProofs(
        partial=_PARTIAL_STAGE, crash=_CRASH_STAGE,
        unlaunched=_UNLAUNCHED_STAGE, complete=_operations,
    )
