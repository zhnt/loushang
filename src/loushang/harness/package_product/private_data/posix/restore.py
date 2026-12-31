"""Explicit offline restore of one retained Coding Arch Installation backup.

The restore owner requires Product removal and a completed deletion receipt.
It never replaces existing private data; a complete existing tree is an exact
replay. Backup expiry and public restore commands remain separate decisions.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._coding_package_layout import (
    prepare_coding_plugin_private_tree as _prepare_private_tree,
)
from loushang.harness.package_product.private_data.backup_records import (
    backup_parent as _backup_parent,  # noqa: F401 (legacy restore probe)
)
from loushang.harness.package_product.private_data.installation import _ROOTS as _ROOTS
from loushang.harness.package_product.private_data.installation import (
    coding_arch_installation_private_data_root as coding_arch_installation_private_data_root,
)
from loushang.harness.package_product.private_data.posix.archive import (
    _archive_codec as _archive_codec,
)
from loushang.harness.package_product.private_data.posix.archive import (
    _private_io as _private_io,
)
from loushang.harness.package_product.private_data.posix.deletion_journal import (
    CodingArchPrivateDataDeletionJournal as CodingArchPrivateDataDeletionJournal,
)
from loushang.harness.package_product.private_data.posix.owners import (
    PosixProductRestoreOwner,
)
from loushang.harness.package_product.private_data.snapshot import (
    _capture_target_snapshot as _capture_target_snapshot,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupReceiptV1,
    CodingArchPrivateDataRestoreConfirmationV1,
    CodingArchPrivateDataRestoreEventV1,
    CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataRestoreConfirmationJournal as CodingArchPrivateDataRestoreConfirmationJournal,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataRestoreJournal as CodingArchPrivateDataRestoreJournal,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataRestorePlanV1 as CodingArchPrivateDataRestorePlanV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataRestoreResultV1 as CodingArchPrivateDataRestoreResultV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    restore_id_for as restore_id_for,
)
from loushang.harness.plugin_management.ledger import PluginDesiredStateSnapshotV1
from loushang.harness.plugin_management.private_data_backup import (
    PosixPrivateDataRestore,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities

_RESTORE_STAGE_PREFIX = ".arch-restore-"
_RESTORE_STAGE_SUFFIX = ".staging"


_CodingArchiveRestore = PosixPrivateDataRestore[
    CodingArchPrivateDataTargetSnapshotV1,
    CodingArchPrivateDataBackupReceiptV1,
    CodingArchPrivateDataRestoreEventV1,
    CodingArchPrivateDataRestoreConfirmationV1,
]


def _archive_restore(
    layout: CodingPluginLifecycleStateLayout,
    state_root: Path,
    desired_snapshot: Callable[[], PluginDesiredStateSnapshotV1],
) -> _CodingArchiveRestore:
    return _ROOTS.open_posix_restore_archive(
        layout, state_root, desired_snapshot, io=_private_io, codec=_archive_codec,
        capture_target=_capture_target_snapshot,
        stage_prefix=_RESTORE_STAGE_PREFIX,
        stage_suffix=_RESTORE_STAGE_SUFFIX,
        deletion_journal=CodingArchPrivateDataDeletionJournal,
        restore_journal=CodingArchPrivateDataRestoreJournal,
        confirmation_journal=CodingArchPrivateDataRestoreConfirmationJournal,
        create_confirmation=CodingArchPrivateDataRestoreConfirmationV1.create,
        identity_for=restore_id_for,
    )


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataRestoreOwner(
    PosixProductRestoreOwner[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataBackupReceiptV1,
        CodingArchPrivateDataRestoreEventV1,
        CodingArchPrivateDataRestoreConfirmationV1,
        CodingArchPrivateDataRestorePlanV1,
        CodingArchPrivateDataRestoreResultV1,
    ]
):
    layout: CodingPluginLifecycleStateLayout
    product: PosixLocalWheelProductSessionOwner

    _roots = _ROOTS
    _plan_type = CodingArchPrivateDataRestorePlanV1
    _archive_for = staticmethod(_archive_restore)
    _prepare_tree = staticmethod(_prepare_private_tree)
    _result_factory = CodingArchPrivateDataRestoreResultV1


__all__ = [
    "CodingArchPrivateDataRestoreOwner",
    "CodingArchPrivateDataRestorePlanV1",
    "CodingArchPrivateDataRestoreResultV1",
]


_seen_exports: set[int] = set()
for _export in (
    _archive_restore,
    CodingArchPrivateDataRestoreOwner,
):
    _restore_identity(_export, __name__, "loushang.coding.package_private_data_restore", _seen_exports)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_posix_private_restore"
)
