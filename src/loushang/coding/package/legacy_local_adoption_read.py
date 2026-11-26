"""Read-only proof that an explicitly accepted old Skill finished Product adoption."""

from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import Literal

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._legacy_local_migration import (
    LegacyLocalAdoptionBinding,
    read_settled_legacy_local_adoption,
)

from ..control.settings_store import open_coding_workspace_settings
from .epoch_layout import resolve_coding_package_epoch_layout
from .legacy_local_acceptance import (
    CodingLegacyLocalAcceptanceV1,
    reopen_coding_legacy_installed_local_acceptance,
)
from .legacy_local_installation import _INSTALL_POLICY
from .legacy_review import _reviewed_local_builtin_choices
from .legacy_skill_cutover_admission import (
    require_coding_fenced_single_legacy_skill_snapshot,
)
from .legacy_source_consumption import coding_accepted_legacy_local_source_consumed
from .product_preview import CodingFencedProductReadOnlyPreviewOwner
from .product_runtime import (
    _CODING_BUILTIN_BOOTSTRAP_POLICY,
    CODING_PACKAGE_PRODUCT_POLICY_REVISION,
)


def _legacy_local_adoption_binding(
    lifecycle: CodingPluginLifecycleStateLayout, workspace: Path, plugin_id: str
) -> LegacyLocalAdoptionBinding[CodingLegacyLocalAcceptanceV1]:
    return LegacyLocalAdoptionBinding(
        resolve_roots=lambda: resolve_coding_package_epoch_layout(lifecycle).fenced_runtime_open_kwargs(),
        open_settings=partial(open_coding_workspace_settings, workspace),
        read_acceptance=partial(
            reopen_coding_legacy_installed_local_acceptance,
            lifecycle,
            plugin_id=plugin_id,
            policy_revision=CODING_PACKAGE_PRODUCT_POLICY_REVISION,
        ),
        require_frozen_source=partial(
            require_coding_fenced_single_legacy_skill_snapshot, lifecycle, plugin_id=plugin_id
        ),
        plugin_id=plugin_id,
        install_policy=_INSTALL_POLICY,
        read_scope_id=lambda: lifecycle.scope_id,
        reviewed_choices=lambda accepted: _reviewed_local_builtin_choices(accepted.review),
        bootstrap_policy=_CODING_BUILTIN_BOOTSTRAP_POLICY,
    )


def coding_legacy_local_skill_adoption_settled(
    lifecycle: CodingPluginLifecycleStateLayout,
    *,
    plugin_id: str,
    workspace: Path,
) -> bool:
    """Join frozen acceptance to Product handoffs and Desired history only.

    A later operator disable or remove does not erase a completed adoption.
    Missing or partial evidence returns false; corrupt evidence raises.
    """

    return coding_legacy_local_data_adoption_settled(
        lifecycle, plugin_id=plugin_id, workspace=workspace, resource_kind="skill"
    )


def coding_legacy_local_data_adoption_settled(
    lifecycle: CodingPluginLifecycleStateLayout,
    *,
    plugin_id: str,
    workspace: Path,
    resource_kind: Literal["skill", "prompt", "theme"],
) -> bool:
    """Check one typed old local adoption without mutating Product state."""

    return read_settled_legacy_local_adoption(
        _legacy_local_adoption_binding(lifecycle, workspace, plugin_id),
        source_consumed=partial(coding_accepted_legacy_local_source_consumed, lifecycle),
        open_preview=partial(CodingFencedProductReadOnlyPreviewOwner.open, lifecycle),
        resource_kind=resource_kind,
        handoff_error="Coding legacy adoption handoff changed",
    )


__all__ = [
    "coding_legacy_local_data_adoption_settled",
    "coding_legacy_local_skill_adoption_settled",
]
