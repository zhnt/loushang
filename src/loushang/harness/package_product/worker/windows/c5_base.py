"""Typed Windows Worker C5 state and attempt tombstones at a cutover boundary.

This source-bound projection cannot commit a Product cutover, replace the C5
journal, or authorize source deletion.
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
from loushang.harness.worker.activation_state_journal import (
    _StateRecord,
)
from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
)
from loushang.harness.worker.history._base_codec import bind_history_schema
from loushang.harness.worker.history._windows_c5_base import (
    _WindowsC5BaseMethods,
)


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerC5ReplayV1:
    last_record: _StateRecord | None
    retired_attempt_ids: frozenset[str]


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerC5SemanticBaseV1(
    _WindowsC5BaseMethods[CodingWindowsWorkerC5ReplayV1]
):
    _preparation_type = CodingWindowsWorkerHistoryPreparationV1
    _replay_type = CodingWindowsWorkerC5ReplayV1
    _retained_attempt_type = CodingProductWorkerRetainedAttemptV1


__all__ = ["CodingWindowsWorkerC5ReplayV1", "CodingWindowsWorkerC5SemanticBaseV1"]


_seen: set[int] = set()
for _value in (
    CodingWindowsWorkerC5ReplayV1,
    CodingWindowsWorkerC5SemanticBaseV1,
):
    _restore_identity(_value, __name__, "loushang.coding.package_product_worker_windows_c5_base", _seen)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_worker_c5_base"
)
