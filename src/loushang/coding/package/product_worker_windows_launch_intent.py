"""Immutable Product custody linking a Windows Worker launch across owners.

The intent precedes native provisioning and process effects. It records only
pathless identities; a retained or unpublished intent is recovery debt, never
permission to launch or delete a payload.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.harness.package_product._coding_windows_worker_launch_intent import (
    _INTENT_RECORDS as _INTENT_RECORDS,
)
from loushang.harness.package_product._coding_windows_worker_launch_intent import (
    CodingWindowsWorkerLaunchIntentError as CodingWindowsWorkerLaunchIntentError,
)
from loushang.harness.package_product._coding_windows_worker_launch_intent import (
    CodingWindowsWorkerLaunchIntentV1 as CodingWindowsWorkerLaunchIntentV1,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.worker.contracts import ManagedWorkerLaunchRequestV1
from loushang.harness.worker.product_activation import (
    ProductWorkerActivationReceiptV1,
)

from .product_worker_windows_receipt import CodingWindowsWorkerProductReceiptOwner

if TYPE_CHECKING:
    from .product_worker_windows_payload import CodingWindowsWorkerPayloadLeaseV1

def commit_coding_windows_product_worker_launch_intent(
    product: WindowsLocalWheelProductSessionOwner,
    *,
    receipt_owner: CodingWindowsWorkerProductReceiptOwner,
    receipt: ProductWorkerActivationReceiptV1,
    request: ManagedWorkerLaunchRequestV1,
    payload_lease: CodingWindowsWorkerPayloadLeaseV1,
) -> CodingWindowsWorkerLaunchIntentV1:
    """Publish one exact launch identity before any native or process effect."""
    from .product_worker_windows_payload import _PAYLOAD_PROGRAM

    return _INTENT_RECORDS.commit_bound(
        product,
        receipt_owner=receipt_owner,
        receipt=receipt,
        request=request,
        payload_lease=payload_lease,
        payload_program=_PAYLOAD_PROGRAM,
    )


__all__ = [
    "CodingWindowsWorkerLaunchIntentError",
    "CodingWindowsWorkerLaunchIntentV1",
    "commit_coding_windows_product_worker_launch_intent",
]
