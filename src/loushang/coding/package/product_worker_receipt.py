"""Internal Coding Product receipt issuance for one selected Worker candidate.

No default Session route constructs this owner. Native preparation, containment,
Capability publication, and public Worker authoring remain separate gates.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from loushang.coding.session.manager import SessionManager
from loushang.harness.package_product._posix_worker_journals import (
    bind_coding_posix_receipt_owner,
)
from loushang.harness.package_product._worker_product_authority import (
    ProductNativeClosureReadPort,
    ProductSessionDiscoveryReadPort,
    bind_worker_transcript_discovery,
)
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptError,
    CodingWorkerReceiptRecordV1,
)
from loushang.harness.worker.product_facts import (
    CodingWorkerNativeClosureV1,
)


class CodingWorkerNativeClosureReadPort(ProductNativeClosureReadPort, Protocol):
    """Product-bound native facts; changes share the selection/GC gate."""

    def current_closure(self) -> CodingWorkerNativeClosureV1: ...


class CodingWorkerSessionDiscoveryReadPort(ProductSessionDiscoveryReadPort, Protocol):
    """Product-bound resumed Session discovery, rechecked for each witness."""


_WORKER_TRANSCRIPT_DISCOVERY = bind_worker_transcript_discovery(SessionManager)
(
    CodingWorkerProductReceiptOwner, _START_GATE, _PAYLOAD_CUSTODY, _POSIX_PREPARATION,
) = bind_coding_posix_receipt_owner(_WORKER_TRANSCRIPT_DISCOVERY, module=__name__)

if TYPE_CHECKING:
    from loushang.harness.package_product._posix_worker_journals import (
        CodingPosixProductWorkerStartGate,
    )
    from loushang.harness.package_product._worker_product_authority import (
        _CodingPosixWorkerReceiptCustody,
    )

    CodingProductWorkerStartGate = CodingPosixProductWorkerStartGate[_CodingPosixWorkerReceiptCustody]
else:
    CodingProductWorkerStartGate = _START_GATE


__all__ = [
    "CodingWorkerNativeClosureReadPort",
    "CodingWorkerProductReceiptOwner",
    "CodingWorkerReceiptError",
    "CodingWorkerReceiptRecordV1",
    "CodingWorkerSessionDiscoveryReadPort",
]
