"""Source-bound Windows Worker native provisioning cutover projection.

This typed base preserves old attempt identities and terminal observations.
It cannot commit a Product cutover, authorize cleanup, or delete old files.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product.worker.windows.history_preparation import (
    CodingWindowsWorkerHistoryPreparationV1,
)
from loushang.harness.package_product.worker.windows.history_sources import (
    CodingWindowsWorkerHistorySemanticReadV1 as CodingWindowsWorkerHistorySemanticReadV1,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities
from loushang.harness.worker.history._base_codec import bind_history_schema
from loushang.harness.worker.history._windows_provisioning_base import (
    _WindowsProvisioningBaseMethods,
    _WindowsProvisioningRetainedMethods,
)


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerNativeProvisioningRetainedAttemptV1(
    _WindowsProvisioningRetainedMethods
):
    pass


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerNativeProvisioningSemanticBaseV1(
    _WindowsProvisioningBaseMethods
):
    _preparation_type = CodingWindowsWorkerHistoryPreparationV1
    _retained_type = CodingWindowsWorkerNativeProvisioningRetainedAttemptV1

    retained_attempts: tuple[
        CodingWindowsWorkerNativeProvisioningRetainedAttemptV1, ...
    ]


__all__ = [
    "CodingWindowsWorkerNativeProvisioningRetainedAttemptV1",
    "CodingWindowsWorkerNativeProvisioningSemanticBaseV1",
]


_seen: set[int] = set()
for _value in (
    CodingWindowsWorkerNativeProvisioningRetainedAttemptV1,
    CodingWindowsWorkerNativeProvisioningSemanticBaseV1,
):
    _restore_identity(_value, __name__, "loushang.coding.package_product_worker_windows_provisioning_base", _seen)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_worker_provisioning_base"
)
