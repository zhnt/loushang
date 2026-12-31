"""Product-bound start gate and supervisor journal access."""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from typing import Self, TypeVar

from loushang.harness.package_product._worker_history_access import (
    PosixProductWorkerHistoryAccess,
    posix_worker_activation_journal_path,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    has_worker_candidate_binding,
)
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._activation_store import (
    CodingProductWorkerActivationStateJournal,
    SegmentedActivationJournal,
)
from loushang.harness.worker.history._base_codec import history_journal_codec
from loushang.harness.worker.history._read_v2 import (
    _CODING_HISTORY_READER,
    RetainedHistoryReader,
)
from loushang.harness.worker.history._rooted_supervisor import RootedSupervisorJournal
from loushang.harness.worker.history._start_gate import (
    CodingWorkerStartGateRecordV1,
    _StartGateRecordMethods,
)
from loushang.harness.worker.history._start_gate_store import StartGateHistory

_GateRecordT = TypeVar("_GateRecordT", bound=_StartGateRecordMethods)


class PosixProductStartGateJournal(StartGateHistory[_GateRecordT]):
    """Open the gate and its C5 journal against the same Product state root."""

    _product_id: str
    _product_label: str
    _gate_error: type[RuntimeError]
    _candidate_required: str
    _retained_history_reader: RetainedHistoryReader
    _activation_type: Callable[[Path], SegmentedActivationJournal]

    def __init__(self, product: PosixLocalWheelProductSessionOwner) -> None:
        access = PosixProductWorkerHistoryAccess.require(
            product,
            product_id=self._product_id,
            allow_subclasses=True,
            unavailable=f"{self._product_label} Product owner is required",
        )
        self._product = product
        super().__init__(
            access.state_root / "worker-start-gates.jsonl",
            access=access,
            history_reader=self._retained_history_reader,
            error_type=self._gate_error,
        )

    def _require_append_admission(self) -> None:
        if not has_worker_candidate_binding(self._product.policy):
            raise ValueError(self._candidate_required)

    def _activation_journal(self) -> SegmentedActivationJournal:
        return self._activation_type(
            posix_worker_activation_journal_path(self._product)
        )


class PosixProductSupervisorJournal(RootedSupervisorJournal):
    """Bind the Supervisor stream to the selected Product and its retained reader."""

    _product_id: str
    _product_label: str
    _retained_history_reader: RetainedHistoryReader

    def __init__(self, product: PosixLocalWheelProductSessionOwner) -> None:
        if os.name != "posix":
            raise RuntimeError(
                f"{self._product_label} Worker POSIX Supervisor journal is unavailable"
            )
        access = PosixProductWorkerHistoryAccess.require(
            product,
            product_id=self._product_id,
            allow_subclasses=True,
            error_type=TypeError,
            unavailable=f"{self._product_label} Worker Product owner is required",
        )
        super().__init__(
            access.state_root / "worker-supervisor.jsonl",
            access=access,
            history_reader=self._retained_history_reader,
        )

    @classmethod
    def open_current(cls, product: PosixLocalWheelProductSessionOwner) -> Self:
        if not isinstance(product, PosixLocalWheelProductSessionOwner):
            raise TypeError(f"{cls._product_label} Worker Product owner is required")
        product.assert_root_gc_authority_current()
        return cls(product)


class CodingWorkerStartGateJournalError(WorkerOperationError):
    pass


_CODING_START_GATE_CODEC = history_journal_codec(
    CodingWorkerStartGateRecordV1,
    message="Worker start gate record is invalid",
    code="coding_worker_start_gate_record_invalid",
)


class CodingWorkerStartGateJournal(
    PosixProductStartGateJournal[CodingWorkerStartGateRecordV1]
):
    """Coding admission and activation coordination over shared gate history."""

    _activation_missing_code = "coding_worker_start_gate_activation_history_missing"

    _record_type = CodingWorkerStartGateRecordV1
    _record_codec = _CODING_START_GATE_CODEC

    _product_id = "coding"
    _product_label = "Coding"
    _candidate_required = "Coding Worker candidate Product owner is required"
    _gate_error = CodingWorkerStartGateJournalError
    _activation_type = CodingProductWorkerActivationStateJournal
    _retained_history_reader = _CODING_HISTORY_READER


class CodingProductWorkerSupervisorJournal(PosixProductSupervisorJournal):
    """Bind the Coding Supervisor to its original five-stream history reader."""

    _product_id = "coding"
    _product_label = "Coding"
    _retained_history_reader = _CODING_HISTORY_READER


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._posix_worker_journals"
)
