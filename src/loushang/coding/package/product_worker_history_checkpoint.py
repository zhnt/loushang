"""Durable Linux Product Worker history checkpoint, without pruning authority."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._linux_worker_history import (
    PosixProductWorkerCheckpoints,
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
    closure_error=CodingWorkerHistoryCheckpointError,
)

read_coding_product_worker_history_checkpoints_under_gc_guard = _PRODUCT_CHECKPOINTS.read
read_coding_worker_checkpoint_writer_fence = _PRODUCT_CHECKPOINTS.read_writer_fence
publish_coding_product_worker_history_checkpoint = _PRODUCT_CHECKPOINTS.publish
repair_coding_product_worker_history_checkpoint_append = _PRODUCT_CHECKPOINTS.repair
rollback_coding_product_worker_history_checkpoint_tail = _PRODUCT_CHECKPOINTS.rollback
