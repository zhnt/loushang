"""Fixed Windows Product custody for one LPAC Worker provisioning attempt.

This owner only stores the native bridge's exact attempt history. It grants no
Worker launch, native release approval, or recovery authority by itself.
"""

from __future__ import annotations

from loushang.harness.package_product._worker_windows_attempt import (
    WindowsProductWorkerProvisioningAccess,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PackageProductSelectedPluginManifestV1,
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeBindingV1,
)
from loushang.harness.worker._native_profile_bridge import (
    _WindowsLpacProductWorkerProfilePlan,
)
from loushang.harness.worker._windows_provisioning_journal import (
    WindowsWorkerProvisioningAttemptV1,
)
from loushang.harness.worker._windows_provisioning_journal import (
    WindowsWorkerProvisioningStateJournal as WindowsWorkerProvisioningStateJournal,
)
from loushang.harness.worker.contracts import (
    ManagedWorkerLaunchRequestV1,
)
from loushang.harness.worker.product_activation import (
    ProductWorkerActivationReceiptV1,
)

from .product_worker_policy import coding_worker_session_scope_id
from .product_worker_windows_recovery_inventory import _HISTORY_INVENTORY


class CodingWindowsProductWorkerProvisioningStateStore(
    WindowsProductWorkerProvisioningAccess
):
    """Bind one exact LPAC attempt to the current Product state root."""

    _session_scope_id = staticmethod(coding_worker_session_scope_id)

    _histories = _HISTORY_INVENTORY


def open_coding_windows_product_worker_provisioning_state_store(
    product: WindowsLocalWheelProductSessionOwner,
    *,
    runtime: PackageProductRuntimeBindingV1,
    selected: PackageProductSelectedPluginManifestV1,
    receipt: ProductWorkerActivationReceiptV1,
    worker_request: ManagedWorkerLaunchRequestV1,
    plan: _WindowsLpacProductWorkerProfilePlan,
) -> CodingWindowsProductWorkerProvisioningStateStore:
    """Open the sole Product-fixed state store for this exact native attempt."""

    return CodingWindowsProductWorkerProvisioningStateStore(
        product,
        runtime=runtime,
        selected=selected,
        receipt=receipt,
        worker_request=worker_request,
        plan=plan,
    )


def inspect_coding_windows_product_worker_provisioning_attempts(
    product: WindowsLocalWheelProductSessionOwner,
) -> tuple[WindowsWorkerProvisioningAttemptV1, ...]:
    """Reopen all LPAC attempt histories for Product-owned recovery review."""

    return _HISTORY_INVENTORY.inspect_native(product)


__all__ = [
    "CodingWindowsProductWorkerProvisioningStateStore",
    "inspect_coding_windows_product_worker_provisioning_attempts",
    "open_coding_windows_product_worker_provisioning_state_store",
]
