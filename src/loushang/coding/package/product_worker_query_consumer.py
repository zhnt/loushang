"""Coding-owned, explicit read-only Consumer for a selected query Worker.

The contract is deliberately separate from ``coding.lsp``. A Worker that only
answers bounded symbol queries cannot provide LSP session, Tool, or diagnostics
facets. Product routing stays opt-in through a selected Worker composition.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from loushang.harness.capabilities.graph_runtime import CapabilityFacetSet
from loushang.harness.capabilities.provider_admission import (
    CapabilityProviderOwnerAuthority,
    CapabilityProviderOwnerSnapshot,
)
from loushang.harness.session.agent_product import AgentProductSession
from loushang.harness.worker.capability_query import CapabilityWorkerBindingV1
from loushang.harness.worker.facet_owner import (
    CapabilityWorkerFacetOwnerPolicy,
    WorkerSymbolQueryProfile,
)
from loushang.harness.worker.facet_proxy import _WorkerSymbolFacetConsumer

CODING_WORKER_QUERY_CAPABILITY_ID = "coding.worker.query"
CODING_WORKER_QUERY_FACET_ID = "query"
CODING_WORKER_QUERY_PROVIDER_ID = "worker.query"
CODING_WORKER_QUERY_OWNER_POLICY_REVISION = "coding-worker-query-v1"

_CODING_WORKER_QUERY_PROFILE = WorkerSymbolQueryProfile(
    capability_id=CODING_WORKER_QUERY_CAPABILITY_ID,
    owner_id="coding",
    facet_id=CODING_WORKER_QUERY_FACET_ID,
    provider_id=CODING_WORKER_QUERY_PROVIDER_ID,
    policy_revision=CODING_WORKER_QUERY_OWNER_POLICY_REVISION,
    selection_rule="product-selected-canary",
    label="Coding Worker query",
    max_result_chars=4096,
)
CODING_WORKER_QUERY_DEFINITION = _CODING_WORKER_QUERY_PROFILE.definition
CODING_WORKER_QUERY_REQUIREMENT = _CODING_WORKER_QUERY_PROFILE.requirement

_SYMBOL = re.compile(r"[A-Za-z_][A-Za-z0-9_.]{0,127}\Z")


def validate_coding_worker_query_symbol(symbol: str) -> str:
    if not isinstance(symbol, str) or _SYMBOL.fullmatch(symbol) is None:
        raise ValueError("Coding Worker query symbol is invalid")
    return symbol


def coding_worker_query_owner_authority() -> CapabilityProviderOwnerAuthority:
    """Return the exact first-party owner policy for this one Worker contract."""

    return _CODING_WORKER_QUERY_PROFILE.owner_authority()


def decode_coding_worker_query_result(value: object) -> str:
    """Decode only the bounded text result promised to Coding Consumers."""

    return _CODING_WORKER_QUERY_PROFILE.decode_text(value)


def bind_coding_worker_query_facet_owner(
    *,
    binding: CapabilityWorkerBindingV1,
    provider_owner: CapabilityProviderOwnerAuthority,
    current_owner_snapshot: Callable[[], CapabilityProviderOwnerSnapshot],
) -> CapabilityWorkerFacetOwnerPolicy:
    """Bind the Coding decoder only under the exact production owner policy."""

    return _CODING_WORKER_QUERY_PROFILE.bind_owner(
        binding=binding,
        provider_owner=provider_owner,
        current_owner_snapshot=current_owner_snapshot,
        decoder=decode_coding_worker_query_result,
    )


@dataclass(frozen=True, slots=True)
class CodingWorkerQueryCapabilityConsumer(_WorkerSymbolFacetConsumer):
    """One generation-scoped Product view of the admitted query facet."""

    facets: CapabilityFacetSet

    _query_requirement = CODING_WORKER_QUERY_REQUIREMENT
    _query_facet_id = CODING_WORKER_QUERY_FACET_ID
    _query_label = "Coding Worker query"
    _validate_symbol = staticmethod(lambda symbol: validate_coding_worker_query_symbol(symbol))


def bind_coding_worker_query_consumer(
    session: AgentProductSession,
) -> CodingWorkerQueryCapabilityConsumer:
    """Capture the explicit selected Worker from a prepared Product Session."""

    if not isinstance(session, AgentProductSession):
        raise TypeError("Coding Worker query requires a Product Session")
    return CodingWorkerQueryCapabilityConsumer(
        session.capture_host_product_consumer(CODING_WORKER_QUERY_REQUIREMENT)
    )


__all__ = [
    "CODING_WORKER_QUERY_CAPABILITY_ID",
    "CODING_WORKER_QUERY_DEFINITION",
    "CODING_WORKER_QUERY_FACET_ID",
    "CODING_WORKER_QUERY_OWNER_POLICY_REVISION",
    "CODING_WORKER_QUERY_PROVIDER_ID",
    "CODING_WORKER_QUERY_REQUIREMENT",
    "CodingWorkerQueryCapabilityConsumer",
    "bind_coding_worker_query_consumer",
    "bind_coding_worker_query_facet_owner",
    "coding_worker_query_owner_authority",
    "decode_coding_worker_query_result",
    "validate_coding_worker_query_symbol",
]
