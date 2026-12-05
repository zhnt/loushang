"""Start a Product-selected Linux Worker only during async graph preparation."""

from __future__ import annotations

from loushang.coding.package.worker_preparation_inputs import (
    bind_pending_provider,
    bind_pending_session_inputs,
)
from loushang.harness.session._worker_provider import PendingWorkerSessionPolicy
from loushang.harness.worker._ordinary_prepare import (
    _prepare_posix_native_worker,
)
from loushang.harness.worker.contracts import WorkerOperationError

from .product_worker_payload import CodingProductWorkerPendingLaunchV1
from .product_worker_receipt import CodingWorkerProductReceiptOwner


class CodingWorkerPendingHostError(WorkerOperationError):
    pass


_PENDING_POLICY = PendingWorkerSessionPolicy(
    invalid_generation="Coding Worker graph generation is invalid",
    error_type=CodingWorkerPendingHostError,
    error_prefix="coding_worker",
    task_name_prefix="coding-worker-release-",
    correlation_id="coding-product-worker-ordinary-session",
    cleanup_note="Coding Worker pending graph cleanup also failed: ",
)


_PENDING_INPUTS = bind_pending_session_inputs(
    receipt_owner_type=CodingWorkerProductReceiptOwner,
    pending_launch_type=CodingProductWorkerPendingLaunchV1,
    prepare_host=bind_pending_provider(
        policy=_PENDING_POLICY,
        native_prepare=_prepare_posix_native_worker,
    ),
    policy=_PENDING_POLICY,
)
prepare_coding_product_worker_pending_session_inputs = _PENDING_INPUTS.prepare


__all__ = [
    "CodingWorkerPendingHostError",
    "prepare_coding_product_worker_pending_session_inputs",
]
