"""Canonical Windows Worker history checkpoint record.

The record binds source bytes, semantic bases, and Product reference closure.
Publication and an eventual owner switch must provide separate authority.
"""

from __future__ import annotations

from loushang.harness.package_product._windows_worker_history import (
    WindowsProductWorkerHistoryCommands,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._windows_checkpoint import (
    _WindowsHistoryCheckpointMethods,
)

from .product_backup_types import observe_coding_worker_backup_references_under_gc_guard
from .product_worker_native_approval import CodingWorkerNativeApprovalDecisionV1
from .product_worker_windows_history_join import (
    CodingWindowsWorkerHistorySemanticJoinV1,
)
from .product_worker_windows_history_preparation import (
    CodingWindowsWorkerHistoryPreparationV1,
    _receipt_io,
)
from .product_worker_windows_history_sources import (
    CodingWindowsWorkerHistorySourceSnapshotV1,
    _capture_coding_windows_worker_semantics_under_gc_guard,
)
from .product_worker_windows_native_approval_journal import (
    CodingWindowsWorkerNativeApprovalJournal,
)
from .product_worker_windows_package_references import (
    CodingWindowsWorkerPackageReferenceReviewV1,
)


@history_record
class CodingWindowsWorkerHistoryCheckpointV1(_WindowsHistoryCheckpointMethods):
    _join_type = CodingWindowsWorkerHistorySemanticJoinV1
    """An exact pre-cutover commitment to six source-bound semantic bases."""

    _source_snapshot_type = CodingWindowsWorkerHistorySourceSnapshotV1
    _package_reference_type = CodingWindowsWorkerPackageReferenceReviewV1
    _native_approval_type = CodingWorkerNativeApprovalDecisionV1
    _backup_topology_prefix = "coding-product-backup-types:"

    source_snapshot: CodingWindowsWorkerHistorySourceSnapshotV1


CodingWindowsWorkerHistoryCheckpointV1._bind_record_schema()


_HISTORY_COMMANDS = WindowsProductWorkerHistoryCommands(
    product_id="coding",
    preparation_type=CodingWindowsWorkerHistoryPreparationV1,
    reference_type=CodingWindowsWorkerPackageReferenceReviewV1,
    checkpoint_type=CodingWindowsWorkerHistoryCheckpointV1,
    capture_semantic=_capture_coding_windows_worker_semantics_under_gc_guard,
    observe_backup=observe_coding_worker_backup_references_under_gc_guard,
    approval_journal=CodingWindowsWorkerNativeApprovalJournal,
    io=_receipt_io,
)


def read_coding_windows_worker_history_checkpoint(
    product: WindowsLocalWheelProductSessionOwner,
) -> CodingWindowsWorkerHistoryCheckpointV1:
    """Reprove published checkpoint bytes against the current guarded Product."""

    return _HISTORY_COMMANDS.read_checkpoint(product)


def publish_coding_windows_worker_history_checkpoint(
    product: WindowsLocalWheelProductSessionOwner,
) -> CodingWindowsWorkerHistoryCheckpointV1:
    """Publish exact pre-cutover bytes under Package quiescence and the GC gate.

    The old journals remain authoritative. A staged retry is completed only
    when its full record still equals the freshly joined Product state.
    """

    return _HISTORY_COMMANDS.publish_checkpoint(product)


__all__ = [
    "CodingWindowsWorkerHistoryCheckpointV1",
    "read_coding_windows_worker_history_checkpoint",
    "publish_coding_windows_worker_history_checkpoint",
]
