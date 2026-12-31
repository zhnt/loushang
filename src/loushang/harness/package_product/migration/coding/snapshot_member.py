"""Bind Coding migration reads to one authenticated first-B snapshot."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Literal, get_args

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_package_epoch_layout,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout as resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyWorkspaceClassificationV1,
)
from loushang.harness.package_product.migration.runtime import (
    _FencedRuntime as CodingFencedEpochRuntime,
)
from loushang.harness.package_product.migration.runtime import _LegacyFirstSnapshot
from loushang.harness.resources.packages.plugin_lifecycle.adoption import (
    PackageLegacyStateEvidenceV1,
)
from loushang.harness.resources.packages.product_pre_b_snapshot import (
    PackageProductPosixCutoverAttemptV1,
    PackageProductPreBSnapshotOwner,
)
from loushang.harness.resources.packages.product_windows_pre_b_snapshot import (
    PackageProductWindowsCutoverAttemptV1,
    PackageProductWindowsPreBSnapshotOwner,
)
from loushang.harness.sdk_surface import _restore_module_identities

if TYPE_CHECKING:
    from loushang.harness.package_product.application.bootstrap import (
        FreshProductBootstrap,
        _OpenWorkspaceSettings,
        _PluginBootstrapPolicy,
    )
    from loushang.harness.package_product.application.runtime import (
        FencedOrdinaryProductApplication,
        FencedProductSourceCatalogs,
        _SessionManagerT,
    )

CodingLegacyEvidenceDomain = Literal[
    "binding_history",
    "desired_state",
    "instance_state",
    "lock_history",
    "source_configuration",
]
_LegacyInventoryOnlyDomain = Literal["enablement_state", "store_bytes"]
CodingLegacyInventoryDomain = CodingLegacyEvidenceDomain | _LegacyInventoryOnlyDomain
_EVIDENCE_DOMAINS = get_args(CodingLegacyEvidenceDomain)
_INVENTORY_DOMAINS = (*_EVIDENCE_DOMAINS, *get_args(_LegacyInventoryOnlyDomain))


class CodingLegacySnapshotError(ValueError):
    """The current Product fence cannot authorize a migration evidence read."""


@dataclass(frozen=True, slots=True)
class CodingFirstBLegacyStateObserver:
    """Observe the complete immutable old state for Harness adoption checks."""

    lifecycle: CodingPluginLifecycleStateLayout
    epoch_runtime: CodingFencedEpochRuntime

    def observe(
        self, *, store_id: str, legacy_root_identity: str
    ) -> PackageLegacyStateEvidenceV1:
        return _snapshot_reader(self.lifecycle, self.epoch_runtime).observe(
            store_id=store_id, legacy_root_identity=legacy_root_identity
        )


def read_coding_first_b_snapshot_member(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: CodingFencedEpochRuntime,
    *,
    domain: CodingLegacyEvidenceDomain,
    member_name: str,
    maximum_bytes: int,
) -> bytes | None:
    """Read an exact Coding member without reopening mutable pre-B roots."""

    if domain not in _EVIDENCE_DOMAINS:
        raise ValueError("Coding legacy evidence domain is unsupported")
    return _snapshot_reader(lifecycle, epoch_runtime).read_member(
        domain=domain, member_name=member_name, maximum_bytes=maximum_bytes
    )


def list_coding_first_b_snapshot_domain_members(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: CodingFencedEpochRuntime,
    *,
    domain: CodingLegacyInventoryDomain,
) -> tuple[str, ...]:
    """Enumerate one authenticated pre-B domain under the same first fence."""

    if domain not in _INVENTORY_DOMAINS:
        raise ValueError("Coding legacy evidence domain is unsupported")
    return _snapshot_reader(lifecycle, epoch_runtime).list_members(domain=domain)


_snapshot_reader = partial(
    _LegacyFirstSnapshot.bind_product,
    layout_type=CodingPluginLifecycleStateLayout,
    resolve_epoch=lambda lifecycle: resolve_coding_package_epoch_layout(lifecycle),
    product_label="Coding",
    error_type=CodingLegacySnapshotError,
)


__all__ = [
    "CodingFencedEpochRuntime",
    "CodingLegacyEvidenceDomain",
    "CodingLegacyInventoryDomain",
    "CodingLegacySnapshotError",
    "CodingFirstBLegacyStateObserver",
    "list_coding_first_b_snapshot_domain_members",
    "read_coding_first_b_snapshot_member",
]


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


def bind_coding_fresh_product_bootstrap(
    *,
    settings_paths: Callable[[Path], tuple[Path, Path]],
    open_settings: _OpenWorkspaceSettings,
    policy: _PluginBootstrapPolicy,
    runtime_protocol_epoch: int,
    source_catalogs: FencedProductSourceCatalogs,
    read_installed_version: Callable[[], str],
    open_application: Callable[..., FencedOrdinaryProductApplication[_SessionManagerT]],
) -> FreshProductBootstrap[CodingPluginLifecycleStateLayout, CodingPackagePreBCutover, _SessionManagerT]:
    """Use a single pre-B observation and publish owner for startup and replay."""
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_lifecycle_pre_b_members,
        resolve_coding_package_pre_b_store_members,
    )
    from loushang.harness.package_product.application.bootstrap import (
        FreshProductBootstrap,
    )
    from loushang.harness.package_product.migration.coding.classification import (
        _bind_legacy_workspace_classification,
    )
    from loushang.harness.package_product.migration.coding.source_snapshot import (
        _source_projection,
    )
    from loushang.harness.package_product.migration.local_migration import (
        FreshProductInputs,
    )
    from loushang.harness.package_product.migration.runtime import (
        LegacyProductSnapshotCutover,
    )

    inputs = FreshProductInputs(
        projection=_source_projection,
        layout_type=CodingPluginLifecycleStateLayout,
        settings_paths=settings_paths,
        observe_lifecycle=resolve_coding_lifecycle_pre_b_members,
        observe_store=resolve_coding_package_pre_b_store_members,
        snapshot_reader=partial(_snapshot_reader, fresh=True),
        namespace_domain=b"loushang.coding-fresh-product-epoch/v1\0",
    )
    return FreshProductBootstrap(
        label=source_catalogs.product_label,
        policy=policy,
        runtime_protocol_epoch=runtime_protocol_epoch,
        cutover=LegacyProductSnapshotCutover(
            inputs=inputs,
            resolve_epoch=source_catalogs.resolve_epoch,
            bind_classification=_bind_legacy_workspace_classification,
            bind_preparation=CodingPreBSnapshotPreparation,
            bind_result=CodingPackagePreBCutover,
            projection_prefix="coding-pre-b-projection-",
            pointer_prefix="coding-pre-b-legacy-pointer-",
        ),
        source_catalogs=source_catalogs,
        read_installed_version=read_installed_version,
        resolve_layout=lambda workspace, *, historical_origin=None: resolve_coding_plugin_lifecycle_state_layout(
            workspace, historical_origin=historical_origin,
        ),
        open_application=open_application,
        open_settings=open_settings,
    )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_legacy_snapshot_member"
)
