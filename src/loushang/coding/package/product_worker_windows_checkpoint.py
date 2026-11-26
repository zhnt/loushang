"""Canonical Windows Worker history checkpoint record.

The record binds source bytes, semantic bases, and Product reference closure.
Publication and an eventual owner switch must provide separate authority.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._windows_worker_history import (
    WindowsProductWorkerHistoryCommands,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.worker.history._windows_checkpoint import (
    _WindowsHistoryCheckpointMethods,
)
from loushang.harness.worker.history._windows_sources import (
    WINDOWS_WORKER_HISTORY_CHECKPOINT_MAX_BYTES,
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

_MAX_BYTES = WINDOWS_WORKER_HISTORY_CHECKPOINT_MAX_BYTES


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerHistoryCheckpointV1(_WindowsHistoryCheckpointMethods):
    _join_type = CodingWindowsWorkerHistorySemanticJoinV1
    """An exact pre-cutover commitment to six source-bound semantic bases."""

    _source_snapshot_type = CodingWindowsWorkerHistorySourceSnapshotV1
    _package_reference_type = CodingWindowsWorkerPackageReferenceReviewV1
    _native_approval_type = CodingWorkerNativeApprovalDecisionV1
    _backup_topology_prefix = "coding-product-backup-types:"

    @classmethod
    def _wire_maximum(cls) -> int:
        return _MAX_BYTES

    source_snapshot: CodingWindowsWorkerHistorySourceSnapshotV1
    preparation_digest: str
    package_reference_digest: str
    desired_history_digest: str
    backup_topology_revision: str
    gc_reservation_revision: int
    base_digests: tuple[tuple[str, str], ...]
    native_approval_record_digests: tuple[str, ...]
    native_approval_operation_ids: tuple[str, ...]
    native_approval_generation: int
    opt_in_operation_ids: tuple[str, ...]
    receipt_fingerprints: tuple[str, ...]
    attempt_ids: tuple[str, ...]
    native_provisioning_attempt_ids: tuple[str, ...]
    record_digest: str
    record_version: int = 1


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
_current_checkpoint_under_guard = _HISTORY_COMMANDS.checkpoint_under_guard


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
