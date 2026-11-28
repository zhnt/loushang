"""Coding public C5 records over the shared Worker replay mechanism."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.worker.activation_state_journal import (
    _StateRecord as _StateRecord,
)
from loushang.harness.worker.history._activation_base import (
    _ActivationBaseMethods,
    _ActivationReplayFields,
)
from loushang.harness.worker.history._base_codec import (
    bind_history_schema,
    history_record,
)


@history_record
class CodingWorkerActivationReplayV2(_ActivationReplayFields):
    pass


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWorkerActivationSemanticBaseV2(_ActivationBaseMethods):
    _replay_type = CodingWorkerActivationReplayV2

__all__ = ["CodingWorkerActivationReplayV2", "CodingWorkerActivationSemanticBaseV2"]
