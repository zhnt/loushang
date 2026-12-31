"""Product-bound Windows confirmation candidate for exact Arch data deletion.

Each acceptance is an immutable native private receipt. This owner issues no
deletion receipt and grants no filesystem deletion authority by itself.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.private_data.deletion_records import (
    _OWNER_ID as _OWNER_ID,
)
from loushang.harness.package_product.private_data.windows.owners import (
    WindowsProductDeletionConfirmation,
)
from loushang.harness.package_product.private_data.windows.target import (
    _ARCH_TARGET_ACCESS as _ARCH_TARGET_ACCESS,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    _MAX_RECEIPT_BYTES as _MAX_RECEIPT_BYTES,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    _receipt_io as _receipt_io,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataConfirmationOwner(
    WindowsProductDeletionConfirmation[
        CodingPluginLifecycleStateLayout, CodingArchPrivateDataTargetSnapshotV1
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner
    _confirmation_label = "Windows Coding Arch"
    _confirmation_owner_id = _OWNER_ID
    _confirmation_domain = b"loushang.coding-arch-windows-private-data-confirmation/v1\0"
    _write_max_bytes = _MAX_RECEIPT_BYTES
    _confirmation_io = _receipt_io
    _targets = _ARCH_TARGET_ACCESS


__all__ = ["CodingWindowsArchPrivateDataConfirmationOwner"]


_seen_exports: set[int] = set()
for _export in (
    CodingWindowsArchPrivateDataConfirmationOwner,
):
    _restore_identity(_export, __name__, "loushang.coding.package_private_data_windows_confirmation", _seen_exports)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_private_confirmation"
)
