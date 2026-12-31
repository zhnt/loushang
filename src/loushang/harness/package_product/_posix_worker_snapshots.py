"""Compatibility exports for worker.posix.snapshots."""

from .worker.posix import snapshots as _impl
from .worker.posix.snapshots import __all__ as __all__
from .worker.posix.snapshots import _SnapshotT as _SnapshotT
from .worker.posix.snapshots import (
    capture_coding_worker_history_streams_under_gc_guard as capture_coding_worker_history_streams_under_gc_guard,
)
from .worker.posix.snapshots import (
    verify_coding_worker_history_stream_extensions_under_gc_guard as verify_coding_worker_history_stream_extensions_under_gc_guard,
)

CODING_WORKER_HISTORY_STREAM_STEMS = _impl.CODING_WORKER_HISTORY_STREAM_STEMS
CodingWorkerHistoryStreamSnapshotV1 = _impl.CodingWorkerHistoryStreamSnapshotV1
PosixProductWorkerSnapshots = _impl.PosixProductWorkerSnapshots
_CODING_POSIX_WORKER_SNAPSHOTS = _impl._CODING_POSIX_WORKER_SNAPSHOTS
read_coding_worker_histories_under_gc_guard = _impl.read_coding_worker_histories_under_gc_guard
