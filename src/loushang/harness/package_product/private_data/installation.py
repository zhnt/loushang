"""Exact Installation-owned private root for Coding Product Arch Sessions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_package_layout import (
    prepare_coding_plugin_private_tree as _prepare_private_tree,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_package_epoch_layout as resolve_coding_package_epoch_layout,
)
from loushang.harness.package_product.execution.runtime import (
    PackageProductRuntimeBindingV1,
)
from loushang.harness.package_product.private_data.custody import (
    PrivateDataInstallationRoots,
)
from loushang.harness.plugin_management._installation_root_windows import (
    WindowsInstallationRootGeneration,
    _DeletionRecords,
    _WindowsInstallationRootLineage,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resources.packages.plugin_lifecycle import (
    _windows_product_receipt as _receipts,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    CodingWindowsPrivateReceiptError,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities

_ARCH_PLUGIN_ID = "coding.arch.default"

_ROOTS = PrivateDataInstallationRoots(
    layout_type=CodingPluginLifecycleStateLayout,
    product_id="coding",
    plugin_id=_ARCH_PLUGIN_ID,
    label="Coding Arch",
    epoch_for=lambda layout: resolve_coding_package_epoch_layout(layout),
    layout_for_workspace=lambda workspace: resolve_coding_plugin_lifecycle_state_layout(workspace),
    windows_lineage=lambda: _windows_root_lineage,
    installation_domain=b"loushang.coding-installation-private-data/v1\x00",
    session_domain=b"loushang.coding-installation-private-session/v1\x00",
)

_WINDOWS_ROOT_RECEIPT_MAX_BYTES = 4096


@dataclass(frozen=True, slots=True)
class _WindowsArchRootGeneration(WindowsInstallationRootGeneration):
    """Original nominal value for a retained Windows Installation generation."""


def coding_arch_workspace_installation_key(scope_id: str) -> PluginInstallationKeyV1:
    return _ROOTS.installation_key(scope_id)


def coding_arch_installation_private_data_root(
    layout: CodingPluginLifecycleStateLayout, key: PluginInstallationKeyV1
) -> Path:
    """Map only the exact Coding Arch Installation to its private subtree."""
    return _ROOTS.installation_root(layout, key)


def coding_arch_session_private_data_root(
    layout: CodingPluginLifecycleStateLayout,
    key: PluginInstallationKeyV1,
    *,
    session_id: str,
) -> Path:
    return _ROOTS.session_root(layout, key, session_id=session_id)


def prepare_coding_product_arch_private_data_root(
    layout: CodingPluginLifecycleStateLayout,
    runtime: PackageProductRuntimeBindingV1,
    *,
    session_id: str,
) -> Path:
    """Prepare a private per-Session cache beneath the exact Installation."""
    return _ROOTS.prepare_session(
        layout, runtime, session_id=session_id,
        prepare_posix_tree=_prepare_private_tree,
    )


def inspect_coding_windows_arch_installation_root(
    layout: CodingPluginLifecycleStateLayout,
    key: PluginInstallationKeyV1,
    *,
    state_root: Path,
) -> tuple[int, int] | None:
    """Read one bound Windows Installation root without creating or repairing it."""
    return _ROOTS.inspect_windows_installation_root(layout, key, state_root=state_root)


__all__ = [
    "coding_arch_installation_private_data_root",
    "coding_arch_session_private_data_root",
    "inspect_coding_windows_arch_installation_root",
    "prepare_coding_product_arch_private_data_root",
]


def _windows_deletion_records_type() -> type[_DeletionRecords]:
    # Preserve the original lazy import before directory admission.
    from loushang.harness.package_product.private_data.deletion_records import (
        CodingWindowsArchDeletionRecords,
    )

    return CodingWindowsArchDeletionRecords


_windows_root_lineage: _WindowsInstallationRootLineage = _WindowsInstallationRootLineage(
    label="Coding Arch",
    receipt_prefix="arch-private-root-",
    maximum_receipt_bytes=_WINDOWS_ROOT_RECEIPT_MAX_BYTES,
    maximum_write_bytes=4 * 1024 * 1024,
    receipt_io=lambda: _receipts._receipt_io,
    receipt_error_type=CodingWindowsPrivateReceiptError,
    deletion_type=_windows_deletion_records_type,
    generation_type=_WindowsArchRootGeneration,
)
_windows_arch_current_root_generation = _windows_root_lineage.current_generation
_windows_arch_generation_paths = _windows_root_lineage.generation_paths
_windows_arch_generation_intent_payload = _windows_root_lineage.generation_intent_payload
_windows_arch_generation_receipt_payload = _windows_root_lineage.generation_receipt_payload
_validate_windows_root_generation_names = _windows_root_lineage.validate_generation_names


_seen_exports: set[int] = set()
for _export in (
    _WindowsArchRootGeneration,
    coding_arch_workspace_installation_key,
    coding_arch_installation_private_data_root,
    coding_arch_session_private_data_root,
    prepare_coding_product_arch_private_data_root,
    inspect_coding_windows_arch_installation_root,
    _windows_deletion_records_type,
):
    _restore_identity(_export, __name__, "loushang.coding.package_installation_private_data", _seen_exports)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_private_installation"
)
