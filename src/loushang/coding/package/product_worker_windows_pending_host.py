"""Start a selected Windows Worker during async Coding graph preparation."""

from __future__ import annotations

from functools import partial

from loushang.coding.package.worker_preparation_inputs import (
    bind_pending_session_inputs,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWindowsProductWorkerPendingLaunchV1,
)
from loushang.harness.session._worker_provider import (
    bind_coding_pending_worker_session_inputs,
)
from loushang.harness.worker.contracts import WorkerOperationError

from .product_worker_windows_receipt import CodingWindowsWorkerProductReceiptOwner


class CodingWindowsWorkerPendingHostError(WorkerOperationError):
    pass


_PENDING_INPUTS = bind_coding_pending_worker_session_inputs(
    bind_session_inputs=bind_pending_session_inputs,
    receipt_owner_type=CodingWindowsWorkerProductReceiptOwner,
    pending_launch_type=CodingWindowsProductWorkerPendingLaunchV1,
    error_type=CodingWindowsWorkerPendingHostError,
    require_windows_activation_recovered=(
        CodingWindowsWorkerProductReceiptOwner._require_worker_activation_recovered
    ),
)
_PENDING_POLICY = _PENDING_INPUTS.policy
_recovery_required = partial(_PENDING_POLICY.failure, "c5_owner_requires_recovery")
prepare_coding_windows_product_worker_pending_session_inputs = _PENDING_INPUTS.prepare


__all__ = [
    "CodingWindowsWorkerPendingHostError",
    "prepare_coding_windows_product_worker_pending_session_inputs",
]
