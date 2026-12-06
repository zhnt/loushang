"""Product-owned Windows Worker PE materialization for one retained attempt.

The stage and marker are durable debt. This module neither starts a Worker nor
deletes a stage; native Job, Supervisor, and Package lease settlement must be
joined by a separate recovery owner before retirement is possible.
"""

from __future__ import annotations

from loushang.harness.package_product._coding_windows_worker_payload_inventory import (
    CodingWindowsWorkerPayloadInventoryError,
)
from loushang.harness.package_product._coding_worker_windows_installed_backend import (
    CodingWindowsWorkerInstalledBackendError,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWindowsProductWorkerPendingLaunchV1 as CodingWindowsProductWorkerPendingLaunchV1,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWindowsWorkerPayloadLeaseV1 as CodingWindowsWorkerPayloadLeaseV1,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWindowsWorkerPayloadMaterializationError as CodingWindowsWorkerPayloadMaterializationError,
)
from loushang.harness.package_product._worker_windows_attempt import (
    WindowsProductWorkerPayload,
)
from loushang.harness.worker.contracts import (
    WorkerLaunchIdentityV1 as WorkerLaunchIdentityV1,
)
from loushang.harness.worker.contracts import (
    WorkerRuntimeBindingV1 as WorkerRuntimeBindingV1,
)
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptError,
)

from .product_worker_windows_receipt import CodingWindowsWorkerProductReceiptOwner
from .product_worker_windows_recovery_inventory import (
    _HISTORY_INVENTORY,
    CodingWindowsWorkerRecoveryAttemptV1,
)

_MAX_PAYLOAD_BYTES = 16 * 1024 * 1024
_MAX_RETAINED_ATTEMPTS = 1024


__all__ = [
    "CodingWindowsProductWorkerPendingLaunchV1",
    "CodingWindowsWorkerPayloadLeaseV1",
    "CodingWindowsWorkerPayloadMaterializationError",
    "bind_coding_windows_product_worker_launch_request",
    "materialize_coding_windows_product_worker_payload",
    "plan_coding_windows_product_worker_pending_launch",
]


def _payload_limits() -> tuple[int, int]:
    return _MAX_PAYLOAD_BYTES, _MAX_RETAINED_ATTEMPTS


_PAYLOAD_PROGRAM: WindowsProductWorkerPayload[
    CodingWindowsWorkerPayloadLeaseV1,
    CodingWindowsProductWorkerPendingLaunchV1,
    CodingWindowsWorkerRecoveryAttemptV1,
] = WindowsProductWorkerPayload(
    receipt_owner_type=CodingWindowsWorkerProductReceiptOwner,
    lease_type=CodingWindowsWorkerPayloadLeaseV1,
    pending_type=CodingWindowsProductWorkerPendingLaunchV1,
    histories=_HISTORY_INVENTORY,
    limits=_payload_limits,
    error_type=CodingWindowsWorkerPayloadMaterializationError,
    error_prefix="coding_worker_payload",
    stale_errors=(
        CodingWorkerReceiptError,
        CodingWindowsWorkerInstalledBackendError,
        CodingWindowsWorkerPayloadMaterializationError,
        CodingWindowsWorkerPayloadInventoryError,
    ),
    stale_message="Coding Windows Product Worker selection changed",
)


plan_coding_windows_product_worker_pending_launch = _PAYLOAD_PROGRAM.plan
materialize_coding_windows_product_worker_payload = _PAYLOAD_PROGRAM.materialize
bind_coding_windows_product_worker_launch_request = _PAYLOAD_PROGRAM.bind
