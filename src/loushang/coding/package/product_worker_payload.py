"""Private, attempt-scoped Linux payload copy for a selected Coding Worker.

The Product Store keeps every file non-executable. This owner copies only the
freshly verified Worker executable into a private 0500 file for Hosting's
descriptor-sealing capture. A context exit removes the copy; a crash leaves
an exact attempt name as debt and a replay refuses to reuse it.
"""

from __future__ import annotations

from typing import cast as cast

from loushang.harness.package_product._coding_worker_installed_native import (
    CodingWorkerNativeLaunchMaterialV1 as CodingWorkerNativeLaunchMaterialV1,
)
from loushang.harness.package_product._linux_worker_recovery import (
    PosixProductWorkerPayloadCustody,
)
from loushang.harness.package_product._posix_worker_journals import (
    CodingProductWorkerSupervisorJournal,
)
from loushang.harness.package_product._worker_payload_records import (
    _CODING_PAYLOAD_STORAGE as _STORAGE,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingProductWorkerPayloadLeaseV1 as CodingProductWorkerPayloadLeaseV1,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingProductWorkerPendingLaunchV1 as CodingProductWorkerPendingLaunchV1,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWorkerEmptyPayloadDebtPlanV1 as CodingWorkerEmptyPayloadDebtPlanV1,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWorkerPayloadDebtPlanV1 as CodingWorkerPayloadDebtPlanV1,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWorkerPayloadMaterializationError as CodingWorkerPayloadMaterializationError,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWorkerPayloadRecoveryReviewV1 as CodingWorkerPayloadRecoveryReviewV1,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWorkerUnmarkedPayloadDebtReviewV1 as CodingWorkerUnmarkedPayloadDebtReviewV1,
)
from loushang.harness.package_product._worker_payload_records import (
    CodingWorkerUnmarkedPayloadMemberV1 as CodingWorkerUnmarkedPayloadMemberV1,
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
from loushang.harness.worker.journal import (
    WorkerAttemptRecordV1 as WorkerAttemptRecordV1,
)
from loushang.harness.worker.payload._storage import _DIR_FLAGS as _DIR_FLAGS
from loushang.harness.worker.payload._storage import (
    _MAX_UNMARKED_DEPTH as _MAX_UNMARKED_DEPTH,
)
from loushang.harness.worker.payload._storage import (
    _MAX_UNMARKED_PATH_BYTES as _MAX_UNMARKED_PATH_BYTES,
)

from .product_worker_receipt import (
    CodingWorkerProductReceiptOwner,
)

open_coding_product_worker_supervisor_journal = (
    CodingProductWorkerSupervisorJournal.open_current
)


class _CodingPosixPayloadCustody(
    PosixProductWorkerPayloadCustody[
        CodingWorkerPayloadDebtPlanV1,
        CodingWorkerEmptyPayloadDebtPlanV1,
        CodingWorkerUnmarkedPayloadDebtReviewV1,
        CodingWorkerPayloadRecoveryReviewV1,
        CodingProductWorkerPayloadLeaseV1,
        CodingProductWorkerPendingLaunchV1,
    ]
):
    __slots__ = ()
    _entry_receipt_owner_type = CodingWorkerProductReceiptOwner
    _entry_label = "Coding Worker"


_PAYLOAD_CUSTODY = _CodingPosixPayloadCustody(
    storage=_STORAGE,
    supervisor=CodingProductWorkerSupervisorJournal.open_current,
    recovery_type=CodingWorkerPayloadRecoveryReviewV1,
    lease_type=CodingProductWorkerPayloadLeaseV1,
    pending_type=CodingProductWorkerPendingLaunchV1,
    receipt_error_type=CodingWorkerReceiptError,
    error_prefix="coding_worker_payload",
    stale_message="Coding Product Worker selection changed",
    product_required_message="Coding Worker Product owner is required",
)

materialize_coding_product_worker_payload = _PAYLOAD_CUSTODY.materialize
plan_coding_product_worker_pending_launch = _PAYLOAD_CUSTODY.plan
bind_coding_product_worker_launch_request = _PAYLOAD_CUSTODY.bind
repair_reviewed_coding_product_worker_payload = _PAYLOAD_CUSTODY.repair_reviewed
repair_coding_product_worker_unmarked_payload_debt = _PAYLOAD_CUSTODY.repair_unmarked
repair_coding_product_worker_payload_debt = _PAYLOAD_CUSTODY.repair_complete
repair_coding_product_worker_empty_payload_debt = _PAYLOAD_CUSTODY.repair_empty


_offline = _PAYLOAD_CUSTODY.offline


review_coding_product_worker_payload_recovery = _PAYLOAD_CUSTODY.review_complete
preview_coding_product_worker_payload_debt = _PAYLOAD_CUSTODY.preview_complete
preview_coding_product_worker_empty_payload_debt = _PAYLOAD_CUSTODY.preview_empty
review_coding_product_worker_unmarked_payload_debt = _PAYLOAD_CUSTODY.review_unmarked
reopen_coding_product_worker_unmarked_payload_repair = _PAYLOAD_CUSTODY.reopen_unmarked
read_coding_product_worker_unmarked_payload_repair_intent = (
    _PAYLOAD_CUSTODY.read_unmarked_intent
)
reopen_coding_product_worker_empty_payload_repair = _PAYLOAD_CUSTODY.reopen_empty
list_coding_product_worker_payload_debts = _PAYLOAD_CUSTODY.list_complete
reopen_coding_product_worker_payload_repair = _PAYLOAD_CUSTODY.reopen_complete
read_coding_product_worker_payload_repair_intent = _PAYLOAD_CUSTODY.read_complete_intent
