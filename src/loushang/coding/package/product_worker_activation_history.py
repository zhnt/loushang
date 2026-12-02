"""Coding public projection types; C5 history validation belongs to Worker."""

from __future__ import annotations

from loushang.harness.worker.activation_state_journal import _StateRecord
from loushang.harness.worker.history._activation import (
    _RetainedAttemptFields,
    project_retained_attempts,
)
from loushang.harness.worker.history._activation import (
    decode_activation_history as decode_coding_worker_activation_history,
)
from loushang.harness.worker.history._activation import (
    validate_activation_attempt_history as validate_coding_worker_activation_attempt_history,
)
from loushang.harness.worker.history._base_codec import history_record


@history_record
class CodingProductWorkerRetainedAttemptV1(_RetainedAttemptFields):
    """Last retained C5 state for an attempt, including a compacted one."""



def project_coding_worker_retained_attempts(
    records: tuple[_StateRecord, ...],
) -> tuple[CodingProductWorkerRetainedAttemptV1, ...]:
    return project_retained_attempts(
        records, record_type=CodingProductWorkerRetainedAttemptV1
    )


__all__ = [
    "CodingProductWorkerRetainedAttemptV1",
    "decode_coding_worker_activation_history",
    "project_coding_worker_retained_attempts",
    "validate_coding_worker_activation_attempt_history",
]
