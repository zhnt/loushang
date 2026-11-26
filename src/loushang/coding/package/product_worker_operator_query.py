"""Explicit Linux Product query through one installed, selected Worker.

This is an operator action against an existing Coding transcript. It never
creates a transcript, invokes a model, or changes ordinary Session routing.
"""

from __future__ import annotations

import time
from functools import partial
from pathlib import Path

from loushang.coding.package.worker_preparation_inputs import (
    CodingWorkerProductReceiptOwner,
)
from loushang.coding.session.manager import SessionManager
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeBindingV1,
)
from loushang.harness.session._worker_operator_query import _query_selected_worker_once
from loushang.harness.transcript import AgentTranscriptDirectoryRuntime
from loushang.harness.worker.contracts import (
    WorkerOperationError,
)
from loushang.harness.worker.product_activation import (
    ProductWorkerActivationReceiptV1,
)

from .product_worker_capability import (
    _bind_query_authority,
)
from .product_worker_query_consumer import (
    CODING_WORKER_QUERY_FACET_ID,
    bind_coding_worker_query_consumer,
    validate_coding_worker_query_symbol,
)
from .product_worker_receipt import open_coding_product_selected_worker_receipt_owner
from .product_worker_session_composition import (
    _WORKER_SESSION_COMPOSITION,
    prepare_coding_product_worker_session_inputs,
)

_QUERY_PRODUCT_ID = "coding"
_QUERY_ERROR_PREFIX = "coding_worker_query"
_QUERY_CORRELATION_ID = "coding-product-worker-query"
_QUERY_CLEANUP_NOTE = "Coding Worker query C5 cleanup also failed: "


class CodingWorkerOperatorQueryError(WorkerOperationError):
    pass


def _open_selected_receipt(
    runtime: PackageProductRuntimeBindingV1,
    session_file: Path,
    manager: SessionManager,
    *,
    product: PosixLocalWheelProductSessionOwner,
    plugin_id: str,
) -> tuple[CodingWorkerProductReceiptOwner, ProductWorkerActivationReceiptV1] | None:
    owner = open_coding_product_selected_worker_receipt_owner(
        product_owner=product,
        runtime=runtime,
        plugin_id=plugin_id,
        transcript_directory=AgentTranscriptDirectoryRuntime(
            session_dir=session_file.parent
        ),
        session_manager=manager,
    )
    receipt = owner.issue()
    if receipt is None:
        return None
    return owner, receipt


async def query_coding_product_worker(
    *,
    product: PosixLocalWheelProductSessionOwner,
    workspace: Path,
    plugin_id: str,
    session_file: Path,
    symbol: str,
) -> str:
    """Consume one bounded query from an installed Worker in a real Product Session."""

    if not isinstance(product, PosixLocalWheelProductSessionOwner):
        raise TypeError("Coding Worker query requires a POSIX Product owner")
    try:
        symbol = validate_coding_worker_query_symbol(symbol)
    except ValueError as exc:
        raise CodingWorkerOperatorQueryError(
            "coding_worker_query_symbol_invalid"
        ) from exc
    return await _query_selected_worker_once(
        product=product,
        product_id=_QUERY_PRODUCT_ID,
        workspace=workspace,
        session_file=session_file,
        transcript_type=SessionManager,
        open_query=partial(_open_selected_receipt, product=product, plugin_id=plugin_id),
        symbol=symbol,
        plugin_id=plugin_id,
        composition=_WORKER_SESSION_COMPOSITION,
        bind_authority=_bind_query_authority,
        facet_id=CODING_WORKER_QUERY_FACET_ID,
        query=lambda session, symbol: bind_coding_worker_query_consumer(session).query(
            symbol=symbol
        ),
        prepare_inputs=prepare_coding_product_worker_session_inputs,
        clock=lambda: int(time.time()),
        eligibility_duration=300,
        admission_duration=180,
        failure=CodingWorkerOperatorQueryError,
        error_prefix=_QUERY_ERROR_PREFIX,
        correlation_id=_QUERY_CORRELATION_ID,
        cleanup_note=_QUERY_CLEANUP_NOTE,
    )


__all__ = ["CodingWorkerOperatorQueryError", "query_coding_product_worker"]
