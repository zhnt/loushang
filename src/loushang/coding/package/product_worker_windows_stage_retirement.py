"""Offline, receipt-backed retirement of a clean Windows Worker stage.

Only a complete stage with settled native provisioning and a clean Supervisor
stop is accepted. A durable exact review precedes every deletion. Interrupted
member deletion is resumed from that review and never broadens its file set.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._windows_worker_recovery import (
    WindowsWorkerRetirementProofs,
)
from loushang.harness.package_product._windows_worker_retirement import (
    WindowsProductWorkerCompleteStageRetirement,
)
from loushang.harness.package_product._worker_windows_attempt import (
    WindowsWorkerRetirementRecords,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    _receipt_io,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._base_codec import bind_history_schema
from loushang.harness.worker.history._windows_recovery import (
    _WindowsStageRetirementReceiptMethods,
)

from .product_worker_windows_crash_stage_review import (
    CodingWindowsWorkerCrashStageReviewV1,
)
from .product_worker_windows_partial_stage_review import (
    CodingWindowsWorkerPartialStageReviewV1,
)
from .product_worker_windows_reserved_review import (
    CodingWindowsWorkerReservedNoEffectReviewV1,
)
from .product_worker_windows_stage_review import (
    _STAGE_REVIEWS,
    CodingWindowsWorkerStageReviewV1,
)


class CodingWindowsWorkerStageRetirementError(WorkerOperationError):
    pass


class CodingWindowsWorkerPartialStageRetirementError(WorkerOperationError):
    pass


class CodingWindowsWorkerUnlaunchedRetirementError(WorkerOperationError):
    pass


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerStageRetirementReceiptV1(
    _WindowsStageRetirementReceiptMethods
):
    _wire_error_type = CodingWindowsWorkerStageRetirementError
    _wire_error_code = "coding_worker_stage_retirement_receipt_invalid"


__all__ = [
    "CodingWindowsWorkerStageRetirementError",
    "CodingWindowsWorkerStageRetirementReceiptV1",
    "retire_coding_windows_product_worker_complete_stage",
]


_operations = WindowsProductWorkerCompleteStageRetirement(
    records=WindowsWorkerRetirementRecords(
        stem="worker-stage",
        review_type=CodingWindowsWorkerStageReviewV1,
        receipt_type=CodingWindowsWorkerStageRetirementReceiptV1,
        io=_receipt_io,
        error_type=CodingWindowsWorkerStageRetirementError,
        start_invalid="coding_worker_stage_retirement_start_invalid",
        root_intent_invalid="coding_worker_stage_retirement_root_intent_invalid",
        receipt_invalid="coding_worker_stage_retirement_receipt_invalid",
    ),
    reviews=_STAGE_REVIEWS,
    error_prefix="coding_worker_stage_retirement",
    entry_product_id="coding",
    entry_required_message="Windows Worker stage retirement requires a Product review",
)


_PARTIAL_STAGE = _operations.partial_stage(
    CodingWindowsWorkerPartialStageReviewV1,
    error_type=CodingWindowsWorkerPartialStageRetirementError,
    error_prefix="coding_worker_partial_retirement",
)
_CRASH_STAGE = _operations.crash_stage(CodingWindowsWorkerCrashStageReviewV1)
_UNLAUNCHED_STAGE = _operations.unlaunched_stage(
    CodingWindowsWorkerReservedNoEffectReviewV1,
    error_type=CodingWindowsWorkerUnlaunchedRetirementError,
    error_prefix="coding_worker_unlaunched_retirement",
)

retire_coding_windows_product_worker_complete_stage = _operations.retire


def _retirement_proofs() -> WindowsWorkerRetirementProofs:
    return WindowsWorkerRetirementProofs(
        partial=_PARTIAL_STAGE, crash=_CRASH_STAGE, unlaunched=_UNLAUNCHED_STAGE,
        complete=_operations,
    )
