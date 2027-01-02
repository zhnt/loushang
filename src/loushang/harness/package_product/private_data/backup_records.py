"""Platform-neutral identity and receipt for one Coding Arch backup."""

from __future__ import annotations

from pathlib import Path

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.private_data.installation import _ROOTS
from loushang.harness.plugin_management._arch_private_data_records import (
    _PLUGIN_ID as _PLUGIN_ID,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    _RECEIPT_PREFIX as _RECEIPT_PREFIX,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupReceiptV1 as CodingArchPrivateDataBackupReceiptV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    backup_id as backup_id,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    backup_manifest_codec as backup_manifest_codec,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


def backup_parent(
    layout: CodingPluginLifecycleStateLayout, key: PluginInstallationKeyV1
) -> Path:
    return _ROOTS.backup_parent(layout, key)


__all__ = [
    "CodingArchPrivateDataBackupReceiptV1",
    "backup_id",
    "backup_parent",
]


_restore_identity(backup_parent, __name__, "loushang.coding.package_private_data_backup_records", set())


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_private_backup_records"
)
