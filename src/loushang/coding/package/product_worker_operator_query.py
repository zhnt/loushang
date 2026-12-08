"""Explicit Linux Product query through one installed, selected Worker.

This is an operator action against an existing Coding transcript. It never
creates a transcript, invokes a model, or changes ordinary Session routing.
"""

from __future__ import annotations

import time

from loushang.coding.session.manager import SessionManager
from loushang.harness.session._worker_operator_query import SelectedWorkerOperatorQuery
from loushang.harness.worker.contracts import (
    WorkerOperationError,
)

from .product_worker_query_consumer import CodingWorkerQueryCapabilityConsumer
from .product_worker_receipt import CodingWorkerProductReceiptOwner
from .product_worker_session_composition import _WORKER_SESSION_INPUT_PREPARATION

_QUERY_ERROR_PREFIX = "coding_worker_query"
_QUERY_CORRELATION_ID = "coding-product-worker-query"
_QUERY_CLEANUP_NOTE = "Coding Worker query C5 cleanup also failed: "


class CodingWorkerOperatorQueryError(WorkerOperationError):
    pass


_OPERATOR_QUERY = SelectedWorkerOperatorQuery(
    transcript_type=SessionManager,
    open_receipt_owner=lambda **inputs: CodingWorkerProductReceiptOwner._open_product_selected(**inputs),
    session_inputs=_WORKER_SESSION_INPUT_PREPARATION,
    consumer_type=CodingWorkerQueryCapabilityConsumer,
    clock=lambda: int(time.time()),
    eligibility_duration=300,
    admission_duration=180,
    failure=CodingWorkerOperatorQueryError,
    error_prefix=_QUERY_ERROR_PREFIX,
    invalid_product="Coding Worker query requires a POSIX Product owner",
    correlation_id=_QUERY_CORRELATION_ID,
    cleanup_note=_QUERY_CLEANUP_NOTE,
)

query_coding_product_worker = _OPERATOR_QUERY.query


__all__ = ["CodingWorkerOperatorQueryError", "query_coding_product_worker"]
