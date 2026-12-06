"""Compatibility names for the shared Worker journal.

Product-fixed intent and native-identity history for gated Linux Workers.
"""

from typing import Literal as Literal

from loushang.harness.package_product._posix_worker_journals import (
    _CODING_START_GATE_CODEC as _CODEC,  # noqa: F401 (legacy import)
)
from loushang.harness.package_product._posix_worker_journals import (
    CodingWorkerStartGateJournal,
    CodingWorkerStartGateJournalError,
)
from loushang.harness.worker.history._start_gate import CodingWorkerStartGateRecordV1

__all__ = [
    "CodingWorkerStartGateJournal",
    "CodingWorkerStartGateJournalError",
    "CodingWorkerStartGateRecordV1",
]
