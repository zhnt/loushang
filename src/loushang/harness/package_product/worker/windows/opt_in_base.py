"""Typed Windows Worker opt-in base for a future Product history cutover.

This projects a guarded V1 source and can validate later records. It does not
publish a cutover, replace the current journal, or authorize deletion.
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
from loushang.harness.worker.history._base_codec import (
    bind_history_schema,
    history_record,
)
from loushang.harness.worker.history._opt_in import (
    CodingWorkerOptInDecisionV1,
    CodingWorkerOptInJournalError,
    _OptInReplayFields,
)
from loushang.harness.worker.history._windows_opt_in_base import (
    _WindowsOptInBaseMethods,
)


@history_record
class CodingWindowsWorkerOptInReplayV1(_OptInReplayFields):
    latest_decisions: tuple[CodingWorkerOptInDecisionV1, ...]


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerOptInSemanticBaseV1(
    _WindowsOptInBaseMethods[CodingWindowsWorkerOptInReplayV1]
):
    _preparation_type = CodingWindowsWorkerHistoryPreparationV1
    _decision_type = CodingWorkerOptInDecisionV1
    _error_type = CodingWorkerOptInJournalError
    _replay_type = CodingWindowsWorkerOptInReplayV1

    latest_decisions: tuple[CodingWorkerOptInDecisionV1, ...]


__all__ = [
    "CodingWindowsWorkerOptInReplayV1",
    "CodingWindowsWorkerOptInSemanticBaseV1",
]


_seen: set[int] = set()
for _value in (
    CodingWindowsWorkerOptInReplayV1,
    CodingWindowsWorkerOptInSemanticBaseV1,
):
    _restore_identity(_value, __name__, "loushang.coding.package_product_worker_windows_opt_in_base", _seen)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_worker_opt_in_base"
)
