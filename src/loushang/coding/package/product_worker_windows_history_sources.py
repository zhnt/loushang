"""Coding entry for guarded Windows Worker history source capture."""

from loushang.harness.package_product._coding_windows_worker_history_sources import (
    CodingWindowsWorkerHistorySemanticReadV1 as CodingWindowsWorkerHistorySemanticReadV1,
)
from loushang.harness.package_product._coding_windows_worker_history_sources import (
    bind_windows_worker_history_sources,
)
from loushang.harness.package_product._coding_windows_worker_recovery_inventory import (
    CodingWindowsWorkerOfflineRecoverySnapshotV1 as CodingWindowsWorkerOfflineRecoverySnapshotV1,
)
from loushang.harness.worker.history._windows_sources import (
    WINDOWS_WORKER_BASE_STAGE_NAMES as WINDOWS_WORKER_BASE_STAGE_NAMES,
)
from loushang.harness.worker.history._windows_sources import (
    CodingWindowsWorkerHistorySettlementReviewV1,
    CodingWindowsWorkerHistorySourceFileV1,
    CodingWindowsWorkerHistorySourceSnapshotV1,
)

from .product_worker_windows_gc_history import CodingWindowsWorkerGcHistoryAuthority
from .product_worker_windows_recovery_inventory import (
    _HISTORY_INVENTORY,
)

__all__ = [
    "CodingWindowsWorkerHistorySourceFileV1",
    "CodingWindowsWorkerHistorySourceSnapshotV1",
    "CodingWindowsWorkerHistorySettlementReviewV1",
    "CodingWindowsWorkerHistorySemanticReadV1",
    "capture_coding_windows_worker_history_sources",
    "read_coding_windows_worker_history_semantics",
    "review_coding_windows_worker_settled_history_sources",
]


_HISTORY_SOURCES = bind_windows_worker_history_sources(
    settlement_type=CodingWindowsWorkerGcHistoryAuthority,
    recovery_reader=_HISTORY_INVENTORY.inspect_offline_under_guard,
)


capture_coding_windows_worker_history_sources = _HISTORY_SOURCES.capture_sources
review_coding_windows_worker_settled_history_sources = (
    _HISTORY_SOURCES.review_settled_sources
)
read_coding_windows_worker_history_semantics = _HISTORY_SOURCES.read_semantics
_capture_coding_windows_worker_semantics_under_gc_guard = (
    _HISTORY_SOURCES.capture_semantics_under_guard
)
