"""Authenticated Linux Product Worker snapshots for retention checkpoints."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from typing import cast

from loushang.harness.package_product._worker_history_access import (
    PosixProductWorkerHistoryAccess,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.worker._segmented_history import CodingWorkerSegmentedHistoryV1
from loushang.harness.worker.history._read_v2 import RetainedHistoryReader
from loushang.harness.worker.history._snapshot import (
    CODING_WORKER_HISTORY_STREAM_STEMS as CODING_WORKER_HISTORY_STREAM_STEMS,
)
from loushang.harness.worker.history._snapshot import (
    _SnapshotMethods,
)
from loushang.harness.worker.history._snapshot import (
    _stream_fingerprint as _stream_fingerprint,
)
from loushang.harness.worker.history._snapshot_io import SnapshotHistory


@dataclass(frozen=True, slots=True)
class CodingWorkerHistoryStreamSnapshotV1(_SnapshotMethods):
    stem: str
    active_generation: int
    last_sealed_revision: int
    total_revision: int
    segment_byte_counts: tuple[int, ...]
    segment_digests: tuple[str, ...]
    fingerprint: str


CodingWorkerHistoryStreamSnapshotV1._snapshot_type = CodingWorkerHistoryStreamSnapshotV1
_require_stream_access = partial(
    PosixProductWorkerHistoryAccess.require, product_id="coding",
    unavailable="Coding Worker history streams require their Product",
)


def read_coding_worker_histories_under_gc_guard(
    product: PosixLocalWheelProductSessionOwner,
) -> tuple[CodingWorkerSegmentedHistoryV1, ...]:
    """Read all five strict V1 streams under Product GC admission."""
    return _SNAPSHOT_HISTORY.read_histories(_require_stream_access(product))


def capture_coding_worker_history_streams_under_gc_guard(
    product: PosixLocalWheelProductSessionOwner,
) -> tuple[CodingWorkerHistoryStreamSnapshotV1, ...]:
    """Capture all five strict streams while Product GC admission is held."""
    return cast(
        tuple[CodingWorkerHistoryStreamSnapshotV1, ...],
        _SNAPSHOT_HISTORY.capture(_require_stream_access(product)),
    )


def verify_coding_worker_history_stream_extensions_under_gc_guard(
    product: PosixLocalWheelProductSessionOwner,
    *,
    previous: tuple[CodingWorkerHistoryStreamSnapshotV1, ...],
    current: tuple[CodingWorkerHistoryStreamSnapshotV1, ...],
) -> bool:
    """Reopen all five exact streams and prove their checkpointed byte prefixes."""
    unavailable = "Coding Worker stream extension requires its Product"
    access = _require_stream_access(product, unavailable=unavailable)
    if (
        tuple(item.stem for item in previous) != CODING_WORKER_HISTORY_STREAM_STEMS
        or tuple(item.stem for item in current) != CODING_WORKER_HISTORY_STREAM_STEMS
    ):
        raise ValueError(unavailable)
    return _SNAPSHOT_HISTORY.verify_extensions(access, previous=previous, current=current)


__all__ = [
    "CODING_WORKER_HISTORY_STREAM_STEMS",
    "CodingWorkerHistoryStreamSnapshotV1",
    "capture_coding_worker_history_streams_under_gc_guard",
    "read_coding_worker_histories_under_gc_guard",
    "verify_coding_worker_history_stream_extensions_under_gc_guard",
]


def _retained_snapshot_reader() -> RetainedHistoryReader:
    from .product_worker_history_read_v2 import _HISTORY_READER

    return _HISTORY_READER


_SNAPSHOT_HISTORY = SnapshotHistory(
    CodingWorkerHistoryStreamSnapshotV1, _retained_snapshot_reader
)
