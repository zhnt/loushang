"""Start a Product-selected Linux Worker only during async graph preparation."""

from __future__ import annotations

from loushang.coding.package.worker_preparation_inputs import (
    bind_pending_session_inputs,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingProductWorkerPendingLaunchV1,
)
from loushang.harness.session._worker_provider import (
    bind_coding_pending_worker_session_inputs,
)
from loushang.harness.worker.contracts import WorkerOperationError

from .product_worker_receipt import CodingWorkerProductReceiptOwner


class CodingWorkerPendingHostError(WorkerOperationError):
    pass


_PENDING_INPUTS = bind_coding_pending_worker_session_inputs(
    bind_session_inputs=bind_pending_session_inputs,
    receipt_owner_type=CodingWorkerProductReceiptOwner,
    pending_launch_type=CodingProductWorkerPendingLaunchV1,
    error_type=CodingWorkerPendingHostError,
)
_PENDING_POLICY = _PENDING_INPUTS.policy
prepare_coding_product_worker_pending_session_inputs = _PENDING_INPUTS.prepare


__all__ = [
    "CodingWorkerPendingHostError",
    "prepare_coding_product_worker_pending_session_inputs",
]
