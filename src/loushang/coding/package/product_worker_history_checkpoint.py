"""Durable Linux Product Worker history checkpoint, without pruning authority."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.journal._rooted_io import RootedFile
from loushang.harness.package_product._linux_worker_history import (
    PosixProductWorkerCheckpoints,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._checkpoint import _CheckpointMethods
from loushang.harness.worker.history._checkpoint_commands import (
    CheckpointCommands,
)
from loushang.harness.worker.history._checkpoint_history import (
    _MAX_ACTIVE_RECORDS as _MAX_ACTIVE_RECORDS,
)
from loushang.harness.worker.history._checkpoint_history import (
    _MAX_RECORD_BYTES as _MAX_RECORD_BYTES,
)
from loushang.harness.worker.history._checkpoint_history import (
    _MAX_SEGMENT_BYTES as _MAX_SEGMENT_BYTES,
)
from loushang.harness.worker.history._checkpoint_history import (
    _STEM as _STEM,
)
from loushang.harness.worker.history._checkpoint_history import (
    CheckpointHistory,
)

from .product_worker_history_checkpoint_anchor import CodingWorkerCheckpointAnchorV1
from .product_worker_history_retention import _history_proof_bindings
from .product_worker_history_stream_snapshot import (
    _SNAPSHOT_HISTORY,
    CodingWorkerHistoryStreamSnapshotV1,
)
from .product_worker_history_stream_snapshot import (
    CODING_WORKER_HISTORY_STREAM_STEMS as CODING_WORKER_HISTORY_STREAM_STEMS,
)


class CodingWorkerHistoryCheckpointError(WorkerOperationError):
    pass


@dataclass(frozen=True, slots=True)
class CodingWorkerHistoryCheckpointV1(_CheckpointMethods):
    stream_snapshots: tuple[CodingWorkerHistoryStreamSnapshotV1, ...]

    _snapshot_type = CodingWorkerHistoryStreamSnapshotV1

    @staticmethod
    def _valid_backup_topology_revision(value: str) -> bool:
        return value.startswith("coding-product-backup-types:")


_CHECKPOINT_HISTORY = CheckpointHistory(
    CodingWorkerHistoryCheckpointV1,
    CodingWorkerCheckpointAnchorV1,
    CodingWorkerHistoryCheckpointError,
)


def read_coding_product_worker_history_checkpoints_under_gc_guard(
    product: PosixLocalWheelProductSessionOwner,
) -> tuple[CodingWorkerHistoryCheckpointV1, ...]:
    """Strictly replay Product checkpoints; this grants no pruning authority."""
    return _PRODUCT_CHECKPOINTS.read(product)


def read_coding_worker_checkpoint_writer_fence(
    rooted: RootedFile, *, scope_id: str, store_id: str
) -> tuple[CodingWorkerHistoryCheckpointV1, ...]:
    "Read the anchored tip while the Product GC write gate excludes publishers.\n\n    The caller owns a pinned Product state root and the GC write gate. This\n    check never repairs an anchor or grants history-retirement authority.\n"

    return _checkpoint_commands().read_writer_fence(rooted, scope_id=scope_id, store_id=store_id)


def publish_coding_product_worker_history_checkpoint(
    product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWorkerHistoryCheckpointV1:
    """Publish a closed Product snapshot under runtime and GC writer custody."""
    return _PRODUCT_CHECKPOINTS.write(product, attempt_id=attempt_id, repair=False)


def repair_coding_product_worker_history_checkpoint_append(
    product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWorkerHistoryCheckpointV1:
    """Commit one complete interrupted append only if its Product inputs still match."""
    return _PRODUCT_CHECKPOINTS.write(product, attempt_id=attempt_id, repair=True)


def rollback_coding_product_worker_history_checkpoint_tail(
    product: PosixLocalWheelProductSessionOwner,
) -> tuple[CodingWorkerHistoryCheckpointV1, ...]:
    """Discard only bytes after the last committed checkpoint head."""
    return _PRODUCT_CHECKPOINTS.rollback(product)


__all__ = [
    "CodingWorkerHistoryCheckpointError",
    "CodingWorkerHistoryCheckpointV1",
    "publish_coding_product_worker_history_checkpoint",
    "read_coding_product_worker_history_checkpoints_under_gc_guard",
    "read_coding_worker_checkpoint_writer_fence",
    "repair_coding_product_worker_history_checkpoint_append",
    "rollback_coding_product_worker_history_checkpoint_tail",
]


def _checkpoint_commands() -> CheckpointCommands[
    CodingWorkerHistoryCheckpointV1, CodingWorkerCheckpointAnchorV1
]:
    return CheckpointCommands(
        _CHECKPOINT_HISTORY,
        _SNAPSHOT_HISTORY,
        _MAX_RECORD_BYTES,
        _MAX_SEGMENT_BYTES,
        _MAX_ACTIVE_RECORDS,
    )


_PRODUCT_CHECKPOINTS = PosixProductWorkerCheckpoints(
    product_id="coding",
    product_label="Coding",
    bindings_for_product=_history_proof_bindings,
    commands=_checkpoint_commands,
    closure_error=lambda: CodingWorkerHistoryCheckpointError(
        "coding_worker_checkpoint_closure_unproven"
    ),
)
