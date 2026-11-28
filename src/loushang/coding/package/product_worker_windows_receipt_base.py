"""Typed Windows Worker receipt sequence and tombstones at a cutover boundary.

This projection preserves historical allow joins. It does not commit a
Product cutover, replace the receipt journal, or authorize source deletion.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._receipts import _ReceiptReplayFields
from loushang.harness.worker.history._windows_receipt_base import (
    _WindowsReceiptBaseMethods,
)

from .product_worker_opt_in import CodingWorkerOptInDecisionV1
from .product_worker_policy import (
    CODING_PRODUCT_WORKER_WINDOWS_NATIVE_PROFILE_ID,
    coding_worker_session_scope_id,
)
from .product_worker_receipt import CodingWorkerReceiptRecordV1
from .product_worker_windows_history_preparation import (
    CodingWindowsWorkerHistoryPreparationV1,
)
from .product_worker_windows_history_sources import (
    CodingWindowsWorkerHistorySemanticReadV1 as CodingWindowsWorkerHistorySemanticReadV1,
)


@history_record
class CodingWindowsWorkerReceiptReplayV1(_ReceiptReplayFields):
    retained_records: tuple[CodingWorkerReceiptRecordV1, ...]


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerReceiptSemanticBaseV1(
    _WindowsReceiptBaseMethods[CodingWindowsWorkerReceiptReplayV1]
):
    _preparation_type = CodingWindowsWorkerHistoryPreparationV1
    _decision_type = CodingWorkerOptInDecisionV1
    _record_type = CodingWorkerReceiptRecordV1
    _replay_type = CodingWindowsWorkerReceiptReplayV1
    _native_profile_id = CODING_PRODUCT_WORKER_WINDOWS_NATIVE_PROFILE_ID
    _session_scope_id = staticmethod(coding_worker_session_scope_id)
    _product_id = "coding"
    _native_platform = "windows-amd64"


__all__ = [
    "CodingWindowsWorkerReceiptReplayV1",
    "CodingWindowsWorkerReceiptSemanticBaseV1",
]


CodingWindowsWorkerReceiptSemanticBaseV1._bind_record_schema()
