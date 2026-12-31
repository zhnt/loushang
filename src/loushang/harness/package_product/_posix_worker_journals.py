"""Open Product-bound Worker journals for ordinary launches and offline recovery."""

from __future__ import annotations

from collections.abc import Callable

from loushang.harness.package_product.worker.posix_history import (
    _CODING_START_GATE_CODEC as _CODING_START_GATE_CODEC,
)
from loushang.harness.package_product.worker.posix_history import (
    CodingProductWorkerSupervisorJournal as CodingProductWorkerSupervisorJournal,
)
from loushang.harness.package_product.worker.posix_history import (
    CodingWorkerStartGateJournal as CodingWorkerStartGateJournal,
)
from loushang.harness.package_product.worker.posix_history import (
    CodingWorkerStartGateJournalError as CodingWorkerStartGateJournalError,
)
from loushang.harness.package_product.worker.posix_history import (
    PosixProductStartGateJournal as PosixProductStartGateJournal,
)
from loushang.harness.package_product.worker.posix_history import (
    PosixProductSupervisorJournal as PosixProductSupervisorJournal,
)
from loushang.harness.package_product.worker.posix_history import (
    _GateRecordT as _GateRecordT,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._receipts import CodingWorkerReceiptError
from loushang.harness.worker.history._start_gate import (
    CodingWorkerStartGateRecordV1 as CodingWorkerStartGateRecordV1,
)

from ._linux_worker_recovery import (
    CodingPosixWorkerCleanupEvidenceAuthority,
    PosixProductWorkerPayloadCustody,
    PosixProductWorkerPayloadRecovery,
    bind_coding_posix_gated_recovery,
)
from ._worker_history_access import (
    open_coding_product_worker_activation_state_store,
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
    _CodingWorkerTranscriptDiscovery,
    _Gate,
    _GateReceiptAuthorityT,
    _PosixWorkerPreparationBindings,
)
from .product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner as PosixLocalWheelProductSessionOwner,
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
    discovery: type[_CodingWorkerTranscriptDiscovery], *, module: str,
) -> tuple[
    type[_CodingPosixWorkerReceiptCustody],
    type[CodingPosixProductWorkerStartGate[_CodingPosixWorkerReceiptCustody]],
    CodingPosixPayloadProgram,
    _PosixWorkerPreparationBindings,
]:
    """Join the receipt, gate, payload, and recovery to one transcript type."""

    class CodingWorkerProductReceiptOwner(_CodingPosixWorkerReceiptCustody):
        _receipt_discovery = discovery

    receipt_owner = CodingWorkerProductReceiptOwner
    receipt_owner.__qualname__ = receipt_owner.__name__
    receipt_owner.__module__ = module

    class CodingProductWorkerStartGate(CodingPosixProductWorkerStartGate[_CodingPosixWorkerReceiptCustody]):
        """Single-use Product-held write authority for an exact gated H6 child."""

        _receipt_owner_type = receipt_owner

    CodingProductWorkerStartGate.__qualname__ = "CodingProductWorkerStartGate"
    CodingProductWorkerStartGate.__module__ = receipt_owner.__module__
    payload, preparation = bind_coding_posix_worker_preparation(
        receipt_owner_type=receipt_owner, start_gate=CodingProductWorkerStartGate,
    )
    receipt_owner._preparation = preparation
    return receipt_owner, CodingProductWorkerStartGate, payload, preparation
