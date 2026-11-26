"""Start a Product-selected Linux Worker only during async graph preparation."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.package.worker_preparation_inputs import (
    bind_pending_provider,
    bind_pending_session_inputs,
)
from loushang.harness.session._worker_provider import (
    PendingWorkerSessionPolicy,
    _PendingProviderInputs,
)
from loushang.harness.worker._ordinary_prepare import (
    _prepare_posix_native_worker,
)

from .product_worker_payload import CodingProductWorkerPendingLaunchV1
from .product_worker_provider import CodingWorkerBaseCompositionPolicyBinding
from .product_worker_receipt import CodingWorkerProductReceiptOwner
from .product_worker_resume import (
    CodingWorkerResumeSettlementBinding,
)


class CodingWorkerPendingHostError(RuntimeError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


_PENDING_POLICY = PendingWorkerSessionPolicy(
    invalid_generation="Coding Worker graph generation is invalid",
    error_type=CodingWorkerPendingHostError,
    error_prefix="coding_worker",
    task_name_prefix="coding-worker-release-",
    correlation_id="coding-product-worker-ordinary-session",
    cleanup_note="Coding Worker pending graph cleanup also failed: ",
)


@dataclass(frozen=True, slots=True)
class CodingProductWorkerPendingHost(
    _PendingProviderInputs[CodingWorkerProductReceiptOwner, CodingWorkerBaseCompositionPolicyBinding]
):
    receipt_owner: CodingWorkerProductReceiptOwner
    pending_launch: CodingProductWorkerPendingLaunchV1
    base_policy_binding: CodingWorkerBaseCompositionPolicyBinding
    resume_settlement: CodingWorkerResumeSettlementBinding | None = None

    prepare = bind_pending_provider(
        policy=_PENDING_POLICY,
        native_prepare=_prepare_posix_native_worker,
    )
    prepare.__module__ = __name__
    prepare.__qualname__ = f"{__qualname__}.prepare"


_PENDING_INPUTS = bind_pending_session_inputs(
    receipt_owner_type=CodingWorkerProductReceiptOwner,
    pending_launch_type=CodingProductWorkerPendingLaunchV1,
    host_type=CodingProductWorkerPendingHost,
    policy=_PENDING_POLICY,
)
prepare_coding_product_worker_pending_session_inputs = _PENDING_INPUTS.prepare


__all__ = [
    "CodingProductWorkerPendingHost",
    "CodingWorkerPendingHostError",
    "prepare_coding_product_worker_pending_session_inputs",
]
