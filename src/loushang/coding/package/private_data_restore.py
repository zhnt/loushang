"""Explicit offline restore of one retained Coding Arch Installation backup.

The restore owner requires Product removal and a completed deletion receipt.
It never replaces existing private data; a complete existing tree is an exact
replay. Backup expiry and public restore commands remain separate decisions.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycleStateLayout,
)
from loushang.coding.plugin_manager.lifecycle import (
    prepare_coding_plugin_private_tree as _prepare_private_tree,
)
from loushang.harness.package_product._private_data_custody import (
    PosixProductRestoreOwner,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.plugin_management.ledger import PluginDesiredStateSnapshotV1
from loushang.harness.plugin_management.private_data_backup import (
    PosixPrivateDataRestore,
)

from .installation_private_data import _ROOTS
from .installation_private_data import (
    coding_arch_installation_private_data_root as coding_arch_installation_private_data_root,
)
from .private_data_backup import (
    CodingArchPrivateDataBackupReceiptV1,
    _private_io,
)
from .private_data_backup import (
    _archive_codec as _archive_codec,
)
from .private_data_backup import (
    _backup_parent as _backup_parent,
)
from .private_data_deletion_journal import (
    CodingArchPrivateDataDeletionJournal as CodingArchPrivateDataDeletionJournal,
)
from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1
from .private_data_deletion_preview import (
    _capture_target_snapshot as _capture_target_snapshot,
)
from .private_data_restore_confirmation import (
    CodingArchPrivateDataRestoreConfirmationJournal as CodingArchPrivateDataRestoreConfirmationJournal,
)
from .private_data_restore_confirmation import (
    CodingArchPrivateDataRestoreConfirmationV1,
)
from .private_data_restore_journal import (
    CodingArchPrivateDataRestoreEventV1,
)
from .private_data_restore_journal import (
    CodingArchPrivateDataRestoreJournal as CodingArchPrivateDataRestoreJournal,
)
from .private_data_restore_journal import (
    restore_id_for as restore_id_for,
)
from .private_data_restore_records import (
    CodingArchPrivateDataRestorePlanV1,
    CodingArchPrivateDataRestoreResultV1,
)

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
    return PosixPrivateDataRestore(
        private_base=layout.private_data_base,
        io=_private_io,
        codec=_archive_codec,
        backup_parent=partial(_backup_parent, layout),
        capture_target=partial(
            _capture_target_snapshot, private_base=layout.private_data_base
        ),
        stage_prefix=_RESTORE_STAGE_PREFIX,
        stage_suffix=_RESTORE_STAGE_SUFFIX,
        desired_snapshot=desired_snapshot,
        deletion_journal=lambda: CodingArchPrivateDataDeletionJournal(state_root),
        restore_journal=lambda: CodingArchPrivateDataRestoreJournal(state_root),
        confirmation_journal=lambda: CodingArchPrivateDataRestoreConfirmationJournal(
            state_root
        ),
        create_confirmation=CodingArchPrivateDataRestoreConfirmationV1.create,
        identity_for=restore_id_for,
        resolve_target=partial(coding_arch_installation_private_data_root, layout),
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


_preview_restore = partial(_ROOTS.preview_posix_restore, create_plan=CodingArchPrivateDataRestorePlanV1)


__all__ = [
    "CodingArchPrivateDataRestoreOwner",
    "CodingArchPrivateDataRestorePlanV1",
    "CodingArchPrivateDataRestoreResultV1",
]
