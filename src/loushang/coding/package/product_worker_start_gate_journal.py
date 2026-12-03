"""Product-fixed intent and native-identity history for gated Linux Workers.

An intent proves only that the Product reserved one attempt before spawning.
A bound record precedes release and identifies the exact Hosting child. Neither
record alone authorizes recovery cleanup or third-party Worker admission.
"""

from __future__ import annotations

from typing import Literal as Literal

from loushang.harness.journal import (
    SORTED_UNICODE_JSONL_FORMAT as SORTED_UNICODE_JSONL_FORMAT,
)
from loushang.harness.journal import (
    FunctionalJournalRecordCodec,
)
from loushang.harness.package_product._posix_worker_journals import (
    PosixProductStartGateJournal,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    has_worker_candidate_binding,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.gated_start import (
    WorkerNativeProcessIdentityV1 as WorkerNativeProcessIdentityV1,
)
from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._start_gate import (
    _DIGEST as _DIGEST,
)
from loushang.harness.worker.history._start_gate import (
    _identity_dict as _identity_dict,
)
from loushang.harness.worker.history._start_gate import (
    _StartGateRecordMethods,
)
from loushang.harness.worker.history._start_gate_store import (
    StartGateHistory as StartGateHistory,
)

from .product_worker_activation_state_journal import (
    CodingProductWorkerActivationStateJournal,
)
from .product_worker_history_stream_snapshot import _retained_snapshot_reader


class CodingWorkerStartGateJournalError(WorkerOperationError):
    pass


@history_record
class CodingWorkerStartGateRecordV1(_StartGateRecordMethods):
    pass


_CODEC = FunctionalJournalRecordCodec.with_decode_error(
    encoder=CodingWorkerStartGateRecordV1.to_dict,
    decoder=lambda value: CodingWorkerStartGateRecordV1.from_dict(value),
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
    _gate_error = CodingWorkerStartGateJournalError
    _activation_type = CodingProductWorkerActivationStateJournal
    _reader_for_product = staticmethod(_retained_snapshot_reader)

    def _require_append_admission(self) -> None:
        if not has_worker_candidate_binding(self._product.policy):
            raise ValueError("Coding Worker candidate Product owner is required")


__all__ = [
    "CodingWorkerStartGateJournal",
    "CodingWorkerStartGateJournalError",
    "CodingWorkerStartGateRecordV1",
]
