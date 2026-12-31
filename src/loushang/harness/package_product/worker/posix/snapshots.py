"""Five-stream Product snapshots shared by retention, checkpoint and cutover."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypeVar

from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.worker.history.access import (
    PosixProductWorkerHistoryAccess,
)
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.worker._segmented_history import CodingWorkerSegmentedHistoryV1
from loushang.harness.worker.history._read_v2 import _CODING_HISTORY_READER
from loushang.harness.worker.history._snapshot import (
    CODING_WORKER_HISTORY_STREAM_STEMS as CODING_WORKER_HISTORY_STREAM_STEMS,
)
from loushang.harness.worker.history._snapshot import (
    CodingWorkerHistoryStreamSnapshotV1 as CodingWorkerHistoryStreamSnapshotV1,
)
from loushang.harness.worker.history._snapshot import (
    _SnapshotMethods,
)
from loushang.harness.worker.history._snapshot_io import SnapshotHistory

_SnapshotT = TypeVar("_SnapshotT", bound=_SnapshotMethods)


@dataclass(frozen=True, slots=True, kw_only=True)
class PosixProductWorkerSnapshots(SnapshotHistory[_SnapshotT]):
    """Read all five streams under the selected Product authority."""

    product_id: str
    product_label: str

    def _access(
        self, product: PosixLocalWheelProductSessionOwner,
        reason: str = "history streams require their Product",
    ) -> PosixProductWorkerHistoryAccess:
        return PosixProductWorkerHistoryAccess.require(
            product, product_id=self.product_id,
            unavailable=f"{self.product_label} Worker {reason}",
        )

    def read_product_histories(
        self, product: PosixLocalWheelProductSessionOwner
    ) -> tuple[CodingWorkerSegmentedHistoryV1, ...]:
        return self.read_histories(self._access(product))

    def capture_product(
        self, product: PosixLocalWheelProductSessionOwner
    ) -> tuple[_SnapshotT, ...]:
        return self.capture(self._access(product))

    def verify_product_extensions(
        self, product: PosixLocalWheelProductSessionOwner, *,
        previous: tuple[_SnapshotT, ...], current: tuple[_SnapshotT, ...],
    ) -> bool:
        reason = "stream extension requires its Product"
        return self.verify_extensions(
            self._access(product, reason), previous=previous, current=current,
            invalid_streams=f"{self.product_label} Worker {reason}",
        )


_CODING_POSIX_WORKER_SNAPSHOTS = PosixProductWorkerSnapshots(
    CodingWorkerHistoryStreamSnapshotV1,
    _CODING_HISTORY_READER,
    product_id="coding",
    product_label="Coding",
)

read_coding_worker_histories_under_gc_guard = _CODING_POSIX_WORKER_SNAPSHOTS.read_product_histories
capture_coding_worker_history_streams_under_gc_guard = _CODING_POSIX_WORKER_SNAPSHOTS.capture_product
verify_coding_worker_history_stream_extensions_under_gc_guard = _CODING_POSIX_WORKER_SNAPSHOTS.verify_product_extensions


__all__ = [
    "CODING_WORKER_HISTORY_STREAM_STEMS",
    "CodingWorkerHistoryStreamSnapshotV1",
    "capture_coding_worker_history_streams_under_gc_guard",
    "read_coding_worker_histories_under_gc_guard",
    "verify_coding_worker_history_stream_extensions_under_gc_guard",
]


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._posix_worker_snapshots"
)
