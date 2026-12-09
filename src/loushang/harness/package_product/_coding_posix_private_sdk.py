"""Bind the POSIX Arch private-data SDK to the Package owners."""

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Self

from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupExpiryReceiptV1,
    CodingArchPrivateDataBackupReceiptV1,
    CodingArchPrivateDataRestoreConfirmationV1,
    CodingArchPrivateDataRestorePlanV1,
    CodingArchPrivateDataRestoreResultV1,
)

from ._application_runtime import (
    FencedOrdinaryProductApplication,
    open_workspace_product_client,
)
from ._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    coding_fenced_product_exists,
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


class CodingArchPrivateDataBackupSdkError(RuntimeError):
    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupClientV1(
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
    layout: CodingPluginLifecycleStateLayout
    _application_opener: Callable[..., FencedOrdinaryProductApplication] = field(kw_only=True, repr=False, compare=False)
    _expiry_policy_revision = "coding-arch-backup-expiry-sdk:1"
    _fenced_product_exists = staticmethod(lambda layout: coding_fenced_product_exists(layout))

    @staticmethod
    def _workspace_change_error() -> CodingArchPrivateDataBackupSdkError:
        return CodingArchPrivateDataBackupSdkError(
            "Coding Arch backup workspace changed", code="coding_arch_backup_workspace_changed",
        )

    def _open_application(self, layout: CodingPluginLifecycleStateLayout, *, workspace: Path) -> FencedOrdinaryProductApplication:
        return self._application_opener(layout, workspace=workspace)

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
    def open_workspace(
        cls, workspace: str | Path, *,
        open_application: Callable[..., FencedOrdinaryProductApplication],
    ) -> Self:
        """Pin the original POSIX workspace for the offline Arch operations."""
        return open_workspace_product_client(
            workspace,
            resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
            make_client=lambda root, layout, identity: cls(
                root, layout, identity, _application_opener=open_application,
            ),
            unavailable=lambda: ValueError("Coding Arch backup workspace is unavailable"),
        )
