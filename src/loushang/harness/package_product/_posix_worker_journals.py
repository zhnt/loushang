"""Open Product-bound Worker journals for ordinary launches and offline recovery."""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from typing import Self, TypeVar

from loushang.harness.resources.packages.product_local_wheel_policy import (
    has_worker_candidate_binding,
)
from loushang.harness.sdk_surface import _restore_identity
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
from loushang.harness.worker.history._receipts import CodingWorkerReceiptError
from loushang.harness.worker.history._rooted_supervisor import RootedSupervisorJournal
from loushang.harness.worker.history._start_gate import (
    CodingWorkerStartGateRecordV1,
    _StartGateRecordMethods,
)
from loushang.harness.worker.history._start_gate_store import StartGateHistory

from ._linux_worker_recovery import (
    CodingPosixWorkerCleanupEvidenceAuthority,
    PosixProductWorkerPayloadCustody,
    PosixProductWorkerPayloadRecovery,
    bind_coding_posix_gated_recovery,
)
from ._worker_history_access import (
    PosixProductWorkerHistoryAccess,
    open_coding_product_worker_activation_state_store,
    posix_worker_activation_journal_path,
)
from ._worker_payload_records import (
    _CODING_PAYLOAD_STORAGE,
    CodingProductWorkerPayloadLeaseV1,
    CodingProductWorkerPendingLaunchV1,
    CodingWorkerEmptyPayloadDebtPlanV1,
    CodingWorkerPayloadDebtPlanV1,
    CodingWorkerPayloadRecoveryReviewV1,
    CodingWorkerUnmarkedPayloadDebtReviewV1,
)
from ._worker_product_authority import (
    PosixProductWorkerStartGate,
    _CodingPosixWorkerReceiptCustody,
    _Gate,
    _GateReceiptAuthorityT,
    _PosixWorkerPreparationBindings,
)
from .product_local_wheel_runtime import PosixLocalWheelProductSessionOwner

_PosixReceiptOwnerT = TypeVar("_PosixReceiptOwnerT", bound=_CodingPosixWorkerReceiptCustody)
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
            product, product_id=self._product_id, allow_subclasses=True,
            unavailable=f"{self._product_label} Product owner is required",
        )
        self._product = product
        super().__init__(
            access.state_root / "worker-start-gates.jsonl", access=access,
            history_reader=self._retained_history_reader, error_type=self._gate_error,
        )

    def _require_append_admission(self) -> None:
        if not has_worker_candidate_binding(self._product.policy):
            raise ValueError(self._candidate_required)

    def _activation_journal(self) -> SegmentedActivationJournal:
        return self._activation_type(posix_worker_activation_journal_path(self._product))


