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
from loushang.coding.session.manager import SessionManager
from loushang.harness.package_product._worker_product_authority import (
    WorkerReceiptPreparation,
)
from loushang.harness.session._worker_provider import (
    CodingWorkerResumeSettlementBinding,
    CodingWorkerSessionCompositionError,
    WorkerSessionInputPreparation,
)
from loushang.harness.session.composition_evidence import (
    CODING_COMPOSITION_STARTUP_TYPE,
)
from loushang.harness.session.product_composition_assembly import (
    OrdinaryWorkerSessionPreparation as OrdinaryWorkerSessionPreparation,
)
from loushang.harness.session.product_composition_assembly import (
    _WorkerOrdinarySessionBindingMethods,
)
from loushang.harness.session.session_worker_query.preparation import (
    load_operator_query,
    load_query_tool,
)

from .product_worker_ordinary_error import CodingWorkerOrdinaryBootstrapError
from .product_worker_query_consumer import (
    _CODING_WORKER_QUERY_PROFILE,
    CodingWorkerQueryCapabilityConsumer,
)
from .worker_tool_identity import CODING_WORKER_QUERY_TOOL_NAME

_WORKER_RECEIPTS = WorkerReceiptPreparation.bind(SessionManager, module=__name__)
# Publish the concrete Product bindings where their transcript type is selected.
CodingWorkerProductReceiptOwner = _WORKER_RECEIPTS.posix_owner
CodingProductWorkerStartGate = _WORKER_RECEIPTS.posix_start_gate
CodingWindowsWorkerProductReceiptOwner = _WORKER_RECEIPTS.windows_owner
CodingWindowsWorkerCleanupEvidenceAuthority = _WORKER_RECEIPTS.windows_evidence

_WORKER_SESSION_INPUT_PREPARATION = WorkerSessionInputPreparation.for_coding_symbol_query(
    _CODING_WORKER_QUERY_PROFILE,
    base_type=CodingBaseProductCompilation,
    receipt_owner_types=_WORKER_RECEIPTS.owner_types,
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


_ORDINARY_WORKER = OrdinaryWorkerSessionPreparation(
    session_inputs=_WORKER_SESSION_INPUT_PREPARATION,
    posix=_WORKER_SESSION_INPUT_PREPARATION.bind_pending(
        receipt_owner_type=_WORKER_RECEIPTS.posix_owner,
    ),
    windows=_WORKER_SESSION_INPUT_PREPARATION.bind_pending(
        receipt_owner_type=_WORKER_RECEIPTS.windows_owner,
    ),
    invalid_inputs="Coding Worker ordinary Product inputs are invalid",
    startup_label="Coding Session",
    eligibility_duration=300_000,
    admission_duration=180_000,
    product_label="Coding",
    load_query_tool=load_query_tool,
    load_operator_query=load_operator_query,
    transcript_type=SessionManager,
    ordinary_type=CodingBaseProductSessionAssembly,
    startup_type=CODING_COMPOSITION_STARTUP_TYPE,
    startup_failure=lambda code: CodingWorkerOrdinaryBootstrapError(f"coding_worker_ordinary_{code}"),
    binding_type=CodingProductWorkerOrdinarySessionBinding,
    query_consumer_type=CodingWorkerQueryCapabilityConsumer,
    turn_tool_name=CODING_WORKER_QUERY_TOOL_NAME,
    turn_tool_description="Query one symbol through the explicitly selected read-only Coding Worker Provider.",
)

query_coding_product_worker = _ORDINARY_WORKER.bind_operator_query().query


__all__ = [
    "CodingProductWorkerOrdinarySessionBinding",
    "CodingWorkerSessionCompositionError",
    "compose_coding_product_worker_with_ordinary_session",
    "prepare_coding_product_worker_session_inputs",
    "validate_coding_product_worker_ordinary_session_inputs",
]
