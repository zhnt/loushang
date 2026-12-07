"""Explicit Coding Product Session composition for one selected Worker.

The caller owns the contained Worker attempt until a Session publishes this
request or aborts it. This module neither selects a default route nor starts a
Worker. Product selection, Capability admission, and the live attempt must
already exist; their exact facts are rejoined before a Session may prepare.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleProviderBinding,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PackageProductSelectedPluginManifestV1,
)
from loushang.harness.session._worker_provider import (
    CodingWorkerResumeSettlementBinding,
    WorkerSessionInputPreparation,
    bind_coding_pending_worker_session_inputs,
)
from loushang.harness.session.capability_composition_inputs import (
    SessionCapabilityCompositionInputs,
)
from loushang.harness.session.product_composition_assembly import (
    _WorkerOrdinarySessionBindingMethods,
    _WorkerSessionComposition,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.product_activation import ProductWorkerActivationReceiptV1

from .product_worker_capability import CodingProductWorkerCapabilityAuthority
from .product_worker_provider import (
    CodingWorkerBaseCompositionPolicyBinding,
    coding_worker_query_capability_provider,
    prepare_coding_selected_worker_provider_candidate,
)
from .product_worker_provider_host import (
    CodingPreparedWorkerProvider,
    prepare_coding_worker_provider_binding,
)
from .product_worker_query_consumer import (
    CODING_WORKER_QUERY_DEFINITION,
    CODING_WORKER_QUERY_FACET_ID,
    CODING_WORKER_QUERY_REQUIREMENT,
    coding_worker_query_owner_authority,
)


class CodingWorkerSessionCompositionError(WorkerOperationError):
    pass


_WORKER_SESSION_COMPOSITION = _WorkerSessionComposition(
    product_id="coding",
    worker_requirement=CODING_WORKER_QUERY_REQUIREMENT,
    worker_definition=CODING_WORKER_QUERY_DEFINITION,
    make_provider=coding_worker_query_capability_provider,
    make_provider_owner=coding_worker_query_owner_authority,
    read_candidate=prepare_coding_selected_worker_provider_candidate,
    error_type=CodingWorkerSessionCompositionError,
    error_prefix="coding_worker",
    invalid_composition_inputs="Coding Worker ordinary composition inputs are invalid",
    invalid_session_inputs="Coding Worker ordinary Session inputs are invalid",
)


_WORKER_SESSION_INPUT_PREPARATION = WorkerSessionInputPreparation(
    worker_composition=_WORKER_SESSION_COMPOSITION,
    prepare_binding=prepare_coding_worker_provider_binding,
    invalid_inputs_message="Coding Worker Session composition inputs are invalid",
    receipt_owner_types=CodingWorkerBaseCompositionPolicyBinding._base_receipt_owner_types,
    capability_authority_type=CodingProductWorkerCapabilityAuthority,
    bind_authority=CodingProductWorkerCapabilityAuthority._bind_query_authority,
    facet_id=CODING_WORKER_QUERY_FACET_ID,
)
prepare_coding_product_worker_session_inputs = _WORKER_SESSION_INPUT_PREPARATION.prepare
_bind_pending_worker_session_inputs = partial(
    bind_coding_pending_worker_session_inputs,
    bind_session_inputs=CodingPreparedWorkerProvider._bind_pending_session_inputs,
    session_inputs=_WORKER_SESSION_INPUT_PREPARATION,
    base_policy_type=CodingWorkerBaseCompositionPolicyBinding,
)


compose_coding_product_worker_with_ordinary_session = (
    _WORKER_SESSION_COMPOSITION.compose
)


validate_coding_product_worker_ordinary_session_inputs = (
    _WORKER_SESSION_COMPOSITION.validate
)


@dataclass(frozen=True, slots=True)
class CodingProductWorkerOrdinarySessionBinding(_WorkerOrdinarySessionBindingMethods):
    """Exact ordinary and Worker graph facts accepted by one Coding Session."""

    ordinary: SessionCapabilityCompositionInputs
    combined: SessionCapabilityCompositionInputs
    workspace_binding: CapabilityBundleProviderBinding
    selected_worker_manifest: PackageProductSelectedPluginManifestV1 | None = None
    activation_receipt: ProductWorkerActivationReceiptV1 | None = None
    resume_settlement: CodingWorkerResumeSettlementBinding | None = None

    _composition = _WORKER_SESSION_COMPOSITION
    _worker_session_label = "Coding"


__all__ = [
    "CodingProductWorkerOrdinarySessionBinding",
    "CodingWorkerSessionCompositionError",
    "compose_coding_product_worker_with_ordinary_session",
    "prepare_coding_product_worker_session_inputs",
    "validate_coding_product_worker_ordinary_session_inputs",
]
