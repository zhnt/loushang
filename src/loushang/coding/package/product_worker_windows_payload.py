"""Compatibility imports for Windows Worker payload preparation."""

from loushang.harness.package_product._worker_payload_records import (
    CodingWindowsProductWorkerPendingLaunchV1 as CodingWindowsProductWorkerPendingLaunchV1,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWindowsWorkerPayloadLeaseV1 as CodingWindowsWorkerPayloadLeaseV1,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWindowsWorkerPayloadMaterializationError as CodingWindowsWorkerPayloadMaterializationError,
)
from loushang.harness.worker.contracts import (
    WorkerLaunchIdentityV1 as WorkerLaunchIdentityV1,
)
from loushang.harness.worker.contracts import (
    WorkerRuntimeBindingV1 as WorkerRuntimeBindingV1,
)

from .product_worker_windows_receipt import _WINDOWS_PREPARATION as _WINDOWS_PREPARATION

__all__ = [
    "CodingWindowsProductWorkerPendingLaunchV1",
    "CodingWindowsWorkerPayloadLeaseV1",
    "CodingWindowsWorkerPayloadMaterializationError",
]
