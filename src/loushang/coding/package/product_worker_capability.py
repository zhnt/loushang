"""Bind a Capability owner's policy reader to one selected Product Worker.

This private seam grants no Capability publication or Worker activation. The
Capability owner supplies its own exact binding and current policy reader;
Coding rechecks the selected Product launch material before each domain read.
"""

from __future__ import annotations

from loushang.harness.package_product._worker_product_authority import (
    _ProductWorkerCapabilityAuthority,
)
from loushang.harness.worker.contracts import WorkerOperationError

from .product_worker_provider import CodingWorkerBaseCompositionPolicyBinding
from .product_worker_query_consumer import bind_coding_worker_query_facet_owner
from .product_worker_receipt import CodingWorkerSelectedPayloadV1


class CodingWorkerCapabilityBindingError(WorkerOperationError):
    pass


class CodingProductWorkerCapabilityAuthority(
    _ProductWorkerCapabilityAuthority[CodingWorkerSelectedPayloadV1]
):
    """Current Product selection joined to a separate Capability owner policy."""

    _capability_receipt_owner_types = CodingWorkerBaseCompositionPolicyBinding._base_receipt_owner_types
    _capability_invalid_inputs = "Coding Worker Capability authority inputs are invalid"
    _bind_query_facet_owner = staticmethod(bind_coding_worker_query_facet_owner)
    _capability_failure = staticmethod(
        lambda code: CodingWorkerCapabilityBindingError("coding_worker_" + code)
    )


__all__ = [
    "CodingProductWorkerCapabilityAuthority",
    "CodingWorkerCapabilityBindingError",
]
