"""Bind Coding migration reads to one authenticated first-B snapshot."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Literal, get_args

from loushang.harness.package_product._coding_legacy_records import (
    CodingLegacyWorkspaceClassificationV1,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_package_epoch_layout,
)
from loushang.harness.package_product._legacy_runtime import (
    _FencedRuntime as CodingFencedEpochRuntime,
)
from loushang.harness.package_product._legacy_runtime import _LegacyFirstSnapshot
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
from loushang.harness.sdk_surface import _restore_identity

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


_seen_exports: set[int] = set()
for _export in (
    CodingLegacySnapshotError,
    CodingFirstBLegacyStateObserver,
    read_coding_first_b_snapshot_member,
    list_coding_first_b_snapshot_domain_members,
):
    _restore_identity(_export, __name__, "loushang.coding.package_legacy_snapshot_member", _seen_exports)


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


_restore_identity(
    CodingPreBSnapshotPreparation, __name__, "loushang.coding.package_pre_b_snapshot", set()
)
_restore_identity(
    CodingPackagePreBCutover, __name__, "loushang.coding.package_pre_b_snapshot", set()
)
