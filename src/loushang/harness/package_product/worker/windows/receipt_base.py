"""Typed Windows Worker receipt sequence and tombstones at a cutover boundary.

This projection preserves historical allow joins. It does not commit a
Product cutover, replace the receipt journal, or authorize source deletion.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product.worker.authority.selection import (
    coding_worker_session_scope_id,
)
from loushang.harness.package_product.worker.windows.history_preparation import (
    CodingWindowsWorkerHistoryPreparationV1,
)
from loushang.harness.package_product.worker.windows.history_sources import (
    CodingWindowsWorkerHistorySemanticReadV1 as CodingWindowsWorkerHistorySemanticReadV1,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities
from loushang.harness.worker.history._base_codec import (
    bind_history_schema,
    history_record,
)
from loushang.harness.worker.history._opt_in import (
    CodingWorkerOptInDecisionV1,
)
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptRecordV1,
    _ReceiptReplayFields,
)
from loushang.harness.worker.history._windows_receipt_base import (
    _WindowsReceiptBaseMethods,
)
from loushang.harness.worker.product_activation import (
    _WINDOWS_LPAC_PROFILE_ID as CODING_PRODUCT_WORKER_WINDOWS_NATIVE_PROFILE_ID,
)


@history_record
class CodingWindowsWorkerReceiptReplayV1(_ReceiptReplayFields):
    retained_records: tuple[CodingWorkerReceiptRecordV1, ...]


@bind_history_schema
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


_seen: set[int] = set()
for _value in (
    CodingWindowsWorkerReceiptReplayV1,
    CodingWindowsWorkerReceiptSemanticBaseV1,
):
    _restore_identity(_value, __name__, "loushang.coding.package_product_worker_windows_receipt_base", _seen)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_worker_receipt_base"
)
