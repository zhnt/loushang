"""Product custody for one durable, identity-bound Linux Worker start gate.

The caller must keep this owner alive until Hosting returns an exact gated
child lease. A failed release closes the gate and leaves a conservative debt.
"""

from __future__ import annotations

from loushang.harness.package_product._posix_worker_journals import (
    CodingWorkerStartGateJournal,
)
from loushang.harness.package_product._worker_product_authority import (
    PosixProductWorkerStartGate,
)
from loushang.harness.worker.contracts import WorkerOperationError

from .product_worker_receipt import CodingWorkerProductReceiptOwner


class CodingWorkerStartGateError(WorkerOperationError):
    pass


class CodingProductWorkerStartGate(PosixProductWorkerStartGate[CodingWorkerProductReceiptOwner]):
    """Single-use Product-held write authority for an exact gated H6 child."""

    _error_type = CodingWorkerStartGateError
    _error_prefix = "coding_worker_start_gate"
    _journal_type = staticmethod(CodingWorkerStartGateJournal)
    _receipt_owner_type = CodingWorkerProductReceiptOwner
    _receipt_owner_required = "Coding Worker receipt owner is required"

__all__ = ["CodingProductWorkerStartGate", "CodingWorkerStartGateError"]
