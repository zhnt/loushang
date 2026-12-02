"""Rejoin a live Coding Product Worker receipt to inert Provider admission facts.

The Capability owner still decides eligibility. This bridge does not grant a
facet, start a Worker, construct a graph binding, or change Session routing.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from loushang.coding.composition.base_product import CodingBaseProductCompilation
from loushang.harness.capabilities.contracts import (
    CapabilityDefinition,
)
from loushang.harness.capabilities.provider_admission import (
    CapabilityProviderCandidateEnvelope,
)
from loushang.harness.capabilities.providers import CapabilityBundleProvider
from loushang.harness.package_product._worker_product_authority import (
    _ProductWorkerBaseCompositionPolicyMethods,
)
from loushang.harness.worker.contracts import WorkerOperationError
from loushang.harness.worker.product_activation import ProductWorkerActivationReceiptV1

from .product_worker_query_consumer import (
    CODING_WORKER_QUERY_DEFINITION,
    CODING_WORKER_QUERY_PROVIDER_ID,
)
from .product_worker_receipt import (
    CodingWorkerProductReceiptOwner,
    CodingWorkerSelectedPayloadV1,
)
from .product_worker_windows_receipt import CodingWindowsWorkerProductReceiptOwner

_CodingWorkerReceiptOwner = (
    CodingWorkerProductReceiptOwner | CodingWindowsWorkerProductReceiptOwner
)


class CodingWorkerProviderCandidateError(WorkerOperationError):
    pass


@dataclass(frozen=True, slots=True)
class CodingWorkerBaseCompositionPolicyBinding(
    _ProductWorkerBaseCompositionPolicyMethods[CodingWorkerSelectedPayloadV1]
):
    """Product-owned bridge from a current base policy to one Worker receipt.

    The Worker activation policy remains distinct. Its receipt fingerprint is
    part of the Provider candidate, so changes to that policy stale admission.
    """

    base: CodingBaseProductCompilation = field(repr=False)
    receipt_owner: _CodingWorkerReceiptOwner = field(repr=False)
    receipt: ProductWorkerActivationReceiptV1 = field(repr=False)

    _base_type = CodingBaseProductCompilation
    _base_receipt_owner_types = (
        CodingWorkerProductReceiptOwner, CodingWindowsWorkerProductReceiptOwner,
    )
    _base_product_id = "coding"
    _base_plugin_id = "coding.base"
    _base_label = "Coding Worker"
    _base_policy_failure = staticmethod(
        lambda code: CodingWorkerProviderCandidateError(
            "coding_worker_provider_" + code
        )
    )


def coding_worker_query_capability_provider(plugin_id: str) -> CapabilityBundleProvider:
    """Describe the one Coding-owned query Provider selected by a Product receipt."""

    if not isinstance(plugin_id, str) or not plugin_id:
        raise ValueError("Coding Worker query Provider Plugin ID is invalid")
    return CapabilityBundleProvider.for_definition(
        CODING_WORKER_QUERY_DEFINITION,
        provider_id=CODING_WORKER_QUERY_PROVIDER_ID,
        implementation_version=1,
        source_id=f"plugin:{plugin_id}",
        selection_rule="product-selected-canary",
    )


def prepare_coding_selected_worker_provider_candidate(
    *,
    receipt_owner: _CodingWorkerReceiptOwner,
    receipt: ProductWorkerActivationReceiptV1,
    definition: CapabilityDefinition,
    provider: CapabilityBundleProvider,
    base_policy_binding: CodingWorkerBaseCompositionPolicyBinding | None = None,
) -> CapabilityProviderCandidateEnvelope:
    """Capture exact Product-selected bytes and form an owner-reviewable record."""
    return CodingWorkerBaseCompositionPolicyBinding._prepare_candidate(
        receipt_owner=receipt_owner,
        receipt=receipt,
        definition=definition,
        provider=provider,
        base_policy_binding=base_policy_binding,
    )


__all__ = [
    "CodingWorkerBaseCompositionPolicyBinding",
    "CodingWorkerProviderCandidateError",
    "coding_worker_query_capability_provider",
    "prepare_coding_selected_worker_provider_candidate",
]
