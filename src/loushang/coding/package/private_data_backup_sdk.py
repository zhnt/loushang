"""Offline Coding management client for one Arch Installation backup.

This client reopens the fenced Product and uses the same backup owner as the
operator CLI. Its methods require runtime quiescence; an active Session cannot
use it as an RPC command.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.coding.package.product_runtime import _open_installed_product
from loushang.harness.package_product._application_runtime import (
    open_workspace_product_client,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    coding_fenced_product_exists,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_posix_private_archive import (
    CodingArchPrivateDataBackupOwner,
)
from loushang.harness.package_product._coding_posix_private_sdk import (
    PosixArchPrivateDataSdkOperations,
)

_EXPIRY_POLICY_REVISION = "coding-arch-backup-expiry-sdk:1"


class CodingArchPrivateDataBackupSdkError(RuntimeError):
    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupClientV1(PosixArchPrivateDataSdkOperations):
    layout: CodingPluginLifecycleStateLayout

    _expiry_policy_revision = _EXPIRY_POLICY_REVISION
    _backup_owner = CodingArchPrivateDataBackupOwner
    _fenced_product_exists = staticmethod(lambda layout: coding_fenced_product_exists(layout))
    _open_application = staticmethod(
        lambda layout, **options: _open_installed_product(layout, **options)
    )

    @staticmethod
    def _workspace_change_error() -> CodingArchPrivateDataBackupSdkError:
        return CodingArchPrivateDataBackupSdkError("Coding Arch backup workspace changed", code="coding_arch_backup_workspace_changed")


def open_coding_arch_private_data_backup_client(
    workspace: str | Path,
) -> CodingArchPrivateDataBackupClientV1:
    return open_workspace_product_client(
        workspace,
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        make_client=CodingArchPrivateDataBackupClientV1,
        unavailable=lambda: ValueError("Coding Arch backup workspace is unavailable"),
    )


__all__ = [
    "CodingArchPrivateDataBackupClientV1",
    "CodingArchPrivateDataBackupSdkError",
    "open_coding_arch_private_data_backup_client",
]
