"""Internal Coding Product receipt issuance for one selected Worker candidate.

No default Session route constructs this owner. Native preparation, containment,
Capability publication, and public Worker authoring remain separate gates.
"""

from __future__ import annotations

from typing import Protocol

from loushang.coding.session.manager import SessionManager
from loushang.harness.package_product._coding_worker_installed_native import (
    CodingProductInstalledWorkerReleaseReader as CodingProductInstalledWorkerReleaseReader,
)
from loushang.harness.package_product._coding_worker_installed_native import (
    CodingWorkerNativeLaunchMaterialV1 as CodingWorkerNativeLaunchMaterialV1,
)
from loushang.harness.package_product._posix_worker_journals import (
    CodingPosixProductWorkerStartGate,
    bind_coding_posix_worker_preparation,
)
from loushang.harness.package_product._worker_history_access import (
    _CodingReceiptHistory as _CodingReceiptHistory,
)
from loushang.harness.package_product._worker_product_authority import (
    CodingWorkerSelectedPayloadV1 as CodingWorkerSelectedPayloadV1,
)
from loushang.harness.package_product._worker_product_authority import (
    ProductNativeClosureReadPort,
    ProductSessionDiscoveryReadPort,
    _CodingPosixWorkerReceiptCustody,
    _PosixWorkerPreparationBindings,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.contracts import ManagedWorkerLaunchRequestV1
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptError,
    CodingWorkerReceiptRecordV1,
)
from loushang.harness.worker.product_activation import (
    ProductWorkerActivationReceiptV1 as ProductWorkerActivationReceiptV1,
)
from loushang.harness.worker.product_facts import (
    CodingWorkerNativeClosureV1,
)
from loushang.harness.worker.product_facts import (
    CodingWorkerOptInV1 as CodingWorkerOptInV1,
)

from .product_worker_discovery import CodingWorkerTranscriptDiscoveryReader
from .product_worker_policy import (
    _DERIVE_SELECTED_WORKER_POLICY,
)
from .product_worker_policy import (
    CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID as CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID,
)
from .product_worker_policy import (
    CodingWorkerNativeClosureReadError as CodingWorkerNativeClosureReadError,
)


class CodingWorkerNativeClosureReadPort(ProductNativeClosureReadPort, Protocol):
    """Product-bound native facts; changes share the selection/GC gate."""

    def current_closure(self) -> CodingWorkerNativeClosureV1: ...


class CodingWorkerSessionDiscoveryReadPort(ProductSessionDiscoveryReadPort, Protocol):
    """Product-bound resumed Session discovery, rechecked for each witness."""


class _CodingWorkerReceiptInputs:
    """Exact Coding transcript owner and Product policy for the receipt machine."""

    _receipt_session_type = staticmethod(lambda: SessionManager)
    _receipt_discovery_type = staticmethod(lambda: CodingWorkerTranscriptDiscoveryReader)
    _derive_domain_policy = staticmethod(_DERIVE_SELECTED_WORKER_POLICY)


class CodingWorkerProductReceiptOwner(_CodingWorkerReceiptInputs, _CodingPosixWorkerReceiptCustody):
    """Issue and recheck through the original POSIX Product authority."""

    def _worker_preparation(self) -> _PosixWorkerPreparationBindings:
        return _POSIX_PREPARATION


class CodingProductWorkerStartGate(CodingPosixProductWorkerStartGate[CodingWorkerProductReceiptOwner]):
    """Single-use Product-held write authority for an exact gated H6 child."""

    _receipt_owner_type = CodingWorkerProductReceiptOwner

    def __init__(
        self,
        *,
        receipt_owner: CodingWorkerProductReceiptOwner,
        receipt: ProductWorkerActivationReceiptV1,
        worker_request: ManagedWorkerLaunchRequestV1,
        attempt_id: str,
    ) -> None:
        super().__init__(
            receipt_owner=receipt_owner,
            receipt=receipt,
            worker_request=worker_request,
            attempt_id=attempt_id,
        )

    @property
    def receipt_owner(self) -> CodingWorkerProductReceiptOwner:
        return super().receipt_owner


_restore_identity(
    CodingProductWorkerStartGate, __name__,
    "loushang.coding.package.product_worker_start_gate", set(),
)

_PAYLOAD_CUSTODY, _POSIX_PREPARATION = bind_coding_posix_worker_preparation(
    receipt_owner_type=CodingWorkerProductReceiptOwner,
    start_gate=CodingProductWorkerStartGate,
)


__all__ = [
    "CodingWorkerNativeClosureReadPort",
    "CodingWorkerProductReceiptOwner",
    "CodingWorkerReceiptError",
    "CodingWorkerReceiptRecordV1",
    "CodingWorkerSessionDiscoveryReadPort",
]
