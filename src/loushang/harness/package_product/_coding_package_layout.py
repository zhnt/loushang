"""Coding's deployed Package epoch identity and lifecycle path bindings."""

from __future__ import annotations

from pathlib import Path as Path

from loushang.foundation.platform_paths import PlatformPaths
from loushang.harness.package_product._legacy_runtime import (
    LegacyLifecyclePreBMembers,
    LegacyPackagePreBStoreMembers,
    LegacyPluginLifecycleLayout,
    LegacyPrivateTreePolicy,
    LegacyProductEpochLayout,
    legacy_product_fence_exists,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.sdk_surface import _restore_identity


class CodingPluginLifecycleError(RuntimeError):
    """Stable Product failure at the common management boundary."""

    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


def _lifecycle_error(message: str, code: str) -> CodingPluginLifecycleError:
    return CodingPluginLifecycleError(message, code=code)


_PRIVATE_TREE_POLICY = LegacyPrivateTreePolicy(
    product_label="Coding",
    error_code_prefix="coding_plugin",
    make_error=_lifecycle_error,
)


def _prepare_private_tree(path: Path, *, private_base: Path, label: str) -> None:
    _PRIVATE_TREE_POLICY.prepare_tree(path, private_base=private_base, label=label)


prepare_coding_plugin_private_tree = _prepare_private_tree


@compatibility_record
class CodingPluginLifecycleStateLayout(LegacyPluginLifecycleLayout):
    """One workspace namespace for every Coding Plugin Installation."""

    # Keep the deployed Continuity namespace so existing journals stay reachable.
    _workspace_digest_domain = b"loushang.coding-continuity-workspace/v1\0"
    _state_workspace_path = ("plugins", "coding", "continuity", "workspaces")
    _data_workspace_path = ("plugins", "coding", "workspaces")
    _session_namespace = "coding-lifecycle"


def _workspace_scope_id(workspace: Path) -> str:
    return CodingPluginLifecycleStateLayout.workspace_scope_id(workspace)


def resolve_coding_plugin_lifecycle_state_layout(
    cwd: str | Path,
    *,
    platform_paths: PlatformPaths | None = None,
    historical_origin: Path | None = None,
) -> CodingPluginLifecycleStateLayout:
    return CodingPluginLifecycleStateLayout._for_workspace(
        cwd,
        platform_paths=platform_paths,
        historical_origin=historical_origin,
    )


def matches_coding_workspace_layout(workspace: object, layout: object) -> bool:
    """Check the deployed Product layout after canonical workspace admission."""
    return CodingPluginLifecycleStateLayout.matches_workspace(
        workspace, layout, resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
    )


def resolve_ephemeral_coding_plugin_lifecycle_state_layout(
    session_dir: str | Path,
    *,
    cwd: str | Path,
) -> CodingPluginLifecycleStateLayout:
    """Bind non-persistent Sessions to disposable management evidence."""

    return CodingPluginLifecycleStateLayout._for_disposable_session(session_dir, cwd=cwd)


# Existing imports and pickle records identify these as Plugin lifecycle values.
for _layout_export in (
    CodingPluginLifecycleError,
    _lifecycle_error,
    _prepare_private_tree,
    CodingPluginLifecycleStateLayout,
    _workspace_scope_id,
    resolve_coding_plugin_lifecycle_state_layout,
    matches_coding_workspace_layout,
    resolve_ephemeral_coding_plugin_lifecycle_state_layout,
):
    _layout_export.__module__ = "loushang.coding._plugin_lifecycle"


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
    return CodingLifecyclePreBMembersV1.observe_lifecycle(lifecycle)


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
    return CodingPackageEpochLayoutV1.for_lifecycle(lifecycle)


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


_seen_exports: set[int] = set()
for _export in (
    CodingPluginLifecycleError,
    _lifecycle_error,
    _prepare_private_tree,
    CodingPluginLifecycleStateLayout,
    _workspace_scope_id,
    resolve_coding_plugin_lifecycle_state_layout,
    matches_coding_workspace_layout,
    resolve_ephemeral_coding_plugin_lifecycle_state_layout,
    CodingPackageEpochLayoutV1,
    CodingPackagePreBStoreMembersV1,
    CodingLifecyclePreBMembersV1,
    resolve_coding_lifecycle_pre_b_members,
    resolve_coding_package_pre_b_store_members,
    resolve_coding_package_epoch_layout,
    coding_fenced_product_exists,
):
    _restore_identity(_export, __name__, "loushang.coding.package_epoch_layout", _seen_exports)
