"""Bind the Coding compatibility records and policies for pre-B cutover."""

from __future__ import annotations

from functools import partial
from pathlib import Path as Path

from loushang.coding.control.settings_store import open_coding_workspace_settings
from loushang.coding.package import product_runtime as _product_runtime
from loushang.coding.package.product_runtime import (
    _CODING_BUILTIN_BOOTSTRAP_POLICY,
    _FRESH_INPUTS,
    CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
)
from loushang.harness.package_product._coding_legacy_classification import (
    CodingLegacyWorkspaceClassificationV1 as CodingLegacyWorkspaceClassificationV1,
)
from loushang.harness.package_product._coding_legacy_classification import (
    _bind_legacy_workspace_classification,
)
from loushang.harness.package_product._coding_legacy_classification import (
    classify_coding_legacy_workspace as classify_coding_legacy_workspace,
)
from loushang.harness.package_product._coding_legacy_snapshot_member import (
    CodingPackagePreBCutover as CodingPackagePreBCutover,
)
from loushang.harness.package_product._coding_legacy_snapshot_member import (
    CodingPreBSnapshotPreparation as CodingPreBSnapshotPreparation,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_lifecycle_pre_b_members as resolve_coding_lifecycle_pre_b_members,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_package_epoch_layout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_package_pre_b_store_members as resolve_coding_package_pre_b_store_members,
)
from loushang.harness.package_product._legacy_runtime import (
    LegacyProductSnapshotCutover,
)
from loushang.harness.package_product._plugin_bootstrap import FreshProductBootstrap
from loushang.harness.resources.packages.product_pre_b_snapshot import (
    PackageProductPosixCutoverAttemptV1 as PackageProductPosixCutoverAttemptV1,
)
from loushang.harness.resources.packages.product_pre_b_snapshot import (
    PackageProductPreBSnapshotOwner as PackageProductPreBSnapshotOwner,
)
from loushang.harness.resources.packages.product_windows_pre_b_snapshot import (
    PackageProductWindowsCutoverAttemptV1 as PackageProductWindowsCutoverAttemptV1,
)
from loushang.harness.resources.packages.product_windows_pre_b_snapshot import (
    PackageProductWindowsPreBSnapshotOwner as PackageProductWindowsPreBSnapshotOwner,
)

_SNAPSHOT_CUTOVER = LegacyProductSnapshotCutover(
    inputs=_FRESH_INPUTS,
    resolve_epoch=resolve_coding_package_epoch_layout,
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
    open_settings=lambda workspace, global_path: open_coding_workspace_settings(
        workspace, global_settings_path=global_path,
    ),
)


__all__ = [
    "CodingPackagePreBCutover",
    "CodingPreBSnapshotPreparation",
]
