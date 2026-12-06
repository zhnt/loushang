"""Durable, offline payload repair for a Worker registered before effect start.

This is a separate authority from complete-stage repair: there can be no
settled Supervisor fingerprint when the start gate remains an intent.
"""

from __future__ import annotations

from loushang.harness.package_product._worker_payload_records import (
    CodingWorkerRegisteredPayloadRepairError as CodingWorkerRegisteredPayloadRepairError,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWorkerRegisteredPayloadRepairIntentV1 as CodingWorkerRegisteredPayloadRepairIntentV1,
)
from loushang.harness.package_product._worker_payload_records import (
    registered_payload_repair_matches_no_effect_closure as registered_payload_repair_matches_no_effect_closure,
)
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1 as CodingProductWorkerRetainedAttemptV1,
)
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptRecordV1 as CodingWorkerReceiptRecordV1,
)
from loushang.harness.worker.history._start_gate import (
    CodingWorkerStartGateRecordV1 as CodingWorkerStartGateRecordV1,
)
from loushang.harness.worker.journal import (
    WorkerAttemptRecordV1 as WorkerAttemptRecordV1,
)
from loushang.harness.worker.payload._storage import registered_payload_repair_names

from .product_worker_payload import (
    CodingWorkerPayloadDebtPlanV1 as CodingWorkerPayloadDebtPlanV1,
)
from .product_worker_registered_recovery import _REGISTERED_RECOVERY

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
