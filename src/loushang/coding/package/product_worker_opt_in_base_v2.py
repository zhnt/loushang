"""Coding public opt-in bases over the shared Worker history mechanisms."""

from __future__ import annotations

from loushang.harness.worker.history._base_codec import (
    bind_history_schema,
    history_record,
)
from loushang.harness.worker.history._opt_in import (
    _OptInBaseMethods,
    _OptInReplayFields,
)

from .product_worker_opt_in import (
    CodingWorkerOptInDecisionV1,
    CodingWorkerOptInJournalError,
)


@history_record
class CodingWorkerOptInReplayV2(_OptInReplayFields):
    latest_decisions: tuple[CodingWorkerOptInDecisionV1, ...]


@bind_history_schema
@history_record
class CodingWorkerOptInSemanticBaseV2(_OptInBaseMethods):
    latest_decisions: tuple[CodingWorkerOptInDecisionV1, ...]

    _decision_type = CodingWorkerOptInDecisionV1
    _error_type = CodingWorkerOptInJournalError
    _replay_type = CodingWorkerOptInReplayV2

__all__ = ["CodingWorkerOptInReplayV2", "CodingWorkerOptInSemanticBaseV2"]
