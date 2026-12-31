"""Read-only Windows Worker history source inventory for a future cutover.

This captures byte identities under Product quiescence. It grants no history
retirement, new Worker attempt, or Package GC authority.
"""

from __future__ import annotations

from collections.abc import Callable

from loushang.harness.package_product._coding_windows_worker_retirement import (
    _HISTORY_INVENTORY,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    CodingWindowsWorkerGcHistoryAuthority as CodingWindowsWorkerGcHistoryAuthority,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.worker.windows.history import (
    WindowsHistorySettlement,
    WindowsProductWorkerHistorySources,
    _WindowsHistorySemanticReadMethods,
)
from loushang.harness.package_product.worker.windows.recovery_inventory import (
    CodingWindowsWorkerOfflineRecoverySnapshotV1,
    _CodingWindowsWorkerHistories,
)
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._windows_sources import (
    WINDOWS_WORKER_BASE_STAGE_NAMES as WINDOWS_WORKER_BASE_STAGE_NAMES,
)
from loushang.harness.worker.history._windows_sources import (
    CodingWindowsWorkerHistorySettlementReviewV1,
)
from loushang.harness.worker.history._windows_sources import (
    CodingWindowsWorkerHistorySourceFileV1 as CodingWindowsWorkerHistorySourceFileV1,
)
from loushang.harness.worker.history._windows_sources import (
    CodingWindowsWorkerHistorySourceSnapshotV1 as CodingWindowsWorkerHistorySourceSnapshotV1,
)


@history_record
class CodingWindowsWorkerHistorySemanticReadV1(_WindowsHistorySemanticReadMethods):
    """One source/semantic read under shared Product locks, without cutover."""

    _source_snapshot_type = CodingWindowsWorkerHistorySourceSnapshotV1
    _recovery_snapshot_type = CodingWindowsWorkerOfflineRecoverySnapshotV1

    source_snapshot: CodingWindowsWorkerHistorySourceSnapshotV1
    offline_recovery: CodingWindowsWorkerOfflineRecoverySnapshotV1


_CodingWindowsHistorySources = WindowsProductWorkerHistorySources[
    CodingWindowsWorkerHistorySourceSnapshotV1,
    CodingWindowsWorkerHistorySemanticReadV1,
    CodingWindowsWorkerHistorySettlementReviewV1,
]


def bind_windows_worker_history_sources(
    *,
    settlement_type: Callable[[WindowsLocalWheelProductSessionOwner], WindowsHistorySettlement],
    inventory: _CodingWindowsWorkerHistories,
) -> _CodingWindowsHistorySources:
    return WindowsProductWorkerHistorySources(
        product_id="coding",
        snapshot_type=CodingWindowsWorkerHistorySourceSnapshotV1,
        semantic_type=CodingWindowsWorkerHistorySemanticReadV1,
        settlement_review=CodingWindowsWorkerHistorySettlementReviewV1.create,
        settlement_type=settlement_type,
        recovery_reader=inventory.inspect_offline_under_guard,
    )


_HISTORY_SOURCES = bind_windows_worker_history_sources(
    settlement_type=CodingWindowsWorkerGcHistoryAuthority,
    inventory=_HISTORY_INVENTORY,
)
capture_coding_windows_worker_history_sources = _HISTORY_SOURCES.capture_sources
review_coding_windows_worker_settled_history_sources = _HISTORY_SOURCES.review_settled_sources
read_coding_windows_worker_history_semantics = _HISTORY_SOURCES.read_semantics


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_worker_history_sources"
)
