"""Explicit, offline Windows candidate client for Coding Arch private data.

This entry point does not select the ordinary Windows management route. It
reopens the fenced Product for each operation. Deletion requires a separately
recorded confirmation; restore requires the exact preview plan. All writes
remain candidates until native Windows proof is accepted.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

from loushang.harness.package_product._application_runtime import (
    open_workspace_product_client,
)
from loushang.harness.package_product._coding_backup_topology import (
    _TOPOLOGY,
    _require_arch_backup_kind,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    _workspace_scope_id,
    coding_fenced_product_exists,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_windows_private_archive import (
    CodingWindowsArchPrivateDataBackupOwner,
)
from loushang.harness.package_product._coding_windows_private_sdk import (
    WindowsArchPrivateDataSdkOperations,
)

from .product_runtime import (
    _SOURCE_CATALOGS,
    CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
    open_coding_fenced_product_application_owner,
)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchBackupCandidateClientV1(WindowsArchPrivateDataSdkOperations):
    layout: CodingPluginLifecycleStateLayout
    runtime_version: str
    runtime_protocol_epoch: int
    _backup_owner = CodingWindowsArchPrivateDataBackupOwner
    _workspace_scope = staticmethod(_workspace_scope_id)
    _source_catalogs = _SOURCE_CATALOGS
    _backup_topology = _TOPOLOGY
    _require_backup_kind = staticmethod(_require_arch_backup_kind)
    _fenced_product_exists = staticmethod(lambda layout: coding_fenced_product_exists(layout))
    _open_application = staticmethod(
        lambda layout, **options: open_coding_fenced_product_application_owner(layout, **options)
    )

    @staticmethod
    def _workspace_change_error() -> ValueError:
        return ValueError("Windows Coding Arch backup workspace changed")


def open_coding_windows_arch_backup_candidate_client(
    workspace: str | Path,
    *,
    layout: CodingPluginLifecycleStateLayout | None = None,
    runtime_version: str | None = None,
    runtime_protocol_epoch: int = CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
) -> CodingWindowsArchBackupCandidateClientV1:
    return open_workspace_product_client(
        workspace, layout=layout,
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        make_client=lambda root, resolved_layout, identity: CodingWindowsArchBackupCandidateClientV1(
            root, resolved_layout, identity, runtime_version or version("loushang"), runtime_protocol_epoch,
        ),
        unavailable=lambda: ValueError("Windows Coding Arch backup workspace is unavailable"),
    )


__all__ = [
    "CodingWindowsArchBackupCandidateClientV1",
    "open_coding_windows_arch_backup_candidate_client",
]
