"""Coding inputs to the shared Windows Worker checkpoint operation."""

from loushang.harness.package_product._coding_backup_topology import (
    observe_coding_worker_backup_references_under_gc_guard,
)
from loushang.harness.package_product._coding_windows_worker_checkpoint import (
    CodingWindowsWorkerHistoryCheckpointV1 as CodingWindowsWorkerHistoryCheckpointV1,
)
from loushang.harness.package_product._coding_windows_worker_checkpoint import (
    bind_windows_worker_history_commands,
)

# Retained checkpoint annotations resolve through this published SDK path.
from loushang.harness.worker.history._windows_sources import (
    CodingWindowsWorkerHistorySourceSnapshotV1 as CodingWindowsWorkerHistorySourceSnapshotV1,
)

from .product_worker_windows_history_sources import _HISTORY_SOURCES

_HISTORY_COMMANDS = bind_windows_worker_history_commands(
    sources=_HISTORY_SOURCES,
    observe_backup=observe_coding_worker_backup_references_under_gc_guard,
)

__all__ = ["CodingWindowsWorkerHistoryCheckpointV1"]
