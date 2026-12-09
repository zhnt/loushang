"""Fenced management state and durable journal bindings for Coding."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from loushang.harness.package_product._application_runtime import (
    CodingPackageRepairError,
    CodingPackageRepairResultV1,
    FencedOrdinaryProductApplication,
    FencedPackageRepairClient,
    FencedProductManagementApplication,
    FencedProductStateOwners,
    open_fenced_product_management_state,
    open_fenced_product_worker_reader,
)
from loushang.harness.package_product._coding_backup_topology import (
    ensure_coding_product_backup_types,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_package_epoch_layout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_posix_private_archive import (
    CodingArchPrivateDataBackupReadSource,
)
from loushang.harness.package_product._coding_posix_private_deletion_journal import (
    CodingArchPrivateDataDeletionJournal,
)
from loushang.harness.package_product._coding_wheel_sources import (
    _PRODUCT_SOURCE_IDENTITY,
    CodingExternalDataWheelCatalog,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.history._opt_in_store import CodingWorkerOptInJournal

open_coding_product_worker_status_reader = partial(
    open_fenced_product_worker_reader,
    journal=CodingWorkerOptInJournal,
)


@dataclass(frozen=True, slots=True)
class CodingPackageProductStateOwners(
    FencedProductStateOwners[CodingWorkerOptInJournal, CodingArchPrivateDataDeletionJournal]
):
    """Bind Coding's native journals to the shared fenced Product state."""

    worker_opt_in: CodingWorkerOptInJournal
    private_data_deletion: CodingArchPrivateDataDeletionJournal


def open_coding_package_product_state(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: (
        PackageProductPosixFencedRuntimeOwner | PackageProductWindowsFencedRuntimeOwner
    ),
    *,
    before_recovery: Callable[[], None] | None = None,
    require_current_admission: Callable[[], None] | None = None,
) -> CodingPackageProductStateOwners:
    """Open durable Product owners only for this workspace's fenced Store."""

    return open_fenced_product_management_state(
        epoch_runtime,
        lifecycle,
        layout_type=CodingPluginLifecycleStateLayout,
        resolve_layout=resolve_coding_package_epoch_layout,
        worker_opt_in_journal=CodingWorkerOptInJournal,
        deletion_journal=CodingArchPrivateDataDeletionJournal,
        state_type=CodingPackageProductStateOwners,
        validate_topology=ensure_coding_product_backup_types,
        before_recovery=before_recovery,
        require_current_admission=require_current_admission,
        product_label="Coding",
    )


@dataclass(frozen=True, slots=True)
class CodingFencedProductManagementApplication(
    FencedProductManagementApplication[CodingPluginLifecycleStateLayout]
):
    """Own the installed Coding epoch used by Package and Plugin operations."""

    layout: CodingPluginLifecycleStateLayout
    workspace_guard: Callable[[], None] | None = None

    _data_sources = CodingExternalDataWheelCatalog
    _source_revision_prefix = f"{_PRODUCT_SOURCE_IDENTITY}-source:"
    _resolve_product_epoch = staticmethod(resolve_coding_package_epoch_layout)
    _open_product_state = staticmethod(open_coding_package_product_state)
    _bind_backup_retention = staticmethod(CodingArchPrivateDataBackupReadSource)


class CodingPackageRepairClientV1(
    FencedPackageRepairClient[CodingPluginLifecycleStateLayout, CodingPackageRepairResultV1],
):
    """Run exact repair against the original fenced workspace."""

    __slots__ = ()
    _max_source_bytes = 2 * 1024 * 1024
    _result_type = CodingPackageRepairResultV1
    _error_type = CodingPackageRepairError


def open_coding_package_repair_client(
    workspace: str | Path,
    *,
    runtime_version: str | None = None,
    installed_version: Callable[[], str],
    runtime_protocol_epoch: int,
    open_application: Callable[..., FencedOrdinaryProductApplication],
) -> CodingPackageRepairClientV1:
    return CodingPackageRepairClientV1.open_workspace(
        workspace,
        runtime_version=runtime_version,
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        installed_version=installed_version,
        runtime_protocol_epoch=runtime_protocol_epoch,
        open_application=open_application,
    )


_restore_identity(
    CodingPackageProductStateOwners, __name__, "loushang.coding.package_product_runtime", set()
)

_restore_identity(
    open_coding_package_product_state, __name__, "loushang.coding.package_product_runtime", set()
)
