"""Coding policy and access binding for the shared rooted Worker Supervisor."""

from __future__ import annotations

from loushang.harness.package_product._posix_worker_journals import (
    PosixProductSupervisorJournal,
)
from loushang.harness.worker.history._read_v2 import _CODING_HISTORY_READER


class CodingProductWorkerSupervisorJournal(PosixProductSupervisorJournal):
    """Bind the Coding Supervisor to its original five-stream history reader."""

    _product_id = "coding"
    _product_label = "Coding"
    _retained_history_reader = _CODING_HISTORY_READER


__all__ = ["CodingProductWorkerSupervisorJournal"]
