"""Start a selected Windows Worker during async Coding graph preparation."""

from __future__ import annotations

from functools import partial

from loushang.coding.package.worker_preparation_inputs import (
    bind_pending_provider,
    bind_pending_session_inputs,
)
from loushang.harness.session._worker_provider import PendingWorkerSessionPolicy
from loushang.harness.worker._ordinary_prepare import (
    _prepare_windows_native_worker,
)
from loushang.harness.worker.contracts import WorkerOperationError

from .product_worker_activation_state import CodingWindowsWorkerActivationStateStore
from .product_worker_windows_payload import CodingWindowsProductWorkerPendingLaunchV1
from .product_worker_windows_receipt import CodingWindowsWorkerProductReceiptOwner


class CodingWindowsWorkerPendingHostError(WorkerOperationError):
    pass


_PENDING_POLICY = PendingWorkerSessionPolicy(
    invalid_generation="Windows Worker graph generation is invalid",
    error_type=CodingWindowsWorkerPendingHostError,
    error_prefix="coding_worker",
    task_name_prefix="coding-windows-worker-release-",
    correlation_id="coding-product-windows-worker-ordinary-session",
    cleanup_note="Windows Worker pending graph cleanup also failed: ",
)


_recovery_required = partial(_PENDING_POLICY.failure, "c5_owner_requires_recovery")
_require_windows_host_c5_recovered = partial(
    CodingWindowsWorkerActivationStateStore.require_recovered, failure=_recovery_required,
)


_PENDING_INPUTS = bind_pending_session_inputs(
    receipt_owner_type=CodingWindowsWorkerProductReceiptOwner,
    pending_launch_type=CodingWindowsProductWorkerPendingLaunchV1,
    prepare_host=bind_pending_provider(
        policy=_PENDING_POLICY,
        native_prepare=_prepare_windows_native_worker,
        require_recovered=partial(
            CodingWindowsWorkerProductReceiptOwner._require_worker_activation_recovered,
            failure=_recovery_required,
        ),
    ),
    policy=_PENDING_POLICY,
    require_bound_receipt_owner=True,
)
prepare_coding_windows_product_worker_pending_session_inputs = _PENDING_INPUTS.prepare


__all__ = [
    "CodingWindowsWorkerPendingHostError",
    "prepare_coding_windows_product_worker_pending_session_inputs",
]
