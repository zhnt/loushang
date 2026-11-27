"""Canonical Windows Worker Product history-cutover record, without authority.

The record names one persisted checkpoint and its six semantic bases. It is
inert until a separate Product owner can atomically switch every reader and
writer and publish it under runtime quiescence and the GC write gate.
"""

from __future__ import annotations

from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._windows_base_names import (
    WINDOWS_WORKER_BASE_FILES as WINDOWS_WORKER_BASE_FILES,
)
from loushang.harness.worker.history._windows_base_names import (
    WINDOWS_WORKER_HISTORY_CUTOVER_NAME,
)
from loushang.harness.worker.history._windows_persisted import (
    _WindowsHistoryCutoverMethods,
)

from .product_worker_windows_persisted_bases import CodingWindowsWorkerPersistedBasesV1


@history_record
class CodingWindowsWorkerHistoryCutoverRecordV1(_WindowsHistoryCutoverMethods):
    _persisted_type = CodingWindowsWorkerPersistedBasesV1
    cutover_version: int = 1



CodingWindowsWorkerHistoryCutoverRecordV1._bind_record_schema()


__all__ = [
    "WINDOWS_WORKER_HISTORY_CUTOVER_NAME",
    "CodingWindowsWorkerHistoryCutoverRecordV1",
]
