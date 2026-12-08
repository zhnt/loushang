"""Start a Product-selected Linux Worker only during async graph preparation."""

from __future__ import annotations

from loushang.harness.worker.contracts import WorkerOperationError

from .product_worker_receipt import CodingWorkerProductReceiptOwner
from .product_worker_session_composition import _WORKER_SESSION_INPUT_PREPARATION


class CodingWorkerPendingHostError(WorkerOperationError):
    pass


_PENDING_INPUTS = _WORKER_SESSION_INPUT_PREPARATION.bind_pending(
    receipt_owner_type=CodingWorkerProductReceiptOwner,
    error_type=CodingWorkerPendingHostError,
)
prepare_coding_product_worker_pending_session_inputs = _PENDING_INPUTS.prepare


__all__ = [
    "CodingWorkerPendingHostError",
    "prepare_coding_product_worker_pending_session_inputs",
]
