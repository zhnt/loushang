"""Product-fixed intent and native-identity history for gated Linux Workers.

An intent proves only that the Product reserved one attempt before spawning.
A bound record precedes release and identifies the exact Hosting child. Neither
record alone authorizes recovery cleanup or third-party Worker admission.
"""

from __future__ import annotations

from typing import Literal as Literal

from loushang.harness.package_product._posix_worker_journals import (
    PosixProductStartGateJournal,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._base_codec import (
    history_journal_codec,
)
from loushang.harness.worker.history._read_v2 import _CODING_HISTORY_READER
from loushang.harness.worker.history._start_gate import (
    CodingWorkerStartGateRecordV1,
)

from .product_worker_activation_state_journal import (
    CodingProductWorkerActivationStateJournal,
)


class CodingWorkerStartGateJournalError(WorkerOperationError):
    pass


_CODEC = history_journal_codec(
    CodingWorkerStartGateRecordV1,
    message="Worker start gate record is invalid",
    code="coding_worker_start_gate_record_invalid",
)


class CodingWorkerStartGateJournal(PosixProductStartGateJournal[CodingWorkerStartGateRecordV1]):
    """Coding admission and activation coordination over shared gate history."""

    _activation_missing_code = "coding_worker_start_gate_activation_history_missing"

    _record_type = CodingWorkerStartGateRecordV1
    _record_codec = _CODEC

    _product_id = "coding"
    _product_label = "Coding"
    _candidate_required = "Coding Worker candidate Product owner is required"
    _gate_error = CodingWorkerStartGateJournalError
    _activation_type = CodingProductWorkerActivationStateJournal
    _retained_history_reader = _CODING_HISTORY_READER


__all__ = [
    "CodingWorkerStartGateJournal",
    "CodingWorkerStartGateJournalError",
    "CodingWorkerStartGateRecordV1",
]
