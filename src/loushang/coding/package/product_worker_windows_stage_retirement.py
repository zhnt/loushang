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

from .product_worker_windows_recovery_inventory import _STAGE_REVIEWS as _STAGE_REVIEWS
from .product_worker_windows_recovery_inventory import _retirements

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


_retirement_proofs = _retirements.proofs
