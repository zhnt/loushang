"""Private Coding Host for one owner-admitted read-only Worker Provider."""

from __future__ import annotations

from loushang.harness.session._worker_provider import (
    CodingWorkerProviderHostError,
    bind_coding_worker_provider_host,
)

from .product_worker_capability import CodingProductWorkerCapabilityAuthority
from .product_worker_provider import (
    CodingWorkerBaseCompositionPolicyBinding,
    prepare_coding_selected_worker_provider_candidate,
)

CodingPreparedWorkerProvider = bind_coding_worker_provider_host(
    receipt_owner_types=CodingWorkerBaseCompositionPolicyBinding._base_receipt_owner_types,
    capability_authority_type=CodingProductWorkerCapabilityAuthority,
    read_candidate=prepare_coding_selected_worker_provider_candidate,
)
prepare_coding_worker_provider_binding = CodingPreparedWorkerProvider._prepare


__all__ = [
    "CodingPreparedWorkerProvider",
    "CodingWorkerProviderHostError",
    "prepare_coding_worker_provider_binding",
]
