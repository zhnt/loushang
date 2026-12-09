"""Bind the POSIX Arch private-data SDK to the Package owners."""

from pathlib import Path
from typing import TYPE_CHECKING, Self

from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupExpiryReceiptV1,
    CodingArchPrivateDataBackupReceiptV1,
    CodingArchPrivateDataRestoreConfirmationV1,
    CodingArchPrivateDataRestorePlanV1,
    CodingArchPrivateDataRestoreResultV1,
)

from ._application_runtime import open_workspace_product_client
from ._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    matches_coding_workspace_layout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from ._coding_posix_private_archive import (
    CodingArchPrivateDataBackupOwner,
    CodingArchPrivateDataBackupReadSource,
)
from ._coding_posix_private_expiry import CodingArchPrivateDataBackupExpiryOwner
from ._coding_posix_private_read import CodingArchPrivateDataReadOwner
from ._coding_posix_private_restore import CodingArchPrivateDataRestoreOwner
from ._coding_private_installation import coding_arch_workspace_installation_key
from ._private_data_custody import PosixPrivateDataSdkOperations


class PosixArchPrivateDataSdkOperations(
    PosixPrivateDataSdkOperations[
        CodingPluginLifecycleStateLayout,
        CodingArchPrivateDataBackupReceiptV1,
        CodingArchPrivateDataRestorePlanV1,
        CodingArchPrivateDataRestoreConfirmationV1,
        CodingArchPrivateDataRestoreResultV1,
        CodingArchPrivateDataBackupExpiryPlanV1,
        CodingArchPrivateDataBackupExpiryConfirmationV1,
        CodingArchPrivateDataBackupExpiryReceiptV1,
    ],
):
    __slots__ = ()

    if TYPE_CHECKING:
        def __init__(
            self, workspace: Path, layout: CodingPluginLifecycleStateLayout,
            workspace_identity: tuple[int, int],
        ) -> None: ...

    _backup_owner = CodingArchPrivateDataBackupOwner
    _installation_label = "Coding Arch"
    _backup_read_source = CodingArchPrivateDataBackupReadSource
    _restore_plan_type = CodingArchPrivateDataRestorePlanV1
    _restore_owner = CodingArchPrivateDataRestoreOwner
    _expiry_plan_type = CodingArchPrivateDataBackupExpiryPlanV1
    _expiry_owner = CodingArchPrivateDataBackupExpiryOwner
    _installation_key_for_scope = staticmethod(coding_arch_workspace_installation_key)
    _matches_layout = staticmethod(matches_coding_workspace_layout)
    _open_reader = staticmethod(lambda **options: CodingArchPrivateDataReadOwner.open(**options))

    @classmethod
    def _bind_backup_workspace(cls, workspace: str | Path) -> Self:
        """Pin the original POSIX workspace for the offline Arch operations."""
        return open_workspace_product_client(
            workspace,
            resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
            make_client=cls,
            unavailable=lambda: ValueError("Coding Arch backup workspace is unavailable"),
        )
