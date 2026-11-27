"""Coding's deployed Package epoch identity and lifecycle path bindings."""

from __future__ import annotations

from pathlib import Path as Path

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._legacy_runtime import (
    LegacyLifecyclePreBMembers,
    LegacyPackagePreBStoreMembers,
    LegacyProductEpochLayout,
    legacy_product_fence_exists,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)


@compatibility_record
class CodingPackageEpochLayoutV1(LegacyProductEpochLayout):

    _product_label = "Coding"
    _store_id_prefix = "package-store:coding:"


@compatibility_record
class CodingPackagePreBStoreMembersV1(LegacyPackagePreBStoreMembers):
    """Exact old Package-root members, including its combined lock/binding file."""

    mapping_version: int = 1

    _product_label = "Coding"


@compatibility_record
class CodingLifecyclePreBMembersV1(LegacyLifecyclePreBMembers):
    """Exact deployed Coding lifecycle members partitioned into pre-B domains."""

    mapping_version: int = 1

    _product_label = "Coding"


def resolve_coding_lifecycle_pre_b_members(
    lifecycle: CodingPluginLifecycleStateLayout,
) -> CodingLifecyclePreBMembersV1:
    """Account for every old lifecycle-root member or refuse the cutover."""

    resolve_coding_package_epoch_layout(lifecycle)
    return CodingLifecyclePreBMembersV1.observe(
        lifecycle.root,
        journal_paths=(
            lifecycle.desired_state,
            lifecycle.management_operations,
            lifecycle.retirement_intents,
            lifecycle.retirement_sets,
            lifecycle.instance_runtime,
            lifecycle.package_lifecycle,
            lifecycle.owner_generation_evidence,
            lifecycle.enablement_migration,
            lifecycle.package_gc_reservations,
        ),
    )


def resolve_coding_package_pre_b_store_members(
    lifecycle: CodingPluginLifecycleStateLayout,
) -> CodingPackagePreBStoreMembersV1:
    """Partition the deployed Package root and refuse unaccounted old members."""

    resolve_coding_package_epoch_layout(lifecycle)
    return CodingPackagePreBStoreMembersV1.observe(lifecycle.package_root)


def resolve_coding_package_epoch_layout(
    lifecycle: CodingPluginLifecycleStateLayout,
) -> CodingPackageEpochLayoutV1:
    """Preserve the deployed Coding root names and workspace identity."""

    if not isinstance(lifecycle, CodingPluginLifecycleStateLayout):
        raise TypeError("Coding Plugin lifecycle layout is required")
    return CodingPackageEpochLayoutV1.for_legacy_roots(
        state_root=lifecycle.root,
        package_root=lifecycle.package_root,
        scope=lifecycle.scope_id.removeprefix("workspace:"),
        shared_root_name="coding-lifecycle",
    )


__all__ = [
    "CodingLifecyclePreBMembersV1",
    "CodingPackageEpochLayoutV1",
    "CodingPackagePreBStoreMembersV1",
    "resolve_coding_package_epoch_layout",
    "resolve_coding_lifecycle_pre_b_members",
    "resolve_coding_package_pre_b_store_members",
]


def coding_fenced_product_exists(layout: CodingPluginLifecycleStateLayout) -> bool:
    """Only an existing fence selects B. Its native owner validates the fence."""

    return legacy_product_fence_exists(
        resolve_coding_package_epoch_layout(layout).control_root
    )


# Preserve the deployed callable/pickle route after moving its implementation.
coding_fenced_product_exists.__module__ = (
    "loushang.coding.package_product_management_cli"
)
