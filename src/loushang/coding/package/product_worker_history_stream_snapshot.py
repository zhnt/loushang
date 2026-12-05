"""Authenticated Linux Product Worker snapshots for retention checkpoints."""

from __future__ import annotations

from loushang.harness.package_product._posix_worker_snapshots import (
    PosixProductWorkerSnapshots,
)
from loushang.harness.worker.history._base_codec import history_record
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
from loushang.harness.worker.history._snapshot_io import (
    SnapshotHistory as SnapshotHistory,
)


@history_record
class CodingWorkerHistoryStreamSnapshotV1(_SnapshotMethods):
    pass


CodingWorkerHistoryStreamSnapshotV1._snapshot_type = CodingWorkerHistoryStreamSnapshotV1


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


_SNAPSHOT_HISTORY = PosixProductWorkerSnapshots(
    CodingWorkerHistoryStreamSnapshotV1, _retained_snapshot_reader,
    product_id="coding", product_label="Coding",
)

read_coding_worker_histories_under_gc_guard = _SNAPSHOT_HISTORY.read_product_histories
capture_coding_worker_history_streams_under_gc_guard = _SNAPSHOT_HISTORY.capture_product
verify_coding_worker_history_stream_extensions_under_gc_guard = _SNAPSHOT_HISTORY.verify_product_extensions
