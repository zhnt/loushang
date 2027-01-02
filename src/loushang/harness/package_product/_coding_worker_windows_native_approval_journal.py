"""Inert Windows custody for Worker native-release approval decisions.

The Product caller pins the private state-root descriptor and holds its GC
gate. This journal records decisions only; it never identifies backend bytes,
installs a release, or grants launch authority.
"""

from __future__ import annotations

from loushang.harness.package_product._coding_worker_native_approval import (
    CodingWorkerNativeApprovalJournal,
    _native_approval_failure,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.history._native_approval import (
    CodingWorkerNativeApprovalDecisionV1,
    CodingWorkerNativeReleaseApprovalV1,
)
from loushang.harness.worker.history._windows_record_journals import (
    WindowsNativeApprovalRecords,
)


class CodingWindowsWorkerNativeApprovalJournal(
    WindowsNativeApprovalRecords[
        CodingWorkerNativeReleaseApprovalV1, CodingWorkerNativeApprovalDecisionV1
    ]
):
    """Strict append-only native approval history under one pinned root."""

    _failure = staticmethod(_native_approval_failure)
    _codec = staticmethod(CodingWorkerNativeApprovalJournal._codec)
    _decode_max_events = staticmethod(CodingWorkerNativeApprovalJournal._max_events)
    _create_decision = staticmethod(CodingWorkerNativeApprovalDecisionV1.create)
    _approval_type = CodingWorkerNativeReleaseApprovalV1


__all__ = ["CodingWindowsWorkerNativeApprovalJournal"]


_restore_identity(CodingWindowsWorkerNativeApprovalJournal, __name__, "loushang.coding.package_product_worker_windows_native_approval_journal", set())
