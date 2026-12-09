"""Fenced management state and durable journal bindings for Coding."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

from loushang.harness.package_product._application_runtime import (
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


_restore_identity(
    CodingPackageProductStateOwners, __name__, "loushang.coding.package_product_runtime", set()
)

_restore_identity(
    open_coding_package_product_state, __name__, "loushang.coding.package_product_runtime", set()
)
