"""Fenced management state and durable journal bindings for Coding."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Generic, NamedTuple, TypeVar

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    _workspace_scope_id,
    resolve_coding_package_epoch_layout,
)
from loushang.harness.package_product.application.admission import (
    fenced_source_catalog_roots,
)
from loushang.harness.package_product.application.bootstrap import (
    _PluginBootstrapPolicy,
)
from loushang.harness.package_product.application.management_state import (
    FencedProductStateOwners,
)
from loushang.harness.package_product.application.runtime import (
    CodingPackageRepairError,
    CodingPackageRepairResultV1,
    FencedOrdinaryProductApplication,
    FencedPackageRepairClient,
    FencedProductManagementApplication,
    _SessionManagerT,
    bind_fenced_application_opening,
    open_fenced_product_management_state,
    open_fenced_product_worker_reader,
)
from loushang.harness.package_product.application.wheel_sources import (
    _PRODUCT_SOURCE_IDENTITY,
    CodingExternalDataWheelCatalog,
)
from loushang.harness.package_product.private_data.coding_topology import (
    ensure_coding_product_backup_types,
)
from loushang.harness.package_product.private_data.posix.deletion_journal import (
    CodingArchPrivateDataDeletionJournal,
)
from loushang.harness.plugin_management.records import PluginPackageRevisionRefV1
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities
from loushang.harness.worker.history._opt_in_store import CodingWorkerOptInJournal

if TYPE_CHECKING:
    from loushang.harness.config.agent import SettingsManager
    from loushang.harness.package_product.application.bootstrap import (
        FreshProductBootstrap,
        _OpenWorkspaceSettings,
    )
    from loushang.harness.package_product.application.runtime import (
        FencedProductApplicationOpening,
        FencedProductSourceCatalogs,
        _ProductSessionOwner,
    )
    from loushang.harness.package_product.migration.coding.snapshot_member import (
        CodingPackagePreBCutover,
    )
    from loushang.harness.package_product.migration.runtime import _FencedRuntime
    from loushang.harness.package_product.private_data.posix.archive import (
        CodingArchPrivateDataBackupReadSource,
    )
    from loushang.harness.package_product.private_data.posix.sdk import (
        CodingArchPrivateDataBackupClientV1,
    )
    from loushang.harness.package_product.private_data.windows.sdk import (
        CodingWindowsArchBackupCandidateClientV1,
    )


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

    def admit_revision(revision: PluginPackageRevisionRefV1) -> None:
        roots = fenced_source_catalog_roots(
            epoch_runtime, scope_id=lifecycle.scope_id, read_only=True,
            no_namespace="Missing Coding source authority",
        )
        CodingExternalDataWheelCatalog.for_roots(roots, read_only=True).admit_revision(revision)

    return open_fenced_product_management_state(
        epoch_runtime,
        lifecycle,
        admit_revision=admit_revision if isinstance(epoch_runtime, PackageProductPosixFencedRuntimeOwner) else None,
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

    @staticmethod
    def _bind_backup_retention(
        layout: CodingPluginLifecycleStateLayout,
        runtime: PackageProductPosixFencedRuntimeOwner,
    ) -> CodingArchPrivateDataBackupReadSource:
        from loushang.harness.package_product.private_data.posix.archive import (
            CodingArchPrivateDataBackupReadSource,
        )

        return CodingArchPrivateDataBackupReadSource(layout, runtime)


class CodingPackageRepairClientV1(
    FencedPackageRepairClient[CodingPluginLifecycleStateLayout, CodingPackageRepairResultV1],
):
    """Run exact repair against the original fenced workspace."""

    __slots__ = ()
    _max_source_bytes = 2 * 1024 * 1024
    _result_type = CodingPackageRepairResultV1
    _error_type = CodingPackageRepairError


def _bind_coding_package_management_clients(
    bootstrap: FreshProductBootstrap,
) -> tuple[
    Callable[..., CodingPackageRepairClientV1],
    Callable[[str], CodingPackageRepairClientV1],
    Callable[..., CodingArchPrivateDataBackupClientV1],
    Callable[..., CodingWindowsArchBackupCandidateClientV1],
]:
    """Open repair and both backup routes under the same installed Product fence."""

    def open_coding_package_repair_client(
        workspace: str | Path, *, runtime_version: str | None = None,
    ) -> CodingPackageRepairClientV1:
        return CodingPackageRepairClientV1.open_workspace(
            workspace,
            runtime_version=runtime_version,
            resolve_layout=bootstrap.resolve_layout,
            installed_version=bootstrap.read_installed_version,
            runtime_protocol_epoch=bootstrap.runtime_protocol_epoch,
            open_application=bootstrap.open_application,
        )

    def open_installed_repair_client(workspace: str) -> CodingPackageRepairClientV1:
        # The standalone command reads the installed version before checking the workspace.
        return open_coding_package_repair_client(workspace, runtime_version=bootstrap.read_installed_version())

    # Session startup binds these routes on every platform. Load each
    # offline operator only when its client is actually requested.
    def backup(
        workspace: str | Path, *,
        open_application: Callable[..., FencedOrdinaryProductApplication] = bootstrap.open_installed_application,
        resolve_layout: Callable[[Path], CodingPluginLifecycleStateLayout] = bootstrap.resolve_layout,
    ) -> CodingArchPrivateDataBackupClientV1:
        from loushang.harness.package_product.private_data.posix.sdk import (
            CodingArchPrivateDataBackupClientV1,
        )

        return CodingArchPrivateDataBackupClientV1.open_workspace(
            workspace, open_application=open_application, resolve_layout=resolve_layout,
        )

    def windows_backup(
        workspace: str | Path, *,
        layout: CodingPluginLifecycleStateLayout | None = None,
        runtime_version: str | None = None,
        runtime_protocol_epoch: int = bootstrap.runtime_protocol_epoch,
        installed_version: Callable[[], str] = bootstrap.read_installed_version,
        resolve_layout: Callable[[Path], CodingPluginLifecycleStateLayout] = bootstrap.resolve_layout,
        source_catalogs: FencedProductSourceCatalogs = bootstrap.source_catalogs,
        open_application: Callable[..., FencedOrdinaryProductApplication] = bootstrap.open_application,
    ) -> CodingWindowsArchBackupCandidateClientV1:
        from loushang.harness.package_product.private_data.windows.sdk import (
            CodingWindowsArchBackupCandidateClientV1,
        )

        return CodingWindowsArchBackupCandidateClientV1.open_workspace(
            workspace, layout=layout, runtime_version=runtime_version,
            runtime_protocol_epoch=runtime_protocol_epoch,
            installed_version=installed_version, resolve_layout=resolve_layout,
            source_catalogs=source_catalogs, open_application=open_application,
        )

    return open_coding_package_repair_client, open_installed_repair_client, backup, windows_backup


_RuntimeOwnerT = TypeVar("_RuntimeOwnerT")
_ApplicationOwnerT = TypeVar("_ApplicationOwnerT", bound=FencedOrdinaryProductApplication)


class _CodingPackageEntrypoints(NamedTuple, Generic[_SessionManagerT, _RuntimeOwnerT, _ApplicationOwnerT]):
    opening: FencedProductApplicationOpening[
        CodingPluginLifecycleStateLayout, CodingPackageProductStateOwners,
        _RuntimeOwnerT, _ApplicationOwnerT,
    ]
    bootstrap: FreshProductBootstrap[CodingPluginLifecycleStateLayout, CodingPackagePreBCutover, _SessionManagerT]
    repair: Callable[..., CodingPackageRepairClientV1]
    installed_repair: Callable[[str], CodingPackageRepairClientV1]
    posix_backup: Callable[..., CodingArchPrivateDataBackupClientV1]
    windows_backup: Callable[..., CodingWindowsArchBackupCandidateClientV1]
    disposable: Callable[..., tuple[SettingsManager, Callable[[], None]]]


_CODING_BUILTIN_BOOTSTRAP_POLICY = _PluginBootstrapPolicy(
    product_id="coding",
    operation_id_prefix="coding-builtin-bootstrap:",
    enable_id_prefix="coding-builtin-bootstrap-enable:",
    error_prefix="Coding builtin Product bootstrap",
    plugin_ids=("coding.base", "coding.lsp.default", "coding.arch.default"),
)

def bind_coding_package_entrypoints(
    *,
    source_catalogs: FencedProductSourceCatalogs,
    bind_owner: Callable[[_ProductSessionOwner], _RuntimeOwnerT],
    bind_application: Callable[[_FencedRuntime, _RuntimeOwnerT], _ApplicationOwnerT],
    settings_paths: Callable[[Path], tuple[Path, Path]],
    open_settings: _OpenWorkspaceSettings,
    runtime_protocol_epoch: int,
    read_installed_version: Callable[[], str],
) -> _CodingPackageEntrypoints[_SessionManagerT, _RuntimeOwnerT, _ApplicationOwnerT]:
    """Bind startup, installed maintenance and authoring to one Package fence."""
    from loushang.harness.package_product.migration.coding.snapshot_member import (
        bind_coding_fresh_product_bootstrap,
    )

    opening = bind_fenced_application_opening(
        source_catalogs=source_catalogs,
        state_type=CodingPackageProductStateOwners,
        open_state=open_coding_package_product_state,
        bind_owner=bind_owner,
        bind_application=bind_application,
        workspace_scope=_workspace_scope_id,
        actor_id="product:coding",
        desired_policy_revision="coding-product-desired-policy:1",
    )
    bootstrap: FreshProductBootstrap[
        CodingPluginLifecycleStateLayout, CodingPackagePreBCutover, _SessionManagerT
    ] = bind_coding_fresh_product_bootstrap(
        settings_paths=settings_paths, open_settings=open_settings, policy=_CODING_BUILTIN_BOOTSTRAP_POLICY,
        runtime_protocol_epoch=runtime_protocol_epoch, source_catalogs=source_catalogs,
        read_installed_version=read_installed_version, open_application=opening.open_application,
    )
    return _CodingPackageEntrypoints(
        opening, bootstrap, *_bind_coding_package_management_clients(bootstrap),
        bootstrap.bind_disposable_workspace,
    )


_restore_identity(
    CodingPackageProductStateOwners, __name__, "loushang.coding.package_product_runtime", set()
)

_restore_identity(
    open_coding_package_product_state, __name__, "loushang.coding.package_product_runtime", set()
)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_product_state"
)
