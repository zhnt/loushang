"""Product-owned Windows Worker PE materialization for one retained attempt.

The stage and marker are durable debt. This module neither starts a Worker nor
deletes a stage; native Job, Supervisor, and Package lease settlement must be
joined by a separate recovery owner before retirement is possible.
"""

from __future__ import annotations

from loushang.harness.package_product._worker_payload_records import (
    CodingWindowsProductWorkerPendingLaunchV1 as CodingWindowsProductWorkerPendingLaunchV1,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWindowsWorkerPayloadLeaseV1 as CodingWindowsWorkerPayloadLeaseV1,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWindowsWorkerPayloadMaterializationError as CodingWindowsWorkerPayloadMaterializationError,
)
from loushang.harness.package_product._worker_product_authority import (
    bind_coding_windows_worker_preparation,
)
from loushang.harness.worker.contracts import (
    WorkerLaunchIdentityV1 as WorkerLaunchIdentityV1,
)
from loushang.harness.worker.contracts import (
    WorkerRuntimeBindingV1 as WorkerRuntimeBindingV1,
)

from .product_worker_windows_cleanup_evidence import (
    CodingWindowsWorkerCleanupEvidenceAuthority,
)
from .product_worker_windows_receipt import CodingWindowsWorkerProductReceiptOwner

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


_WINDOWS_PREPARATION = bind_coding_windows_worker_preparation(
    evidence=CodingWindowsWorkerCleanupEvidenceAuthority,
    receipt_owner_type=CodingWindowsWorkerProductReceiptOwner,
    payload_limits=_payload_limits,
)
_PAYLOAD_PROGRAM = _WINDOWS_PREPARATION.payload


plan_coding_windows_product_worker_pending_launch = _PAYLOAD_PROGRAM.plan
materialize_coding_windows_product_worker_payload = _PAYLOAD_PROGRAM.materialize
bind_coding_windows_product_worker_launch_request = _PAYLOAD_PROGRAM.bind
