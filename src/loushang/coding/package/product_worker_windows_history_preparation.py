"""Canonical Windows Worker history preparation, without cutover authority.

The record binds a complete guarded source inventory to one semantic read. It
cannot replace the original journals, permit a fresh attempt, or delete bytes.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.worker.history._windows_checkpoint import (
    _WindowsHistoryPreparationMethods,
)

from .legacy_windows_receipt import _receipt_io as _receipt_io
from .product_worker_windows_history_sources import (
    CodingWindowsWorkerHistorySemanticReadV1,
    CodingWindowsWorkerHistorySourceSnapshotV1,
)

_MAX_RECORD_BYTES = 8 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerHistoryPreparationV1(_WindowsHistoryPreparationMethods):
    """A no-authority commitment to exact source and semantic identities."""

    _source_snapshot_type = CodingWindowsWorkerHistorySourceSnapshotV1
    _semantic_read_type = CodingWindowsWorkerHistorySemanticReadV1

    @classmethod
    def _wire_maximum(cls) -> int:
        return _MAX_RECORD_BYTES

    source_snapshot: CodingWindowsWorkerHistorySourceSnapshotV1
    semantic_digest: str
    record_digest: str
    record_version: int = 1


CodingWindowsWorkerHistoryPreparationV1._bind_record_schema()


def prepare_coding_windows_worker_history(
    product: WindowsLocalWheelProductSessionOwner,
) -> CodingWindowsWorkerHistoryPreparationV1:
    """Durably bind guarded source/semantic proof without switching authority."""

    from .product_worker_windows_checkpoint import _HISTORY_COMMANDS

    return _HISTORY_COMMANDS.prepare(product)


__all__ = [
    "CodingWindowsWorkerHistoryPreparationV1",
    "prepare_coding_windows_worker_history",
]
