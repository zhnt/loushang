"""Read-only proof that an explicitly accepted old Skill finished Product adoption."""

from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import Literal

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._legacy_local_migration import (
    read_settled_legacy_local_adoption,
)

from .legacy_local_installation import _legacy_local_adoption_binding
from .legacy_source_consumption import coding_accepted_legacy_local_source_consumed
from .product_preview import CodingFencedProductReadOnlyPreviewOwner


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
