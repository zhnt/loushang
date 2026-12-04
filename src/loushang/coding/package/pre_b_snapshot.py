"""Bind the Coding compatibility records and policies for pre-B cutover."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from loushang.coding.package import product_runtime as _product_runtime
from loushang.coding.package.epoch_layout import (
    CodingPackageEpochLayoutV1,
    resolve_coding_package_epoch_layout,
)
from loushang.coding.package.epoch_layout import (
    resolve_coding_lifecycle_pre_b_members as resolve_coding_lifecycle_pre_b_members,
)
from loushang.coding.package.epoch_layout import (
    resolve_coding_package_pre_b_store_members as resolve_coding_package_pre_b_store_members,
)
from loushang.coding.package.legacy_classification import (
    CodingLegacyWorkspaceClassificationV1,
    _bind_legacy_workspace_classification,
)
from loushang.coding.package.legacy_classification import (
    classify_coding_legacy_workspace as classify_coding_legacy_workspace,
)
from loushang.coding.package.product_runtime import (
    _CODING_BUILTIN_BOOTSTRAP_POLICY,
    _FRESH_INPUTS,
    CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
)
from loushang.coding.package.source_snapshot import (
    hold_coding_pre_b_source_configuration as hold_coding_pre_b_source_configuration,
)
from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product._legacy_runtime import (
    LegacyProductSnapshotCutover,
)
from loushang.harness.package_product._plugin_bootstrap import FreshProductBootstrap
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)
from loushang.harness.resources.packages.product_pre_b_snapshot import (
    PackagePosixEpochCutoverResultV1,
    PackageProductPosixCutoverAttemptV1,
    PackageProductPreBSnapshotOwner,
)
from loushang.harness.resources.packages.product_windows_pre_b_snapshot import (
    PackageProductWindowsCutoverAttemptV1,
    PackageProductWindowsPreBSnapshotOwner,
)


@dataclass(frozen=True, slots=True)
class CodingPreBSnapshotPreparation:
    """Keep the private Source projection alive until native cutover returns."""

    owner: PackageProductPreBSnapshotOwner | PackageProductWindowsPreBSnapshotOwner
    source_configuration_root: Path
    legacy_classification: CodingLegacyWorkspaceClassificationV1


@dataclass(frozen=True, slots=True)
class CodingPackagePreBCutover:
    attempt: PackageProductPosixCutoverAttemptV1 | PackageProductWindowsCutoverAttemptV1
    snapshots: PackageProductPreBSnapshotOwner | PackageProductWindowsPreBSnapshotOwner


CodingCutoverSnapshotAdmission = Callable[
    [CodingPreBSnapshotPreparation, PackageEpochCutoverSnapshotReceiptV1], None
]


_SNAPSHOT_CUTOVER = LegacyProductSnapshotCutover(
    inputs=_FRESH_INPUTS,
    resolve_epoch=resolve_coding_package_epoch_layout,
    observe_store=resolve_coding_package_pre_b_store_members,
    observe_lifecycle=resolve_coding_lifecycle_pre_b_members,
    bind_classification=_bind_legacy_workspace_classification,
    bind_preparation=CodingPreBSnapshotPreparation,
    bind_result=CodingPackagePreBCutover,
    projection_prefix="coding-pre-b-projection-",
    pointer_prefix="coding-pre-b-legacy-pointer-",
)

def prepare_coding_package_cutover_roots(
    lifecycle: CodingPluginLifecycleStateLayout,
) -> CodingPackageEpochLayoutV1:
    """Prepare only missing private roots for an offline first B cutover."""
    return _SNAPSHOT_CUTOVER.prepare_roots(lifecycle)


def prepare_and_cutover_coding_package_store_from_legacy(
    lifecycle: CodingPluginLifecycleStateLayout,
    settings_manager: SettingsManager,
    *,
    namespace_id: str,
    minimum_runtime_version: str,
    minimum_runtime_protocol_epoch: int,
    snapshot_admission: CodingCutoverSnapshotAdmission | None = None,
    fresh_only: bool = False,
) -> CodingPackagePreBCutover:
    """Run one offline B cutover from an empty or existing Coding workspace."""
    return _SNAPSHOT_CUTOVER.prepare_and_commit(
        lifecycle, settings_manager, namespace_id=namespace_id,
        minimum_runtime_version=minimum_runtime_version,
        minimum_runtime_protocol_epoch=minimum_runtime_protocol_epoch,
        snapshot_admission=snapshot_admission, fresh_only=fresh_only,
    )


def cutover_and_bootstrap_coding_package_product(
    lifecycle: CodingPluginLifecycleStateLayout,
    settings_manager: SettingsManager,
    *,
    workspace: Path,
    namespace_id: str,
    runtime_version: str,
    runtime_protocol_epoch: int,
    windows_candidate: bool = False,
    require_current_admission: Callable[[], None] | None = None,
) -> CodingPackagePreBCutover:
    """Offline first B cutover of a fresh workspace, then install builtins.

    A failed Product bootstrap leaves the durable B fence in force. The caller
    may retry bootstrap, but may not resume a pre-fence writer against it.
    Windows uses an explicit candidate flag until native Product evidence
    admits the ordinary Session route.
    """

    return _FRESH_BOOTSTRAP.first_cutover(
        lifecycle, settings_manager, workspace=workspace, namespace_id=namespace_id,
        runtime_version=runtime_version, runtime_protocol_epoch=runtime_protocol_epoch,
        windows_candidate=windows_candidate, require_current_admission=require_current_admission,
    )


def reopen_coding_package_cutover(
    lifecycle: CodingPluginLifecycleStateLayout,
    *,
    read_only: bool = False,
    expected_namespace: str | None = None,
) -> PackagePosixEpochCutoverResultV1:
    """Reopen the current B root without reading legacy Coding Source state."""
    return _SNAPSHOT_CUTOVER.reopen(
        lifecycle, read_only=read_only, expected_namespace=expected_namespace,
    )


def cutover_coding_package_store_from_legacy(
    lifecycle: CodingPluginLifecycleStateLayout,
    settings_manager: SettingsManager,
    *,
    projection_parent: Path,
    namespace_id: str,
    minimum_runtime_version: str,
    minimum_runtime_protocol_epoch: int,
    snapshot_admission: CodingCutoverSnapshotAdmission | None = None,
) -> CodingPackagePreBCutover:
    """Hold real Coding Source state until Product finishes the first B fence."""
    return _SNAPSHOT_CUTOVER.commit(
        lifecycle, settings_manager, projection_parent=projection_parent, namespace_id=namespace_id,
        minimum_runtime_version=minimum_runtime_version,
        minimum_runtime_protocol_epoch=minimum_runtime_protocol_epoch,
        snapshot_admission=snapshot_admission,
    )


def hold_coding_pre_b_snapshot_owner(
    lifecycle: CodingPluginLifecycleStateLayout,
    settings_manager: SettingsManager,
    *,
    projection_parent: Path,
) -> AbstractContextManager[CodingPreBSnapshotPreparation]:
    """Pin real settings and map every deployed Coding pre-B state member."""
    return _SNAPSHOT_CUTOVER.hold_snapshot(
        lifecycle, settings_manager, projection_parent=projection_parent,
    )


_FRESH_BOOTSTRAP = FreshProductBootstrap(
    label="Coding",
    policy=_CODING_BUILTIN_BOOTSTRAP_POLICY,
    runtime_protocol_epoch=CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
    cutover=_SNAPSHOT_CUTOVER,
    resolve_workspace_layout=lambda workspace, *, historical_origin: (
        _product_runtime.resolve_coding_plugin_lifecycle_state_layout(
            workspace, historical_origin=historical_origin,
        )
    ),
    source_catalogs=_product_runtime._SOURCE_CATALOGS,
    read_installed_version=lambda: _product_runtime.version("loushang"),
    open_application=lambda *args, **kwargs: (
        _product_runtime.open_coding_fenced_product_application_owner(*args, **kwargs)
    ),
)

bind_disposable_coding_product_bootstrap = partial(
    _FRESH_BOOTSTRAP.bind_disposable_workspace,
    layout_for=resolve_coding_plugin_lifecycle_state_layout,
)


__all__ = [
    "CodingPackagePreBCutover",
    "CodingPreBSnapshotPreparation",
    "cutover_and_bootstrap_coding_package_product",
    "cutover_coding_package_store_from_legacy",
    "hold_coding_pre_b_snapshot_owner",
    "prepare_and_cutover_coding_package_store_from_legacy",
    "prepare_coding_package_cutover_roots",
    "reopen_coding_package_cutover",
]
