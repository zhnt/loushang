"""Canonical Windows Worker Product history-cutover record, without authority.

The record names one persisted checkpoint and its six semantic bases. It is
inert until a separate Product owner can atomically switch every reader and
writer and publish it under runtime quiescence and the GC write gate.
"""

from __future__ import annotations

from loushang.harness.package_product._coding_windows_worker_persisted_bases import (
    CodingWindowsWorkerPersistedBasesV1,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.history._base_codec import wire_history_record
from loushang.harness.worker.history._windows_base_names import (
    WINDOWS_WORKER_BASE_FILES as WINDOWS_WORKER_BASE_FILES,
)
from loushang.harness.worker.history._windows_base_names import (
    WINDOWS_WORKER_HISTORY_CUTOVER_NAME,
)
from loushang.harness.worker.history._windows_persisted import (
    _WindowsHistoryCutoverMethods,
)


@wire_history_record
class CodingWindowsWorkerHistoryCutoverRecordV1(_WindowsHistoryCutoverMethods):
    _persisted_type = CodingWindowsWorkerPersistedBasesV1
    cutover_version: int = 1


__all__ = [
    "WINDOWS_WORKER_HISTORY_CUTOVER_NAME",
    "CodingWindowsWorkerHistoryCutoverRecordV1",
]


_restore_identity(
    CodingWindowsWorkerHistoryCutoverRecordV1, __name__, "loushang.coding.package_product_worker_windows_history_cutover_record", set()
)
