"""Retained Package Product Worker payload and no-effect recovery values."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.worker.contracts import (
    WorkerOperationError,
    WorkerRuntimeBindingV1,
)
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
)
from loushang.harness.worker.history._base_codec import retain_history_value_identity
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptRecordV1,
)
from loushang.harness.worker.history._retention import (
    RegisteredOrphanReviewMethods,
    registered_repair_matches_no_effect_closure,
)
from loushang.harness.worker.history._start_gate import CodingWorkerStartGateRecordV1
from loushang.harness.worker.journal import WorkerAttemptRecordV1
from loushang.harness.worker.payload._records import (
    EmptyPayloadPlanMethods,
    PayloadMemberMethods,
    PayloadPlanMethods,
    PayloadReviewMethods,
    PayloadValueTypes,
    RegisteredPayloadRepairIntentMethods,
)
from loushang.harness.worker.payload._selected_payload import PendingPayloadMethods
from loushang.harness.worker.payload._storage import (
    _MAX_UNMARKED_DEPTH,
    _MAX_UNMARKED_PATH_BYTES,
    PayloadStorage,
)
from loushang.harness.worker.product_facts import CodingWorkerNativeClosureV1

from .product_worker_candidate import ProductWorkerNativeLaunchMaterialFacts


@dataclass(frozen=True, slots=True)
class CodingWorkerNativeLaunchMaterialV1(ProductWorkerNativeLaunchMaterialFacts):
    """Verified Product locator for Hosting's descriptor-sealing capture.

    This is not a launch capability. Hosting must capture and verify the
    launcher descriptor, and the Worker receipt must still be current.
    """

    launcher_path: Path
    closure: CodingWorkerNativeClosureV1


class CodingWorkerPayloadMaterializationError(WorkerOperationError):
    pass


@dataclass(frozen=True, slots=True)
class CodingProductWorkerPayloadLeaseV1:
    """Physical input valid only while its materialization context is open."""

    attempt_id: str
    runtime: WorkerRuntimeBindingV1
    native_material: CodingWorkerNativeLaunchMaterialV1
    receipt_fingerprint: str


@dataclass(frozen=True, slots=True)
class CodingProductWorkerPendingLaunchV1(PendingPayloadMethods):
    """No-effect identity pinned before asynchronous Worker preparation."""

    _pending_exact_identity = False
    _pending_invalid_message = "Coding Worker pending launch identity is invalid"


@dataclass(frozen=True, slots=True)
class CodingWorkerPayloadDebtPlanV1(PayloadPlanMethods):
    """Exact complete stage accepted for offline deletion."""

    _invalid_message = "Coding Worker payload debt plan is invalid"


@dataclass(frozen=True, slots=True)
class CodingWorkerEmptyPayloadDebtPlanV1(EmptyPayloadPlanMethods):
    """An empty pre-marker stage for an attempt never claimed by Supervisor."""

    _invalid_message = "Coding Worker empty payload debt plan is invalid"


@dataclass(frozen=True, slots=True)
class CodingWorkerUnmarkedPayloadMemberV1(PayloadMemberMethods):
    """One no-follow member of an incomplete, single-path Product stage."""

    _invalid_message = "Coding Worker unmarked payload member is invalid"


@dataclass(frozen=True, slots=True)
class CodingWorkerUnmarkedPayloadDebtReviewV1(PayloadReviewMethods):
    """Exact tree evidence; cleanup needs a separate durable intent."""

    members: tuple[CodingWorkerUnmarkedPayloadMemberV1, ...]
    _invalid_message = "Coding Worker unmarked payload review is invalid"
    _invalid_member_message = "Coding Worker unmarked payload member is invalid"
    _chain_changed_message = "Coding Worker unmarked payload chain changed"
    _member_type = CodingWorkerUnmarkedPayloadMemberV1
    _maximum_depth = staticmethod(lambda: _MAX_UNMARKED_DEPTH)
    _maximum_path_bytes = staticmethod(lambda: _MAX_UNMARKED_PATH_BYTES)


@dataclass(frozen=True, slots=True)
class CodingWorkerPayloadRecoveryReviewV1:
    """Offline facts for one debt; only a stopped attempt records process wait."""

    plan: CodingWorkerPayloadDebtPlanV1
    attempt_record: WorkerAttemptRecordV1 | None

    @property
    def process_wait_recorded(self) -> bool:
        return self.attempt_record is not None and self.attempt_record.process_settled


_CODING_PAYLOAD_STORAGE = PayloadStorage(
    PayloadValueTypes(
        CodingWorkerPayloadDebtPlanV1,
        CodingWorkerEmptyPayloadDebtPlanV1,
        CodingWorkerUnmarkedPayloadMemberV1,
        CodingWorkerUnmarkedPayloadDebtReviewV1,
    ),
    CodingWorkerPayloadMaterializationError,
)


class CodingWindowsWorkerPayloadMaterializationError(WorkerOperationError):
    pass


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerPayloadLeaseV1:
    """Physical input only; it grants no Worker start or recovery authority."""

    attempt_id: str
    runtime: WorkerRuntimeBindingV1
    receipt_fingerprint: str
    payload_digest: str
    owner_id: str
    stage_identity: tuple[int, int]


@dataclass(frozen=True, slots=True)
class CodingWindowsProductWorkerPendingLaunchV1(PendingPayloadMethods):
    """Product-checked identity held before Windows payload materialization."""

    _pending_exact_identity = True
    _pending_invalid_message = "Windows Worker pending launch identity is invalid"


class CodingWorkerRegisteredRecoveryError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@compatibility_record
class CodingWorkerRegisteredOrphanReviewV1(RegisteredOrphanReviewMethods):
    _product_id = "coding"
    gate_record: CodingWorkerStartGateRecordV1 | None
    activation_attempt: CodingProductWorkerRetainedAttemptV1 | None
    receipt_record: CodingWorkerReceiptRecordV1 | None
    payload_plan: CodingWorkerPayloadDebtPlanV1 | None


class CodingWorkerRegisteredPayloadRepairError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@compatibility_record
class CodingWorkerRegisteredPayloadRepairIntentV1(RegisteredPayloadRepairIntentMethods):
    _plan_type = CodingWorkerPayloadDebtPlanV1
    plan: CodingWorkerPayloadDebtPlanV1


decode_registered_payload_repair_record = CodingWorkerRegisteredPayloadRepairIntentV1.from_repair_record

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


retain_history_value_identity(
    __name__,
    "product_worker_installed_native",
    CodingWorkerNativeLaunchMaterialV1,
)
retain_history_value_identity(
    __name__,
    "product_worker_payload",
    CodingWorkerPayloadMaterializationError,
    CodingProductWorkerPayloadLeaseV1,
    CodingProductWorkerPendingLaunchV1,
    CodingWorkerPayloadDebtPlanV1,
    CodingWorkerEmptyPayloadDebtPlanV1,
    CodingWorkerUnmarkedPayloadMemberV1,
    CodingWorkerUnmarkedPayloadDebtReviewV1,
    CodingWorkerPayloadRecoveryReviewV1,
)
retain_history_value_identity(
    __name__,
    "product_worker_windows_payload",
    CodingWindowsWorkerPayloadMaterializationError,
    CodingWindowsWorkerPayloadLeaseV1,
    CodingWindowsProductWorkerPendingLaunchV1,
)
retain_history_value_identity(
    __name__,
    "product_worker_registered_recovery",
    CodingWorkerRegisteredRecoveryError,
    CodingWorkerRegisteredOrphanReviewV1,
)
retain_history_value_identity(
    __name__,
    "product_worker_registered_payload_repair",
    CodingWorkerRegisteredPayloadRepairError,
    CodingWorkerRegisteredPayloadRepairIntentV1,
    registered_payload_repair_matches_no_effect_closure,
)
