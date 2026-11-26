"""Receipt-backed offline retirement for an unlaunched Windows Worker stage."""

from __future__ import annotations

from loushang.harness.package_product._windows_worker_retirement import (
    WindowsProductWorkerPartialStageRetirement,
)
from loushang.harness.worker.contracts import WorkerOperationError

from .legacy_windows_receipt import _receipt_io
from .product_worker_windows_partial_stage_review import (
    CodingWindowsWorkerPartialStageReviewV1,
    _review_partial_tree,
)
from .product_worker_windows_recovery_inventory import _HISTORY_INVENTORY
from .product_worker_windows_stage_retirement import (
    CodingWindowsWorkerStageRetirementReceiptV1,
    WindowsWorkerRetirementRecords,
)
from .product_worker_windows_stage_retirement import (
    _operations as _complete_stage_retirement,
)
from .product_worker_windows_stage_review import _inspection


class CodingWindowsWorkerPartialStageRetirementError(WorkerOperationError):
    pass


_records = WindowsWorkerRetirementRecords(
    stem="worker-partial-stage",
    review_type=CodingWindowsWorkerPartialStageReviewV1,
    receipt_type=CodingWindowsWorkerStageRetirementReceiptV1,
    io=_receipt_io,
    error_type=CodingWindowsWorkerPartialStageRetirementError,
    start_invalid="coding_worker_partial_retirement_start_invalid",
    receipt_invalid="coding_worker_partial_retirement_receipt_invalid",
)


__all__ = [
    "CodingWindowsWorkerPartialStageRetirementError",
    "retire_coding_windows_product_worker_partial_stage",
]


_operations = WindowsProductWorkerPartialStageRetirement(
    records=_records,
    inspection=_inspection,
    histories=_HISTORY_INVENTORY,
    capture_partial=_review_partial_tree,
    physical=_complete_stage_retirement.physical,
    error_prefix="coding_worker_partial_retirement",
    entry_product_id="coding",
    entry_required_message="Windows Worker partial retirement requires a Product review",
)


retire_coding_windows_product_worker_partial_stage = _operations.retire
