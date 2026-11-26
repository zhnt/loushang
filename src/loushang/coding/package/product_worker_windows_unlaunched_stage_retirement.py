"""Receipt-backed retirement of a settled, never-launched Windows Worker stage."""

from __future__ import annotations

from loushang.harness.package_product._windows_worker_retirement import (
    WindowsProductWorkerUnlaunchedStageRetirement,
)
from loushang.harness.worker.contracts import WorkerOperationError

from .legacy_windows_receipt import _receipt_io
from .product_worker_windows_launch_intent import _read_intent_under_gc_guard
from .product_worker_windows_recovery_inventory import _HISTORY_INVENTORY
from .product_worker_windows_reserved_review import (
    CodingWindowsWorkerReservedNoEffectReviewV1,
    _capture_reserved_stage,
)
from .product_worker_windows_stage_retirement import (
    CodingWindowsWorkerStageRetirementReceiptV1,
    WindowsWorkerRetirementRecords,
)
from .product_worker_windows_stage_retirement import (
    _operations as _complete_stage_retirement,
)
from .product_worker_windows_stage_review import _inspection


class CodingWindowsWorkerUnlaunchedRetirementError(WorkerOperationError):
    pass


_records = WindowsWorkerRetirementRecords(
    stem="worker-unlaunched-stage",
    review_type=CodingWindowsWorkerReservedNoEffectReviewV1,
    receipt_type=CodingWindowsWorkerStageRetirementReceiptV1,
    io=_receipt_io,
    error_type=CodingWindowsWorkerUnlaunchedRetirementError,
    start_invalid="coding_worker_unlaunched_retirement_start_invalid",
    receipt_invalid="coding_worker_unlaunched_retirement_receipt_invalid",
)


__all__ = [
    "CodingWindowsWorkerUnlaunchedRetirementError",
    "retire_coding_windows_product_worker_settled_unlaunched_stage",
]


_operations = WindowsProductWorkerUnlaunchedStageRetirement(
    records=_records,
    inspection=_inspection,
    histories=_HISTORY_INVENTORY,
    read_intent=_read_intent_under_gc_guard,
    capture_reserved=_capture_reserved_stage,
    physical=_complete_stage_retirement.physical,
    error_prefix="coding_worker_unlaunched_retirement",
    entry_product_id="coding",
    entry_required_message="Windows Worker unlaunched retirement requires a Product review",
)


retire_coding_windows_product_worker_settled_unlaunched_stage = _operations.retire
