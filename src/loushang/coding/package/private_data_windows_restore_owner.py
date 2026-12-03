"""Offline Windows candidate that restores one deleted Coding Arch private root.

The owner needs an exact preview plan. It leaves every incomplete stage in
place for review or exact retry and never replaces an existing root.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._private_data_custody import (
    WindowsProductRestoreOwner,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)

from .installation_private_data import coding_arch_installation_private_data_root
from .private_data_restore_confirmation import (
    CodingArchPrivateDataRestoreConfirmationV1,
)
from .private_data_restore_records import (
    CodingArchPrivateDataRestorePlanV1,
    CodingArchPrivateDataRestoreResultV1,
)
from .private_data_windows_preview import _bind_arch_private_data_product
from .private_data_windows_restore_journal import (
    CodingWindowsArchPrivateDataRestoreJournal,
    CodingWindowsArchPrivateDataRestoreTransaction,
)
from .private_data_windows_restore_preview import (
    CodingWindowsArchPrivateDataRestorePreview,
)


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
