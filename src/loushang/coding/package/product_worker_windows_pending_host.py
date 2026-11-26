"""Start a selected Windows Worker during async Coding graph preparation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from loushang.coding.package.worker_preparation_inputs import (
    bind_pending_provider,
    bind_pending_session_inputs,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.session._worker_provider import (
    PendingWorkerSessionPolicy,
    _PendingProviderInputs,
)
from loushang.harness.worker._ordinary_prepare import (
    _prepare_windows_native_worker,
)
from loushang.harness.worker.history._windows_product_journals import (
    WindowsActivationStateJournal,
)

from .product_worker_provider import CodingWorkerBaseCompositionPolicyBinding
from .product_worker_resume import (
    CodingWorkerResumeSettlementBinding,
)
from .product_worker_windows_activation_state_journal import (
    CodingWindowsWorkerActivationStateJournal,
)
from .product_worker_windows_payload import CodingWindowsProductWorkerPendingLaunchV1
from .product_worker_windows_receipt import CodingWindowsWorkerProductReceiptOwner


class CodingWindowsWorkerPendingHostError(RuntimeError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


_PENDING_POLICY = PendingWorkerSessionPolicy(
    invalid_generation="Windows Worker graph generation is invalid",
    error_type=CodingWindowsWorkerPendingHostError,
    error_prefix="coding_worker",
    task_name_prefix="coding-windows-worker-release-",
    correlation_id="coding-product-windows-worker-ordinary-session",
    cleanup_note="Windows Worker pending graph cleanup also failed: ",
)


def _require_windows_host_c5_recovered(
    product: WindowsLocalWheelProductSessionOwner,
) -> None:
    """Keep interrupted initialization and unfinished attempts out of a new Host."""

    WindowsActivationStateJournal.require_recovered(
        lambda: CodingWindowsWorkerActivationStateJournal(product),
        failure=lambda: CodingWindowsWorkerPendingHostError(
            "coding_worker_pending_c5_owner_requires_recovery"
        ),
    )


@dataclass(frozen=True, slots=True)
class CodingWindowsProductWorkerPendingHost(
    _PendingProviderInputs[CodingWindowsWorkerProductReceiptOwner, CodingWorkerBaseCompositionPolicyBinding]
):
    receipt_owner: CodingWindowsWorkerProductReceiptOwner
    pending_launch: CodingWindowsProductWorkerPendingLaunchV1
    base_policy_binding: CodingWorkerBaseCompositionPolicyBinding
    resume_settlement: CodingWorkerResumeSettlementBinding | None = None

    prepare = bind_pending_provider(
        policy=_PENDING_POLICY,
        native_prepare=_prepare_windows_native_worker,
        require_recovered=lambda owner: _require_windows_host_c5_recovered(
            cast(WindowsLocalWheelProductSessionOwner, owner.product_owner)
        ),
    )
    prepare.__module__ = __name__
    prepare.__qualname__ = f"{__qualname__}.prepare"


_PENDING_INPUTS = bind_pending_session_inputs(
    receipt_owner_type=CodingWindowsWorkerProductReceiptOwner,
    pending_launch_type=CodingWindowsProductWorkerPendingLaunchV1,
    host_type=CodingWindowsProductWorkerPendingHost,
    policy=_PENDING_POLICY,
    require_bound_receipt_owner=True,
)
prepare_coding_windows_product_worker_pending_session_inputs = _PENDING_INPUTS.prepare


__all__ = [
    "CodingWindowsProductWorkerPendingHost",
    "CodingWindowsWorkerPendingHostError",
    "prepare_coding_windows_product_worker_pending_session_inputs",
]
