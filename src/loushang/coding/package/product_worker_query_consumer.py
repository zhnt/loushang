"""Coding-owned, explicit read-only Consumer for a selected query Worker.

The contract is deliberately separate from ``coding.lsp``. A Worker that only
answers bounded symbol queries cannot provide LSP session, Tool, or diagnostics
facets. Product routing stays opt-in through a selected Worker composition.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from loushang.harness.capabilities.contracts import CapabilityDefinition
from loushang.harness.session.agent_product import (
    AgentProductSession,
    capture_worker_symbol_consumer,
)
from loushang.harness.worker.facet_owner import (
    WorkerSymbolQueryProfile,
)
from loushang.harness.worker.facet_proxy import _WorkerSymbolFacetConsumer

CODING_WORKER_QUERY_CAPABILITY_ID = "coding.worker.query"
CODING_WORKER_QUERY_FACET_ID = "query"
CODING_WORKER_QUERY_PROVIDER_ID = "worker.query"
CODING_WORKER_QUERY_OWNER_POLICY_REVISION = "coding-worker-query-v1"

CODING_WORKER_QUERY_DEFINITION = CapabilityDefinition(
    capability_id=CODING_WORKER_QUERY_CAPABILITY_ID,
    owner_id="coding",
    contract_version=1,
    facets=(CODING_WORKER_QUERY_FACET_ID,),
    scope="session",
    refresh_boundary="sealed",
    phase="final",
    authority_ceiling=frozenset(),
)

_CODING_WORKER_QUERY_PROFILE = WorkerSymbolQueryProfile(
    definition=CODING_WORKER_QUERY_DEFINITION,
    facet_id=CODING_WORKER_QUERY_FACET_ID,
    provider_id=CODING_WORKER_QUERY_PROVIDER_ID,
    policy_revision=CODING_WORKER_QUERY_OWNER_POLICY_REVISION,
    selection_rule="product-selected-canary",
    label="Coding Worker query",
    max_result_chars=4096,
    symbol_pattern=re.compile(r"[A-Za-z_][A-Za-z0-9_.]{0,127}\Z"),
    implementation_version=1,
)
CODING_WORKER_QUERY_REQUIREMENT = _CODING_WORKER_QUERY_PROFILE.requirement

validate_coding_worker_query_symbol = _CODING_WORKER_QUERY_PROFILE.validate_symbol
coding_worker_query_owner_authority = _CODING_WORKER_QUERY_PROFILE.owner_authority
decode_coding_worker_query_result = _CODING_WORKER_QUERY_PROFILE.decode_text
bind_coding_worker_query_facet_owner = _CODING_WORKER_QUERY_PROFILE.bind_owner


@dataclass(frozen=True, slots=True)
class CodingWorkerQueryCapabilityConsumer(_WorkerSymbolFacetConsumer):
    """One generation-scoped Product view of the admitted query facet."""

    _query_profile = _CODING_WORKER_QUERY_PROFILE


def bind_coding_worker_query_consumer(
    session: AgentProductSession,
) -> CodingWorkerQueryCapabilityConsumer:
    """Capture the explicit selected Worker from a prepared Product Session."""

    return capture_worker_symbol_consumer(session, CodingWorkerQueryCapabilityConsumer)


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
