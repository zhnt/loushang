"""Public Coding record names over the shared Worker history mechanisms."""

from __future__ import annotations

from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._supervisor import (
    _SupervisorBaseMethods,
    _SupervisorKeyMethods,
    _SupervisorReplayFields,
)
from loushang.harness.worker.journal import (
    WorkerAttemptRecordV1 as WorkerAttemptRecordV1,
)


@history_record
class CodingWorkerSupervisorKeyBaseV2(_SupervisorKeyMethods):
    pass


@history_record
class CodingWorkerSupervisorReplayV2(_SupervisorReplayFields):
    key_states: tuple[CodingWorkerSupervisorKeyBaseV2, ...]


@history_record
class CodingWorkerSupervisorSemanticBaseV2(_SupervisorBaseMethods):
    key_states: tuple[CodingWorkerSupervisorKeyBaseV2, ...]

    _key_type = CodingWorkerSupervisorKeyBaseV2
    _replay_type = CodingWorkerSupervisorReplayV2


CodingWorkerSupervisorSemanticBaseV2._wire_schema = (
    CodingWorkerSupervisorSemanticBaseV2._make_wire_schema()
)

__all__ = [
    "CodingWorkerSupervisorKeyBaseV2",
    "CodingWorkerSupervisorReplayV2",
    "CodingWorkerSupervisorSemanticBaseV2",
]