class PosixProductSupervisorJournal(RootedSupervisorJournal):
    """Bind the Supervisor stream to the selected Product and its retained reader."""

    _product_id: str
    _product_label: str
    _retained_history_reader: RetainedHistoryReader

    def __init__(self, product: PosixLocalWheelProductSessionOwner) -> None:
        if os.name != "posix":
            raise RuntimeError(f"{self._product_label} Worker POSIX Supervisor journal is unavailable")
        access = PosixProductWorkerHistoryAccess.require(
            product, product_id=self._product_id, allow_subclasses=True, error_type=TypeError,
            unavailable=f"{self._product_label} Worker Product owner is required",
        )
        super().__init__(
            access.state_root / "worker-supervisor.jsonl", access=access,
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


class CodingWorkerStartGateJournal(PosixProductStartGateJournal[CodingWorkerStartGateRecordV1]):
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


_restore_identity(
    CodingWorkerStartGateJournal, __name__, "loushang.coding.package_product_worker_start_gate_journal", set(),
)

_restore_identity(
    CodingWorkerStartGateJournalError, __name__,
    "loushang.coding.package_product_worker_start_gate_journal", set(),
)


class CodingProductWorkerSupervisorJournal(PosixProductSupervisorJournal):
    """Bind the Coding Supervisor to its original five-stream history reader."""

    _product_id = "coding"
    _product_label = "Coding"
    _retained_history_reader = _CODING_HISTORY_READER


_restore_identity(
    CodingProductWorkerSupervisorJournal, __name__, "loushang.coding.package_product_worker_supervisor_journal", set(),
)


CodingPosixPayloadProgram = PosixProductWorkerPayloadCustody[
    CodingProductWorkerPayloadLeaseV1, CodingProductWorkerPendingLaunchV1,
]

_CODING_PAYLOAD_RECOVERY: PosixProductWorkerPayloadRecovery[
    CodingWorkerPayloadDebtPlanV1,
    CodingWorkerEmptyPayloadDebtPlanV1,
    CodingWorkerUnmarkedPayloadDebtReviewV1,
    CodingWorkerPayloadRecoveryReviewV1,
] = PosixProductWorkerPayloadRecovery(
    storage=_CODING_PAYLOAD_STORAGE,
    supervisor=CodingProductWorkerSupervisorJournal.open_current,
    recovery_type=CodingWorkerPayloadRecoveryReviewV1,
    error_prefix="coding_worker_payload",
    product_required_message="Coding Worker Product owner is required",
    _entry_label="Coding Worker",
)
_CODING_GATED_RECOVERY = bind_coding_posix_gated_recovery(_CODING_PAYLOAD_RECOVERY)

open_coding_product_worker_supervisor_journal = CodingProductWorkerSupervisorJournal.open_current
repair_coding_product_worker_unmarked_payload_debt = _CODING_PAYLOAD_RECOVERY.repair_unmarked
repair_coding_product_worker_payload_debt = _CODING_PAYLOAD_RECOVERY.repair_complete
repair_coding_product_worker_empty_payload_debt = _CODING_PAYLOAD_RECOVERY.repair_empty
review_coding_product_worker_payload_recovery = _CODING_PAYLOAD_RECOVERY.review_complete
preview_coding_product_worker_payload_debt = _CODING_PAYLOAD_RECOVERY.preview_complete
preview_coding_product_worker_empty_payload_debt = _CODING_PAYLOAD_RECOVERY.preview_empty
review_coding_product_worker_unmarked_payload_debt = _CODING_PAYLOAD_RECOVERY.review_unmarked
reopen_coding_product_worker_unmarked_payload_repair = _CODING_PAYLOAD_RECOVERY.reopen_unmarked
reopen_coding_product_worker_empty_payload_repair = _CODING_PAYLOAD_RECOVERY.reopen_empty
list_coding_product_worker_payload_debts = _CODING_PAYLOAD_RECOVERY.list_complete
reopen_coding_product_worker_payload_repair = _CODING_PAYLOAD_RECOVERY.reopen_complete


class CodingWorkerStartGateError(WorkerOperationError):
    pass


_restore_identity(
    CodingWorkerStartGateError, __name__,
    "loushang.coding.package.product_worker_start_gate", set(),
)


class CodingPosixProductWorkerStartGate(PosixProductWorkerStartGate[_GateReceiptAuthorityT]):
    """Bind the coding start gate to the same Product journal as offline recovery."""

    _error_type = CodingWorkerStartGateError
    _error_prefix = "coding_worker_start_gate"
    _journal_type = staticmethod(CodingWorkerStartGateJournal)
    _receipt_owner_required = "Coding Worker receipt owner is required"


def bind_coding_posix_worker_preparation(
    *, receipt_owner_type: type[object], start_gate: Callable[..., _Gate],
) -> tuple[CodingPosixPayloadProgram, _PosixWorkerPreparationBindings]:
    """Bind the live receipt to the same storage and journal used by offline recovery."""
    payload: CodingPosixPayloadProgram = PosixProductWorkerPayloadCustody(
        recovery=_CODING_PAYLOAD_RECOVERY,
        lease_type=CodingProductWorkerPayloadLeaseV1,
        pending_type=CodingProductWorkerPendingLaunchV1,
        receipt_error_type=CodingWorkerReceiptError,
        stale_message="Coding Product Worker selection changed",
        _entry_receipt_owner_type=receipt_owner_type,
    )
    return payload, _PosixWorkerPreparationBindings(
        open_state=open_coding_product_worker_activation_state_store,
        open_supervisor=CodingProductWorkerSupervisorJournal.open_current,
        evidence=CodingPosixWorkerCleanupEvidenceAuthority,
        payload=payload,
        start_gate=start_gate,
    )


def bind_coding_posix_receipt_owner(
    receipt_owner: type[_PosixReceiptOwnerT],
) -> tuple[type[CodingPosixProductWorkerStartGate[_PosixReceiptOwnerT]], CodingPosixPayloadProgram, _PosixWorkerPreparationBindings]:
    """Use one receipt owner for the gate, payload and recovery bindings."""

    class CodingProductWorkerStartGate(CodingPosixProductWorkerStartGate[_PosixReceiptOwnerT]):
        """Single-use Product-held write authority for an exact gated H6 child."""

        _receipt_owner_type = receipt_owner

    CodingProductWorkerStartGate.__qualname__ = "CodingProductWorkerStartGate"
    _restore_identity(
        CodingProductWorkerStartGate, __name__,
        "loushang.coding.package_product_worker_start_gate", set(),
    )
    payload, preparation = bind_coding_posix_worker_preparation(
        receipt_owner_type=receipt_owner, start_gate=CodingProductWorkerStartGate,
    )
    receipt_owner._preparation = preparation
    return CodingProductWorkerStartGate, payload, preparation
