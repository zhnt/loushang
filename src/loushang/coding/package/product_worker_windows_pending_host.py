"""Start a selected Windows Worker during async Coding graph preparation."""

from __future__ import annotations

from loushang.harness.worker.contracts import WorkerOperationError

from .product_worker_session_composition import _WORKER_SESSION_INPUT_PREPARATION
from .product_worker_windows_receipt import CodingWindowsWorkerProductReceiptOwner


class CodingWindowsWorkerPendingHostError(WorkerOperationError):
    pass


_PENDING_INPUTS = _WORKER_SESSION_INPUT_PREPARATION.bind_pending(
    receipt_owner_type=CodingWindowsWorkerProductReceiptOwner,
    error_type=CodingWindowsWorkerPendingHostError,
)
_recovery_required = _PENDING_INPUTS.policy.recovery_required
prepare_coding_windows_product_worker_pending_session_inputs = _PENDING_INPUTS.prepare


__all__ = [
    "CodingWindowsWorkerPendingHostError",
    "prepare_coding_windows_product_worker_pending_session_inputs",
]
