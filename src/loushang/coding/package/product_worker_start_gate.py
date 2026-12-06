"""Product custody for one durable, identity-bound Linux Worker start gate.

The caller must keep this owner alive until Hosting returns an exact gated
child lease. A failed release closes the gate and leaves a conservative debt.
"""

from __future__ import annotations

from typing import cast

from loushang.harness.package_product._posix_worker_journals import (
    CodingWorkerStartGateJournal,
)
from loushang.harness.package_product._worker_product_authority import (
    PosixProductWorkerStartGate,
)
from loushang.harness.worker.contracts import (
    ManagedWorkerLaunchRequestV1,
    WorkerOperationError,
)
from loushang.harness.worker.product_activation import ProductWorkerActivationReceiptV1

from .product_worker_receipt import CodingWorkerProductReceiptOwner


class CodingWorkerStartGateError(WorkerOperationError):
    pass


class CodingProductWorkerStartGate(PosixProductWorkerStartGate):
    """Single-use Product-held write authority for an exact gated H6 child."""

    _error_type = CodingWorkerStartGateError
    _error_prefix = "coding_worker_start_gate"
    _journal_type = staticmethod(CodingWorkerStartGateJournal)
    _receipt_owner_type = CodingWorkerProductReceiptOwner
    _receipt_owner_required = "Coding Worker receipt owner is required"

    def __init__(
        self,
        *,
        receipt_owner: CodingWorkerProductReceiptOwner,
        receipt: ProductWorkerActivationReceiptV1,
        worker_request: ManagedWorkerLaunchRequestV1,
        attempt_id: str,
    ) -> None:
        self._initialize(
            receipt_owner=receipt_owner,
            receipt=receipt,
            worker_request=worker_request,
            attempt_id=attempt_id,
        )

    @property
    def receipt_owner(self) -> CodingWorkerProductReceiptOwner:
        return cast(CodingWorkerProductReceiptOwner, self._receipt_owner)


__all__ = ["CodingProductWorkerStartGate", "CodingWorkerStartGateError"]
