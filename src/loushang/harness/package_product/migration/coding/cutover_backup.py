"""Read-only status of the real pre-B workspace snapshot owner."""

from __future__ import annotations

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_package_epoch_layout,
)
from loushang.harness.package_product.migration.runtime import (
    LegacyCutoverBackupReason as CodingCutoverBackupReason,
)
from loushang.harness.package_product.migration.runtime import (
    LegacyCutoverBackupStatus as CodingCutoverBackupStatus,
)
from loushang.harness.package_product.migration.runtime import (
    _LegacyCutoverBackupFacts,
    inspect_legacy_cutover_backup,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


@compatibility_record
class CodingPackageCutoverBackupStatusV1(_LegacyCutoverBackupFacts):
    _backup_label = "Coding"

    status: CodingCutoverBackupStatus
    reason: CodingCutoverBackupReason


def inspect_coding_package_cutover_backup(
    lifecycle: CodingPluginLifecycleStateLayout,
) -> CodingPackageCutoverBackupStatusV1:
    """Correlate the current B fence with a verified backup-owner snapshot."""

    if not isinstance(lifecycle, CodingPluginLifecycleStateLayout):
        raise TypeError("Coding Package lifecycle layout is required")
    return inspect_legacy_cutover_backup(
        resolve_coding_package_epoch_layout(lifecycle),
        status_factory=CodingPackageCutoverBackupStatusV1,
        product_label="Coding",
    )


__all__ = [
    "CodingPackageCutoverBackupStatusV1",
    "inspect_coding_package_cutover_backup",
]


_seen_exports: set[int] = set()
for _export in (
    CodingPackageCutoverBackupStatusV1,
    inspect_coding_package_cutover_backup,
):
    _restore_identity(_export, __name__, "loushang.coding.package_cutover_backup", _seen_exports)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_cutover_backup"
)
