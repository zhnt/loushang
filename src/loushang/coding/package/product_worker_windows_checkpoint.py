"""Coding inputs to the shared Windows Worker checkpoint operation."""

from loushang.harness.package_product._coding_windows_worker_checkpoint import (
    CodingWindowsWorkerHistoryCheckpointV1 as CodingWindowsWorkerHistoryCheckpointV1,
)
from loushang.harness.package_product._coding_windows_worker_checkpoint import (
    bind_windows_worker_history_commands,
)
from loushang.harness.package_product._coding_worker_windows_native_approval_journal import (
    CodingWindowsWorkerNativeApprovalJournal,
)

# Retained checkpoint annotations resolve through this published SDK path.
from loushang.harness.worker.history._windows_sources import (
    CodingWindowsWorkerHistorySourceSnapshotV1 as CodingWindowsWorkerHistorySourceSnapshotV1,
)

from .product_backup_types import observe_coding_worker_backup_references_under_gc_guard
from .product_worker_windows_history_sources import (
    _capture_coding_windows_worker_semantics_under_gc_guard,
)

_HISTORY_COMMANDS = bind_windows_worker_history_commands(
    capture_semantic=_capture_coding_windows_worker_semantics_under_gc_guard,
    observe_backup=observe_coding_worker_backup_references_under_gc_guard,
    approval_journal=CodingWindowsWorkerNativeApprovalJournal,
)

__all__ = ["CodingWindowsWorkerHistoryCheckpointV1"]
