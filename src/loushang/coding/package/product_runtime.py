"""Coding Session selection over compatible and fenced Plugin storage owners."""

from __future__ import annotations

import json as json
import os as os
from dataclasses import dataclass
from functools import partial
from importlib.metadata import version as version
from pathlib import Path
from threading import Lock as Lock

from loushang.coding.session.manager import SessionManager
from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product._application_runtime import (
    FencedOrdinaryProductApplication,
    FencedProductApplicationSelection,
    OrdinaryProductSessionOwner,
    ProductWorkspaceWitness,
    _ProductWorkspaceOpening,
    bind_fenced_application_opening,
)
from loushang.harness.package_product._coding_backup_topology import (
    ensure_coding_product_backup_types as ensure_coding_product_backup_types,
)
from loushang.harness.package_product._coding_legacy_snapshot_member import (
    bind_coding_fresh_product_bootstrap,
)
from loushang.harness.package_product._coding_package_layout import (
    _workspace_scope_id as _workspace_scope_id,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_package_epoch_layout as resolve_coding_package_epoch_layout,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout as resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_posix_private_deletion_journal import (
    CodingArchPrivateDataDeletionJournal as CodingArchPrivateDataDeletionJournal,
)
from loushang.harness.package_product._coding_posix_private_sdk import (
    CodingArchPrivateDataBackupClientV1,
)
from loushang.harness.package_product._coding_product_state import (
    CodingPackageProductStateOwners as CodingPackageProductStateOwners,
)
from loushang.harness.package_product._coding_product_state import (
    open_coding_package_product_state as open_coding_package_product_state,
)
from loushang.harness.package_product._coding_product_state import (
    open_coding_package_repair_client as _open_repair_client,
)
from loushang.harness.package_product._coding_wheel_sources import (
    CODING_PACKAGE_PRODUCT_POLICY_REVISION as CODING_PACKAGE_PRODUCT_POLICY_REVISION,
)
from loushang.harness.package_product._coding_wheel_sources import (
    LEGACY_LOCAL_DATA_TRUST_CLASSES as LEGACY_LOCAL_DATA_TRUST_CLASSES,
)
from loushang.harness.package_product._coding_wheel_sources import (
    CodingExternalDataWheelCatalog as CodingExternalDataWheelCatalog,
)
from loushang.harness.package_product._coding_wheel_sources import (
    CodingExternalDependencyWheelCatalog as CodingExternalDependencyWheelCatalog,
)
from loushang.harness.package_product._coding_wheel_sources import (
    CodingExternalWorkerWheelCatalog as CodingExternalWorkerWheelCatalog,
)
from loushang.harness.package_product._coding_wheel_sources import (
    CodingLegacyLocalBindingCatalog as CodingLegacyLocalBindingCatalog,
)
from loushang.harness.package_product._coding_wheel_sources import (
    CodingWindowsExternalWorkerWheelCatalog as CodingWindowsExternalWorkerWheelCatalog,
)
from loushang.harness.package_product._coding_wheel_sources import (
    bind_coding_fenced_source_catalogs,
)
from loushang.harness.package_product._coding_windows_private_sdk import (
    CodingWindowsArchBackupCandidateClientV1,
)
from loushang.harness.package_product._plugin_bootstrap import (
    _PluginBootstrapPolicy,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    CodingApplicationWorkerProductRuntimeFactory as CodingApplicationWorkerProductRuntimeFactory,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    CodingSessionOwnedProductRuntimeFactory,
    PosixLocalWheelProductRuntimeFactory,  # noqa: F401 (constructor annotations)
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductRuntimeFactory,  # noqa: F401 (constructor annotations)
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductHostInputs as PosixLocalWheelProductHostInputs,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
)
from loushang.harness.transcript._coding_resume_attempt_v2 import (
    CodingResumeEffectOwnerV1,
)
from loushang.harness.worker.history._opt_in_store import (
    CodingWorkerOptInJournal as CodingWorkerOptInJournal,
)

from ..control.settings_store import (
    default_global_settings_path,
    default_project_settings_path,
    open_coding_workspace_settings,
)
from .builtin_wheel import _INSTALLED_WHEELS

CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH = 2

_SOURCE_CATALOGS = bind_coding_fenced_source_catalogs(_INSTALLED_WHEELS)

_CODING_BUILTIN_BOOTSTRAP_POLICY = _PluginBootstrapPolicy(
    product_id="coding",
    operation_id_prefix="coding-builtin-bootstrap:",
    enable_id_prefix="coding-builtin-bootstrap-enable:",
    error_prefix="Coding builtin Product bootstrap",
    plugin_ids=("coding.base", "coding.lsp.default", "coding.arch.default"),
)

_RESUME_EPOCH_DOMAIN = b"loushang.coding.resume-epoch/v1\0"


_CODING_SESSION_RUNTIME_ID_PREFIX = "coding-session:"


@dataclass(frozen=True, slots=True)
class CodingPosixLocalWheelProductRuntimeOwner(OrdinaryProductSessionOwner[SessionManager]):
    """Select the exact Coding Session for a fenced Product owner."""

    product_owner: (
        PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner
    )

    _product_id = "coding"
    _label = "Coding"
    _runtime_id_prefix = _CODING_SESSION_RUNTIME_ID_PREFIX
    _session_manager_type = SessionManager


@dataclass(frozen=True, slots=True)
class CodingFencedProductApplicationOwner(FencedOrdinaryProductApplication[SessionManager]):
    """Retain one B epoch owner for the lifetime of a Coding application."""

    epoch_runtime: (
        PackageProductPosixFencedRuntimeOwner | PackageProductWindowsFencedRuntimeOwner
    )
    runtime_owner: CodingPosixLocalWheelProductRuntimeOwner

    _label = "Coding"
    _runtime_id_prefix = _CODING_SESSION_RUNTIME_ID_PREFIX


class CodingFencedProductApplicationSelection(
    FencedProductApplicationSelection[SessionManager, SettingsManager]
):
    """Preserve existing storage; select B for fresh or already fenced workspaces."""

    _application_label = "Coding"
    _resume_epoch_domain = _RESUME_EPOCH_DOMAIN
    _session_manager_type = SessionManager
    _worker_factory = staticmethod(CodingApplicationWorkerProductRuntimeFactory)
    _session_owned_factory = staticmethod(CodingSessionOwnedProductRuntimeFactory)

    def resume_worker_effect_owner(self, workspace: Path) -> CodingResumeEffectOwnerV1:
        """Freeze the selected Product's original Worker C5 obligation."""

        return self._read_worker_resume_effect_owner(workspace, owner_type=CodingResumeEffectOwnerV1)

    def _workspace_opening(self) -> _ProductWorkspaceOpening[SessionManager, SettingsManager]:
        return partial(
            _FRESH_BOOTSTRAP.select_session_workspace,
            resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        )


@dataclass(frozen=True, slots=True)
class CodingProductWorkspaceWitnessV1(ProductWorkspaceWitness):
    """Pin the selected Coding Session workspace through its original factory."""

    _product_label = "Coding"


_APPLICATION_OPENING = bind_fenced_application_opening(
    source_catalogs=_SOURCE_CATALOGS,
    state_type=CodingPackageProductStateOwners,
    open_state=open_coding_package_product_state,
    bind_owner=CodingPosixLocalWheelProductRuntimeOwner,
    bind_application=CodingFencedProductApplicationOwner,
    workspace_scope=_workspace_scope_id,
    actor_id="product:coding",
    desired_policy_revision="coding-product-desired-policy:1",
)
open_coding_fenced_product_application_owner = _APPLICATION_OPENING.open_application

_FRESH_BOOTSTRAP = bind_coding_fresh_product_bootstrap(
    settings_paths=lambda workspace: (
        default_global_settings_path(), default_project_settings_path(workspace)
    ),
    policy=_CODING_BUILTIN_BOOTSTRAP_POLICY,
    runtime_protocol_epoch=CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
    source_catalogs=_SOURCE_CATALOGS,
    read_installed_version=lambda: version("loushang"),
    open_application=lambda *args, **kwargs: open_coding_fenced_product_application_owner(
        *args, **kwargs,
    ),
)
open_coding_package_repair_client = partial(
    _open_repair_client,
    installed_version=lambda: _FRESH_BOOTSTRAP.read_installed_version(),
    runtime_protocol_epoch=_FRESH_BOOTSTRAP.runtime_protocol_epoch,
    open_application=_FRESH_BOOTSTRAP.open_application,
)
open_coding_arch_private_data_backup_client = partial(
    CodingArchPrivateDataBackupClientV1.open_workspace,
    open_application=_FRESH_BOOTSTRAP.open_installed_application,
)
open_coding_windows_arch_backup_candidate_client = partial(
    CodingWindowsArchBackupCandidateClientV1.open_workspace,
    layout=None, runtime_version=None,
    runtime_protocol_epoch=_FRESH_BOOTSTRAP.runtime_protocol_epoch,
    installed_version=_FRESH_BOOTSTRAP.read_installed_version,
    source_catalogs=_FRESH_BOOTSTRAP.source_catalogs,
    open_application=_FRESH_BOOTSTRAP.open_application,
)
_SNAPSHOT_CUTOVER = _FRESH_BOOTSTRAP.cutover
_FRESH_INPUTS = _SNAPSHOT_CUTOVER.inputs
bind_disposable_coding_product_bootstrap = partial(
    _FRESH_BOOTSTRAP.bind_disposable_workspace,
    layout_for=resolve_coding_plugin_lifecycle_state_layout,
    open_settings=lambda workspace, global_path: open_coding_workspace_settings(
        workspace, global_settings_path=global_path,
    ),
)


__all__ = [
    "CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH",
    "CODING_PACKAGE_PRODUCT_POLICY_REVISION",
    "CodingFencedProductApplicationSelection",
    "CodingFencedProductApplicationOwner",
    "CodingSessionOwnedProductRuntimeFactory",
    "CodingProductWorkspaceWitnessV1",
    "CodingPackageProductStateOwners",
    "CodingPosixLocalWheelProductRuntimeOwner",
    "open_coding_fenced_product_application_owner",
    "open_coding_package_product_state",
]
