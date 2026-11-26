"""Durable, offline payload repair for a Worker registered before effect start.

This is a separate authority from complete-stage repair: there can be no
settled Supervisor fingerprint when the start gate remains an intent.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from loushang.harness.package_product._linux_worker_recovery import (
    read_registered_intent,
    repair_registered_payload,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.worker.history._retention import (
    registered_repair_matches_no_effect_closure,
)
from loushang.harness.worker.journal import WorkerAttemptRecordV1
from loushang.harness.worker.payload._records import (
    RegisteredPayloadRepairIntentMethods,
)
from loushang.harness.worker.payload._storage import registered_payload_repair_names

from .product_worker_activation_history import CodingProductWorkerRetainedAttemptV1
from .product_worker_payload import CodingWorkerPayloadDebtPlanV1
from .product_worker_receipt import CodingWorkerReceiptRecordV1
from .product_worker_registered_recovery import (
    CodingWorkerRegisteredOrphanReviewV1,
    _recovery_bindings,
)
from .product_worker_start_gate_journal import CodingWorkerStartGateRecordV1


class CodingWorkerRegisteredPayloadRepairError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class CodingWorkerRegisteredPayloadRepairIntentV1(RegisteredPayloadRepairIntentMethods):
    _plan_type = CodingWorkerPayloadDebtPlanV1
    plan: CodingWorkerPayloadDebtPlanV1
    gate_record_digest: str
    receipt_record_digest: str
    policy_fingerprint: str
    lease_id: str
    host_identity: str
    boot_identity: str
    owner_generation: int


def registered_payload_repair_matches_no_effect_closure(
    intent: CodingWorkerRegisteredPayloadRepairIntentV1,
    *,
    gate: CodingWorkerStartGateRecordV1 | None,
    receipt: CodingWorkerReceiptRecordV1 | None,
    activation: CodingProductWorkerRetainedAttemptV1 | None,
    supervisor: WorkerAttemptRecordV1 | None,
) -> bool:
    """Bind a retained repair record to the exact settled C5 no-effect proof."""

    return registered_repair_matches_no_effect_closure(
        intent,
        gate=gate,
        receipt=receipt,
        activation=activation,
        supervisor=supervisor,
        product_id="coding",
    )


def read_coding_product_worker_registered_payload_repair_intent(
    product: PosixLocalWheelProductSessionOwner, *, attempt_id: str
) -> CodingWorkerRegisteredPayloadRepairIntentV1 | None:
    """Read the durable record, including during a partial stage deletion."""
    return cast(
        CodingWorkerRegisteredPayloadRepairIntentV1 | None,
        read_registered_intent(_recovery_bindings(), product, attempt_id=attempt_id),
    )


def repair_coding_product_worker_registered_payload_debt(
    product: PosixLocalWheelProductSessionOwner,
    *,
    expected_review: CodingWorkerRegisteredOrphanReviewV1,
) -> CodingWorkerRegisteredPayloadRepairIntentV1:
    """Publish exact intent, then remove only the verified original stage."""
    return cast(
        CodingWorkerRegisteredPayloadRepairIntentV1,
        repair_registered_payload(
            _recovery_bindings(), product, expected_review=expected_review
        ),
    )


__all__ = [
    "CodingWorkerRegisteredPayloadRepairError",
    "CodingWorkerRegisteredPayloadRepairIntentV1",
    "read_coding_product_worker_registered_payload_repair_intent",
    "registered_payload_repair_matches_no_effect_closure",
    "repair_coding_product_worker_registered_payload_debt",
]

# Earlier repair journal pickles refer to these names by module.
_names = registered_payload_repair_names
_decode_repair_record = CodingWorkerRegisteredPayloadRepairIntentV1.from_repair_record
