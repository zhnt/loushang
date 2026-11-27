"""Offline, receipt-backed retirement of a clean Windows Worker stage.

Only a complete stage with settled native provisioning and a clean Supervisor
stop is accepted. A durable exact review precedes every deletion. Interrupted
member deletion is resumed from that review and never broadens its file set.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._windows_worker_retirement import (
    WindowsProductWorkerCompleteStageRetirement,
)
from loushang.harness.package_product._worker_windows_attempt import (
    WindowsWorkerRetirementRecords,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._windows_recovery import (
    _WindowsStageRetirementReceiptMethods,
)

from .legacy_windows_receipt import _receipt_io
from .product_worker_windows_launch_intent import _read_intent_under_gc_guard
from .product_worker_windows_recovery_inventory import _HISTORY_INVENTORY
from .product_worker_windows_stage_review import (
    CodingWindowsWorkerStageReviewV1,
    _inspection,
    _review_complete_stage_under_gc_guard,
)


class CodingWindowsWorkerStageRetirementError(WorkerOperationError):
    pass


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerStageRetirementReceiptV1(
    _WindowsStageRetirementReceiptMethods
):
    _wire_error_type = CodingWindowsWorkerStageRetirementError
    _wire_error_code = "coding_worker_stage_retirement_receipt_invalid"


CodingWindowsWorkerStageRetirementReceiptV1._bind_record_schema()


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
    histories=_HISTORY_INVENTORY,
    read_intent=_read_intent_under_gc_guard,
    review_stage=_review_complete_stage_under_gc_guard,
    inspection=_inspection,
    error_prefix="coding_worker_stage_retirement",
    entry_product_id="coding",
    entry_required_message="Windows Worker stage retirement requires a Product review",
)


retire_coding_windows_product_worker_complete_stage = _operations.retire
