"""Fenced management state and durable journal bindings for Coding."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from loushang.harness.package_product._application_runtime import (
    FencedProductStateOwners,
    _ValidateProductTopology,
    open_fenced_product_management_state,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_package_epoch_layout,
)
from loushang.harness.package_product._coding_posix_private_deletion_journal import (
    CodingArchPrivateDataDeletionJournal,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.history._opt_in_store import CodingWorkerOptInJournal


@dataclass(frozen=True, slots=True)
class CodingPackageProductStateOwners(
    FencedProductStateOwners[CodingWorkerOptInJournal, CodingArchPrivateDataDeletionJournal]
):
    """Bind Coding's native journals to the shared fenced Product state."""

    worker_opt_in: CodingWorkerOptInJournal
    private_data_deletion: CodingArchPrivateDataDeletionJournal


def open_coding_package_management_state(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: (
        PackageProductPosixFencedRuntimeOwner | PackageProductWindowsFencedRuntimeOwner
    ),
    *,
    validate_topology: _ValidateProductTopology,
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
        validate_topology=validate_topology,
        before_recovery=before_recovery,
        require_current_admission=require_current_admission,
        product_label="Coding",
    )


_restore_identity(
    CodingPackageProductStateOwners, __name__, "loushang.coding.package_product_runtime", set()
)
