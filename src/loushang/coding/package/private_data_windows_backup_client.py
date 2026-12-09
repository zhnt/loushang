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

from loushang.harness.package_product._coding_backup_topology import (
    _TOPOLOGY as _TOPOLOGY,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    coding_fenced_product_exists,
)
from loushang.harness.package_product._coding_package_layout import (
    _workspace_scope_id as _workspace_scope_id,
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
    _source_catalogs = _SOURCE_CATALOGS
    _fenced_product_exists = staticmethod(lambda layout: coding_fenced_product_exists(layout))
    _open_application = staticmethod(
        lambda layout, **options: open_coding_fenced_product_application_owner(layout, **options)
    )


def open_coding_windows_arch_backup_candidate_client(
    workspace: str | Path,
    *,
    layout: CodingPluginLifecycleStateLayout | None = None,
    runtime_version: str | None = None,
    runtime_protocol_epoch: int = CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
) -> CodingWindowsArchBackupCandidateClientV1:
    return CodingWindowsArchBackupCandidateClientV1._bind_candidate_workspace(
        workspace, layout=layout, runtime_version=runtime_version,
        runtime_protocol_epoch=runtime_protocol_epoch, installed_version=lambda: version("loushang"),
    )


__all__ = [
    "CodingWindowsArchBackupCandidateClientV1",
    "open_coding_windows_arch_backup_candidate_client",
]
