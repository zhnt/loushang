"""Product-owned, default-dark approval of one exact Linux Worker release.

The approval journal is separate from both the Worker Wheel and its native
release Wheel. Its decisions are inert until an explicit Product install or
repair checks the current decision under the shared selection/GC gate.
"""

from __future__ import annotations

from typing import Literal as Literal

from loushang.harness.package_product._linux_worker_native_release import (
    _ProductRootedNativeApprovalRecords,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.history._base_codec import (
    history_journal_codec,
)
from loushang.harness.worker.history._native_approval import (
    NATIVE_APPROVAL_MAX_EVENTS,
    CodingWorkerNativeApprovalDecisionV1,
    CodingWorkerNativeReleaseApprovalV1,
    CodingWorkerNativeReleaseReviewV1,
)

_MAX_EVENTS = NATIVE_APPROVAL_MAX_EVENTS


class CodingWorkerNativeApprovalError(WorkerOperationError):
    pass


_CODEC = history_journal_codec(
    CodingWorkerNativeApprovalDecisionV1,
    message="Worker native approval decision record is invalid",
    code="coding_worker_native_approval_record_invalid",
)


def _native_approval_failure(code: str) -> CodingWorkerNativeApprovalError:
    return CodingWorkerNativeApprovalError("coding_worker_native_approval_" + code)


class CodingWorkerNativeApprovalJournal(
    _ProductRootedNativeApprovalRecords[
        CodingWorkerNativeReleaseApprovalV1, CodingWorkerNativeApprovalDecisionV1
    ]
):
    """Exact Product-root approval with CAS, replay, and durable revocation."""

    _product_id = "coding"
    _candidate_required = "Coding Product Worker candidate owner is required"
    _approval_type = CodingWorkerNativeReleaseApprovalV1
    _error_type = staticmethod(lambda: CodingWorkerNativeApprovalError)
    _root_label = "coding_worker_native_approval_state_root"
    _failure = staticmethod(_native_approval_failure)
    _max_events = staticmethod(lambda: _MAX_EVENTS)
    _codec = staticmethod(lambda: _CODEC)
    _create_decision = staticmethod(
        lambda **values: CodingWorkerNativeApprovalDecisionV1.create(**values)
    )

__all__ = [
    "CodingWorkerNativeApprovalDecisionV1",
    "CodingWorkerNativeApprovalError",
    "CodingWorkerNativeApprovalJournal",
    "CodingWorkerNativeReleaseApprovalV1",
    "CodingWorkerNativeReleaseReviewV1",
]


_seen_exports: set[int] = set()
for _export in (
    CodingWorkerNativeApprovalError,
    _native_approval_failure,
    CodingWorkerNativeApprovalJournal,
):
    _restore_identity(_export, __name__, "loushang.coding.package_product_worker_native_approval", _seen_exports)
