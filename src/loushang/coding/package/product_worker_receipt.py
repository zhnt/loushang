"""Internal Coding Product receipt issuance for one selected Worker candidate.

No default Session route constructs this owner. Native preparation, containment,
Capability publication, and public Worker authoring remain separate gates.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from loushang.coding.session.manager import SessionManager
from loushang.harness.package_product._coding_worker_installed_native import (
    CodingProductInstalledWorkerReleaseReader,
    CodingWorkerNativeLaunchMaterialV1,
    open_coding_product_installed_worker_release_reader,
)
from loushang.harness.package_product._worker_history_access import (
    PosixProductWorkerHistoryAccess,
)
from loushang.harness.package_product._worker_product_authority import (
    ProductNativeClosureReadPort,
    ProductSessionDiscoveryReadPort,
    _PosixWorkerPreparationBindings,
    _PosixWorkerProductReceiptAuthority,
    _ProductWorkerReceiptAuthority,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeActivationError,
)
from loushang.harness.package_product.product_worker_candidate import (
    ProductWorkerSelectedPayloadFacts,
)
from loushang.harness.plugin_management.package_product import (
    PackageProductRuntimeReadError,
)
from loushang.harness.worker.history._read_v2 import _CODING_HISTORY_READER
from loushang.harness.worker.history._receipt_store import (
    ReceiptHistory,
)
from loushang.harness.worker.history._receipts import (
    _CODING_RECEIPT_CODEC as _CODEC,
)
from loushang.harness.worker.history._receipts import (
    CodingWorkerReceiptError,
    CodingWorkerReceiptRecordV1,
)
from loushang.harness.worker.history._receipts import (
    _parse_coding_receipt_segment as _parse_receipt_segment,  # noqa: F401 (legacy import)
)
from loushang.harness.worker.product_activation import (
    ProductWorkerActivationReceiptV1 as ProductWorkerActivationReceiptV1,
)
from loushang.harness.worker.product_facts import (
    CodingWorkerNativeClosureV1,
    CodingWorkerOptInV1,
)

from .product_worker_discovery import CodingWorkerTranscriptDiscoveryReader
from .product_worker_opt_in import CodingWorkerOptInJournal
from .product_worker_policy import (
    _DERIVE_SELECTED_WORKER_POLICY,
    CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID,
    CodingWorkerNativeClosureReadError,
    CodingWorkerPolicySelectionError,
)


class CodingWorkerNativeClosureReadPort(ProductNativeClosureReadPort, Protocol):
    """Product-bound native facts; changes share the selection/GC gate."""

    def current_closure(self) -> CodingWorkerNativeClosureV1: ...


class CodingWorkerSessionDiscoveryReadPort(ProductSessionDiscoveryReadPort, Protocol):
    """Product-bound resumed Session discovery, rechecked for each witness."""


@dataclass(frozen=True, slots=True)
class CodingWorkerSelectedPayloadV1(ProductWorkerSelectedPayloadFacts):
    """Fresh Product Store bytes for one receipt; no executable authority."""


class _CodingReceiptHistory(ReceiptHistory[CodingWorkerReceiptRecordV1]):
    _record_type = CodingWorkerReceiptRecordV1
    _record_codec = _CODEC

    def __init__(self, path: Path, *, access: PosixProductWorkerHistoryAccess) -> None:
        super().__init__(
            path,
            access=access,
            history_reader=_CODING_HISTORY_READER,
            error_type=CodingWorkerReceiptError,
        )


class _CodingWorkerReceiptAuthority(
    _ProductWorkerReceiptAuthority[CodingWorkerSelectedPayloadV1]
):
    _receipt_error = CodingWorkerReceiptError
    _error_prefix = "coding_worker_"
    _product_id = "coding"
    _receipt_session_label = "Coding Session owner"
    _receipt_session_type = staticmethod(lambda: SessionManager)
    _receipt_discovery_type = staticmethod(lambda: CodingWorkerTranscriptDiscoveryReader)
    _max_files = 64
    _max_total_bytes = 16 * 1024 * 1024
    _opt_in_type = CodingWorkerOptInV1
    _native_closure_type = CodingWorkerNativeClosureV1
    _native_profile_id = CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID

    _derive_domain_policy = staticmethod(_DERIVE_SELECTED_WORKER_POLICY)

    _payload_type = CodingWorkerSelectedPayloadV1


class CodingWorkerProductReceiptOwner(
    _CodingReceiptHistory,
    _PosixWorkerProductReceiptAuthority[
        CodingWorkerReceiptRecordV1,
        CodingWorkerSelectedPayloadV1,
        CodingWorkerNativeLaunchMaterialV1,
    ],
    _CodingWorkerReceiptAuthority,
):
    """Issue/recheck through the original storage and Core authority."""

    _native_reader_type = CodingProductInstalledWorkerReleaseReader
    _open_installed_native_reader = staticmethod(open_coding_product_installed_worker_release_reader)
    _native_error = CodingWorkerNativeClosureReadError

    _receipt_factory_label = "Coding Worker"
    _receipt_opt_in_journal_type = staticmethod(lambda: CodingWorkerOptInJournal)

    _stale_derivation_errors = (
        CodingWorkerPolicySelectionError,
        CodingWorkerNativeClosureReadError,
        PackageProductRuntimeActivationError,
        PackageProductRuntimeReadError,
    )

    _opt_in: CodingWorkerOptInJournal
    _receipt_history_type = _CodingReceiptHistory

    __init__ = _PosixWorkerProductReceiptAuthority._initialize_receipt_owner

    def _worker_preparation(self) -> _PosixWorkerPreparationBindings:
        from .worker_preparation_inputs import _POSIX_PREPARATION

        return _POSIX_PREPARATION


read_coding_product_worker_receipt_record = CodingWorkerProductReceiptOwner._read_retained_receipt


read_coding_product_worker_receipt_records = CodingWorkerProductReceiptOwner._read_receipt_records


open_coding_selected_worker_receipt_owner = (
    CodingWorkerProductReceiptOwner._open_selected
)


open_coding_product_selected_worker_receipt_owner = (
    CodingWorkerProductReceiptOwner._open_product_selected
)


__all__ = [
    "CodingWorkerNativeClosureReadPort",
    "CodingWorkerProductReceiptOwner",
    "CodingWorkerReceiptError",
    "CodingWorkerReceiptRecordV1",
    "CodingWorkerSessionDiscoveryReadPort",
    "open_coding_product_selected_worker_receipt_owner",
    "open_coding_selected_worker_receipt_owner",
    "read_coding_product_worker_receipt_record",
    "read_coding_product_worker_receipt_records",
]
