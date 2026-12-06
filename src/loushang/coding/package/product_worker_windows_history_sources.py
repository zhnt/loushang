"""Read-only Windows Worker history source inventory for a future cutover.

This captures byte identities under Product quiescence. It grants no history
retirement, new Worker attempt, or Package GC authority.
"""

from __future__ import annotations

from loushang.harness.package_product._windows_worker_history import (
    WindowsProductWorkerHistorySources,
    _WindowsHistorySemanticReadMethods,
)
from loushang.harness.worker.history._base_codec import history_record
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
    CodingWindowsWorkerOfflineRecoverySnapshotV1,
)


@history_record
class CodingWindowsWorkerHistorySemanticReadV1(_WindowsHistorySemanticReadMethods):
    """One source/semantic read under shared Product locks, without cutover."""

    _source_snapshot_type = CodingWindowsWorkerHistorySourceSnapshotV1
    _recovery_snapshot_type = CodingWindowsWorkerOfflineRecoverySnapshotV1

    source_snapshot: CodingWindowsWorkerHistorySourceSnapshotV1
    offline_recovery: CodingWindowsWorkerOfflineRecoverySnapshotV1


__all__ = [
    "CodingWindowsWorkerHistorySourceFileV1",
    "CodingWindowsWorkerHistorySourceSnapshotV1",
    "CodingWindowsWorkerHistorySettlementReviewV1",
    "CodingWindowsWorkerHistorySemanticReadV1",
    "capture_coding_windows_worker_history_sources",
    "read_coding_windows_worker_history_semantics",
    "review_coding_windows_worker_settled_history_sources",
]


_HISTORY_SOURCES: WindowsProductWorkerHistorySources[
    CodingWindowsWorkerHistorySourceSnapshotV1,
    CodingWindowsWorkerHistorySemanticReadV1,
    CodingWindowsWorkerHistorySettlementReviewV1,
] = WindowsProductWorkerHistorySources(
    product_id="coding",
    snapshot_type=CodingWindowsWorkerHistorySourceSnapshotV1,
    semantic_type=CodingWindowsWorkerHistorySemanticReadV1,
    settlement_review=CodingWindowsWorkerHistorySettlementReviewV1.create,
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
