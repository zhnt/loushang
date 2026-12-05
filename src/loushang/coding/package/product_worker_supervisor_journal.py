"""Coding policy and access binding for the shared rooted Worker Supervisor."""

from __future__ import annotations

from loushang.coding.package.worker_history_access import (
    _CodingHistoryAccess as _CodingHistoryAccess,
)
from loushang.harness.package_product._posix_worker_journals import (
    PosixProductSupervisorJournal,
)
from loushang.harness.worker.history._rooted_supervisor import (
    RootedSupervisorJournal as RootedSupervisorJournal,
)

from .product_worker_history_stream_snapshot import _retained_snapshot_reader


class CodingProductWorkerSupervisorJournal(PosixProductSupervisorJournal):
    """Bind the Coding Supervisor to its original five-stream history reader."""

    _product_id = "coding"
    _product_label = "Coding"
    _reader_for_product = staticmethod(_retained_snapshot_reader)


__all__ = ["CodingProductWorkerSupervisorJournal"]
