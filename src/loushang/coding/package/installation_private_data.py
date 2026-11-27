"""Exact Installation-owned private root for Coding Product Arch Sessions."""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.coding.plugin_manager.lifecycle import (
    prepare_coding_plugin_private_tree as _prepare_private_tree,
)
from loushang.harness.package_product._private_data_custody import (
    PrivateDataInstallationRoots,
    private_data_mutation_fence,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeBindingV1,
)
from loushang.harness.plugin_management._installation_root_windows import (
    WindowsInstallationRootGeneration,
    _DeletionRecords,
    _WindowsInstallationRootLineage,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from . import legacy_windows_receipt as _receipts
from .epoch_layout import (
    resolve_coding_package_epoch_layout as resolve_coding_package_epoch_layout,
)
from .legacy_windows_receipt import CodingWindowsPrivateReceiptError

_ARCH_PLUGIN_ID = "coding.arch.default"

_ROOTS = PrivateDataInstallationRoots(
    layout_type=CodingPluginLifecycleStateLayout,
    product_id="coding",
    plugin_id=_ARCH_PLUGIN_ID,
    label="Coding Arch",
    epoch_for=resolve_coding_package_epoch_layout,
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
        windows_lineage=_windows_root_lineage,
        prepare_posix_tree=_prepare_private_tree,
    )


def _bind_posix_arch_private_data(
    layout: CodingPluginLifecycleStateLayout, product: PosixLocalWheelProductSessionOwner,
) -> None:
    if (
        not isinstance(layout, CodingPluginLifecycleStateLayout)
        or not isinstance(product, PosixLocalWheelProductSessionOwner)
        or product.policy.product_id != "coding"
        or layout
        != resolve_coding_plugin_lifecycle_state_layout(product.workspace)
        or product.policy.project_scope_id != layout.scope_id
        or product.epoch_runtime.registry.store_id
        != resolve_coding_package_epoch_layout(layout).store_id
    ):
        raise ValueError("Coding Arch private-data Product owner is not bound")


def _hold_posix_arch_private_data(
    layout: CodingPluginLifecycleStateLayout, product: PosixLocalWheelProductSessionOwner,
) -> AbstractContextManager[None]:
    _bind_posix_arch_private_data(layout, product)
    return _posix_arch_private_data_fence(product)


_posix_arch_private_data_fence = partial(
    private_data_mutation_fence,
    active_message="Coding Arch private-data Product runtime is active",
    require_write=False,
)


def _require_windows_state_root(
    layout: CodingPluginLifecycleStateLayout,
    key: PluginInstallationKeyV1,
    state_root: Path,
    *,
    changed: str,
) -> Path:
    root = coding_arch_installation_private_data_root(layout, key)
    epoch = resolve_coding_package_epoch_layout(layout)
    if state_root != epoch.control_root / "product-state":
        raise ValueError(changed)
    return root


def inspect_coding_windows_arch_installation_root(
    layout: CodingPluginLifecycleStateLayout,
    key: PluginInstallationKeyV1,
    *,
    state_root: Path,
) -> tuple[int, int] | None:
    """Read one bound Windows Installation root without creating or repairing it."""
    installation_root = _require_windows_state_root(
        layout, key, state_root, changed="Coding Arch private-data Product state root changed"
    )
    return _windows_root_lineage.inspect(
        key, installation_root, state_root=state_root, package_root=layout.package_root
    )


__all__ = [
    "coding_arch_installation_private_data_root",
    "coding_arch_session_private_data_root",
    "inspect_coding_windows_arch_installation_root",
    "prepare_coding_product_arch_private_data_root",
]


def _windows_deletion_records_type() -> type[_DeletionRecords]:
    # Preserve the original lazy import before directory admission.
    from .private_data_windows_deletion_journal import (
        CodingWindowsArchPrivateDataDeletionTransaction,
    )

    return CodingWindowsArchPrivateDataDeletionTransaction


_windows_root_lineage = _WindowsInstallationRootLineage(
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
