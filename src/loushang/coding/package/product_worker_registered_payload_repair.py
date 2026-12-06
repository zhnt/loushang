"""Durable, offline payload repair for a Worker registered before effect start.

This is a separate authority from complete-stage repair: there can be no
settled Supervisor fingerprint when the start gate remains an intent.
"""

from __future__ import annotations

from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
)
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptRecordV1,
)
from loushang.harness.worker.history._retention import (
    registered_repair_matches_no_effect_closure,
)
from loushang.harness.worker.history._start_gate import (
    CodingWorkerStartGateRecordV1,
)
from loushang.harness.worker.journal import WorkerAttemptRecordV1
from loushang.harness.worker.payload._records import (
    RegisteredPayloadRepairIntentMethods,
)
from loushang.harness.worker.payload._storage import registered_payload_repair_names

from .product_worker_payload import CodingWorkerPayloadDebtPlanV1
from .product_worker_registered_recovery import _REGISTERED_RECOVERY


class CodingWorkerRegisteredPayloadRepairError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@compatibility_record
class CodingWorkerRegisteredPayloadRepairIntentV1(RegisteredPayloadRepairIntentMethods):
    _plan_type = CodingWorkerPayloadDebtPlanV1
    plan: CodingWorkerPayloadDebtPlanV1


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


read_coding_product_worker_registered_payload_repair_intent = _REGISTERED_RECOVERY.read_payload_intent
repair_coding_product_worker_registered_payload_debt = _REGISTERED_RECOVERY.repair_payload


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
