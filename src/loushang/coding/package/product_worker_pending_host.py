"""Start a Product-selected Linux Worker only during async graph preparation."""

from __future__ import annotations

from loushang.harness.session._worker_provider import CodingWorkerPendingHostError

from .product_worker_receipt import CodingWorkerProductReceiptOwner
from .product_worker_session_composition import _WORKER_SESSION_INPUT_PREPARATION

_PENDING_INPUTS = _WORKER_SESSION_INPUT_PREPARATION.bind_pending(
    receipt_owner_type=CodingWorkerProductReceiptOwner,
)
prepare_coding_product_worker_pending_session_inputs = _PENDING_INPUTS.prepare


__all__ = [
    "CodingWorkerPendingHostError",
    "prepare_coding_product_worker_pending_session_inputs",
]
