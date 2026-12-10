"""Explicit Coding Product Session composition for one selected Worker.

The caller owns the contained Worker attempt until a Session publishes this
request or aborts it. This module neither selects a default route nor starts a
Worker. Product selection, Capability admission, and the live attempt must
already exist; their exact facts are rejoined before a Session may prepare.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.composition.base_product import (
    CodingBaseProductCompilation,
    CodingBaseProductSessionAssembly,
)
from loushang.coding.composition.provenance import CODING_COMPOSITION_STARTUP_TYPE
from loushang.coding.session.manager import SessionManager
from loushang.harness.package_product._worker_product_authority import (
    bind_coding_worker_query_authorities,
)
from loushang.harness.session._worker_operator_query import (
    bind_coding_worker_operator_query,
)
from loushang.harness.session._worker_provider import (
    CodingWorkerResumeSettlementBinding,
    CodingWorkerSessionCompositionError,
    WorkerSessionInputPreparation,
)
from loushang.harness.session.product_composition_assembly import (
    _WorkerOrdinarySessionBindingMethods,
)

from .product_worker_ordinary_error import CodingWorkerOrdinaryBootstrapError
from .product_worker_query_consumer import (
    _CODING_WORKER_QUERY_PROFILE,
    CodingWorkerQueryCapabilityConsumer,
)
from .product_worker_receipt import CodingWorkerProductReceiptOwner
from .product_worker_windows_receipt import CodingWindowsWorkerProductReceiptOwner

_RECEIPT_OWNERS = (CodingWorkerProductReceiptOwner, CodingWindowsWorkerProductReceiptOwner)
_CODING_BASE_POLICY, _CODING_QUERY_AUTHORITY = bind_coding_worker_query_authorities(
    base_type=CodingBaseProductCompilation,
    receipt_owner_types=_RECEIPT_OWNERS,
    profile=_CODING_WORKER_QUERY_PROFILE,
)

_WORKER_SESSION_INPUT_PREPARATION = WorkerSessionInputPreparation.for_coding_symbol_query(
    _CODING_WORKER_QUERY_PROFILE,
    receipt_owner_types=_RECEIPT_OWNERS,
    capability_authority_type=_CODING_QUERY_AUTHORITY,
    read_candidate=_CODING_BASE_POLICY._prepare_candidate,
    base_policy_type=_CODING_BASE_POLICY,
    bind_authority=_CODING_QUERY_AUTHORITY._bind_query_authority,
)
_WORKER_SESSION_COMPOSITION = _WORKER_SESSION_INPUT_PREPARATION.worker_composition
prepare_coding_product_worker_session_inputs = _WORKER_SESSION_INPUT_PREPARATION.prepare

compose_coding_product_worker_with_ordinary_session = _WORKER_SESSION_COMPOSITION.compose
validate_coding_product_worker_ordinary_session_inputs = _WORKER_SESSION_COMPOSITION.validate


@dataclass(frozen=True, slots=True)
class CodingProductWorkerOrdinarySessionBinding(_WorkerOrdinarySessionBindingMethods):
    """Exact ordinary and Worker graph facts accepted by one Coding Session."""

    resume_settlement: CodingWorkerResumeSettlementBinding | None = None

    _composition = _WORKER_SESSION_COMPOSITION
    _worker_session_label = "Coding"


_ORDINARY_WORKER = _WORKER_SESSION_INPUT_PREPARATION.bind_coding_ordinary(
    transcript_type=SessionManager,
    ordinary_type=CodingBaseProductSessionAssembly,
    startup_type=CODING_COMPOSITION_STARTUP_TYPE,
    error_type=CodingWorkerOrdinaryBootstrapError,
    binding_type=CodingProductWorkerOrdinarySessionBinding,
)

_OPERATOR_QUERY = bind_coding_worker_operator_query(
    ordinary=_ORDINARY_WORKER,
    consumer_type=CodingWorkerQueryCapabilityConsumer,
)
query_coding_product_worker = _OPERATOR_QUERY.query


__all__ = [
    "CodingProductWorkerOrdinarySessionBinding",
    "CodingWorkerSessionCompositionError",
    "compose_coding_product_worker_with_ordinary_session",
    "prepare_coding_product_worker_session_inputs",
    "validate_coding_product_worker_ordinary_session_inputs",
]
