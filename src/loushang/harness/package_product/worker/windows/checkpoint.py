"""Canonical Windows Worker history checkpoint record.

The record binds source bytes, semantic bases, and Product reference closure.
Publication and an eventual owner switch must provide separate authority.
"""

from __future__ import annotations

from loushang.harness.package_product._coding_worker_windows_native_approval_journal import (
    CodingWindowsWorkerNativeApprovalJournal,
)
from loushang.harness.package_product.private_data.coding_topology import (
    observe_coding_worker_backup_references_under_gc_guard,
)
from loushang.harness.package_product.worker.windows.history import (
    ObserveWindowsWorkerBackup,
    WindowsProductWorkerHistoryCommands,
)
from loushang.harness.package_product.worker.windows.history_join import (
    CodingWindowsWorkerHistorySemanticJoinV1,
)
from loushang.harness.package_product.worker.windows.history_preparation import (
    CodingWindowsWorkerHistoryPreparationV1,
    _receipt_io,
)
from loushang.harness.package_product.worker.windows.history_sources import (
    _HISTORY_SOURCES,
    CodingWindowsWorkerHistorySemanticReadV1,
    _CodingWindowsHistorySources,
)
from loushang.harness.package_product.worker.windows.package_references import (
    CodingWindowsWorkerPackageReferenceReviewV1,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities
from loushang.harness.worker.history._base_codec import wire_history_record
from loushang.harness.worker.history._native_approval import (
    CodingWorkerNativeApprovalDecisionV1,
)
from loushang.harness.worker.history._windows_checkpoint import (
    _WindowsHistoryCheckpointMethods,
)
from loushang.harness.worker.history._windows_sources import (
    CodingWindowsWorkerHistorySourceSnapshotV1,
)


@wire_history_record
class CodingWindowsWorkerHistoryCheckpointV1(_WindowsHistoryCheckpointMethods):
    _join_type = CodingWindowsWorkerHistorySemanticJoinV1
    """An exact pre-cutover commitment to six source-bound semantic bases."""

    _source_snapshot_type = CodingWindowsWorkerHistorySourceSnapshotV1
    _package_reference_type = CodingWindowsWorkerPackageReferenceReviewV1
    _native_approval_type = CodingWorkerNativeApprovalDecisionV1
    _backup_topology_prefix = "coding-product-backup-types:"

    source_snapshot: CodingWindowsWorkerHistorySourceSnapshotV1


def bind_windows_worker_history_commands(
    *,
    sources: _CodingWindowsHistorySources,
    observe_backup: ObserveWindowsWorkerBackup,
) -> WindowsProductWorkerHistoryCommands[
    CodingWindowsWorkerHistorySemanticReadV1,
    CodingWindowsWorkerHistoryPreparationV1,
    CodingWindowsWorkerPackageReferenceReviewV1,
    CodingWindowsWorkerHistoryCheckpointV1,
]:
    return WindowsProductWorkerHistoryCommands(
        product_id="coding",
        preparation_type=CodingWindowsWorkerHistoryPreparationV1,
        reference_type=CodingWindowsWorkerPackageReferenceReviewV1,
        checkpoint_type=CodingWindowsWorkerHistoryCheckpointV1,
        capture_semantic=sources.capture_semantics_under_guard,
        observe_backup=observe_backup,
        approval_journal=CodingWindowsWorkerNativeApprovalJournal,
        io=_receipt_io,
    )


_restore_identity(
    CodingWindowsWorkerHistoryCheckpointV1, __name__, "loushang.coding.package_product_worker_windows_checkpoint", set()
)


_HISTORY_COMMANDS = bind_windows_worker_history_commands(
    sources=_HISTORY_SOURCES,
    observe_backup=observe_coding_worker_backup_references_under_gc_guard,
)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_worker_checkpoint"
)
