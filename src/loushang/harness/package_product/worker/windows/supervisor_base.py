"""Typed Windows Worker Supervisor state and tombstones at a cutover boundary.

This source-bound projection cannot commit a Product cutover, replace the
Supervisor journal, or authorize history deletion.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product.worker.windows.history_preparation import (
    CodingWindowsWorkerHistoryPreparationV1,
)
from loushang.harness.package_product.worker.windows.history_sources import (
    CodingWindowsWorkerHistorySemanticReadV1 as CodingWindowsWorkerHistorySemanticReadV1,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities
from loushang.harness.worker.history._base_codec import bind_history_schema
from loushang.harness.worker.history._windows_supervisor_base import (
    _WindowsSupervisorBaseMethods,
)
from loushang.harness.worker.journal import (
    WorkerAttemptRecordV1,
)


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerSupervisorReplayV1:
    last_revision: int
    latest_attempts: tuple[WorkerAttemptRecordV1, ...]
    attempt_ids: frozenset[str]


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerSupervisorSemanticBaseV1(
    _WindowsSupervisorBaseMethods[CodingWindowsWorkerSupervisorReplayV1]
):
    _preparation_type = CodingWindowsWorkerHistoryPreparationV1
    _replay_type = CodingWindowsWorkerSupervisorReplayV1


__all__ = [
    "CodingWindowsWorkerSupervisorReplayV1",
    "CodingWindowsWorkerSupervisorSemanticBaseV1",
]


_seen: set[int] = set()
for _value in (
    CodingWindowsWorkerSupervisorReplayV1,
    CodingWindowsWorkerSupervisorSemanticBaseV1,
):
    _restore_identity(_value, __name__, "loushang.coding.package_product_worker_windows_supervisor_base", _seen)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_worker_supervisor_base"
)
