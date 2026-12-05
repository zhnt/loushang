"""Bind the Coding compatibility records and policies for pre-B cutover."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from pathlib import Path

from loushang.coding.package import product_runtime as _product_runtime
from loushang.coding.package.epoch_layout import (
    resolve_coding_lifecycle_pre_b_members as resolve_coding_lifecycle_pre_b_members,
)
from loushang.coding.package.epoch_layout import (
    resolve_coding_package_epoch_layout,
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
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._legacy_runtime import (
    LegacyProductSnapshotCutover,
)
from loushang.harness.package_product._plugin_bootstrap import FreshProductBootstrap
from loushang.harness.resources.packages.product_pre_b_snapshot import (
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


_FRESH_BOOTSTRAP = FreshProductBootstrap(
    label="Coding",
    policy=_CODING_BUILTIN_BOOTSTRAP_POLICY,
    runtime_protocol_epoch=CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
    cutover=_SNAPSHOT_CUTOVER,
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
]
