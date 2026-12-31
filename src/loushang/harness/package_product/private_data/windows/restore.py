"""Offline Windows candidate that restores one deleted Coding Arch private root.

The owner needs an exact preview plan. It leaves every incomplete stage in
place for review or exact retry and never replaces an existing root.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.private_data.installation import (
    coding_arch_installation_private_data_root as coding_arch_installation_private_data_root,
)
from loushang.harness.package_product.private_data.windows.owners import (
    WindowsProductRestoreOwner,
)
from loushang.harness.package_product.private_data.windows.restore_journal import (
    CodingWindowsArchPrivateDataRestoreJournal as CodingWindowsArchPrivateDataRestoreJournal,
)
from loushang.harness.package_product.private_data.windows.restore_journal import (
    CodingWindowsArchPrivateDataRestoreTransaction,
)
from loushang.harness.package_product.private_data.windows.restore_preview import (
    CodingWindowsArchPrivateDataRestorePreview,
)
from loushang.harness.package_product.private_data.windows.target import (
    _bind_arch_private_data_product as _bind_arch_private_data_product,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataRestoreConfirmationV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataRestorePlanV1 as CodingArchPrivateDataRestorePlanV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataRestoreResultV1 as CodingArchPrivateDataRestoreResultV1,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


@dataclass(frozen=True, slots=True)
class CodingWindowsArchPrivateDataRestoreOwner(
    WindowsProductRestoreOwner[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataRestorePlanV1,
        CodingArchPrivateDataRestoreConfirmationV1,
        CodingArchPrivateDataRestoreResultV1,
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: WindowsLocalWheelProductSessionOwner

    _bind_product = staticmethod(_bind_arch_private_data_product)
    _root_for = staticmethod(coding_arch_installation_private_data_root)
    _plan_type = CodingArchPrivateDataRestorePlanV1
    _journal_type = CodingWindowsArchPrivateDataRestoreJournal
    _transaction_type = CodingWindowsArchPrivateDataRestoreTransaction
    _preview_type = CodingWindowsArchPrivateDataRestorePreview
    _result_factory = CodingArchPrivateDataRestoreResultV1


__all__ = ["CodingWindowsArchPrivateDataRestoreOwner"]


_seen_exports: set[int] = set()
for _export in (
    CodingWindowsArchPrivateDataRestoreOwner,
):
    _restore_identity(_export, __name__, "loushang.coding.package_private_data_windows_restore_owner", _seen_exports)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_private_restore"
)
