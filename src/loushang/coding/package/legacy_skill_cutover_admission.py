"""Pre-fence admission for old local Skills under the frozen B snapshot."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._legacy_data_admission import (
    LegacyDataSnapshotAdmission,
)
from loushang.harness.plugin_authoring.resource_item import (
    _inspect_legacy_local_data_wheel,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)

from .legacy_configured_source import (
    _LEGACY_EVIDENCE_MAX_SOURCES,
    _index_configured_sources,
)
from .legacy_installation_inventory import (
    _MAX_REMOVAL_BINDINGS,
    _legacy_inventory_reader,
)
from .legacy_local_wheel import CodingLegacyLocalWheelCandidateV1
from .legacy_snapshot_member import _snapshot_reader
from .pre_b_snapshot import CodingPreBSnapshotPreparation
from .source_snapshot import _PROJECTION_NAME

_DATA_ADMISSION = LegacyDataSnapshotAdmission(
    source_member=_PROJECTION_NAME,
    maximum_bindings=_MAX_REMOVAL_BINDINGS,
    maximum_sources=_LEGACY_EVIDENCE_MAX_SOURCES,
    index_configured_sources=_index_configured_sources,
    inventory_reader=_legacy_inventory_reader,
    open_snapshot=_snapshot_reader,
    label="Coding",
    refusal_codes={
        "skill": "coding_legacy_skill_snapshot_refused",
        "prompt": "coding_legacy_prompt_snapshot_refused",
        "theme": "coding_legacy_theme_snapshot_refused",
    },
)


@dataclass(frozen=True, slots=True)
class CodingLegacyLocalDataWheelInspectionV1:
    resource_kind: Literal["skill", "prompt", "theme"]
    canonical_name: str


def admit_coding_single_legacy_skill_snapshot(
    lifecycle: CodingPluginLifecycleStateLayout,
    prepared: CodingPreBSnapshotPreparation,
    snapshot: PackageEpochCutoverSnapshotReceiptV1,
    *,
    plugin_id: str,
    resource_kind: Literal["skill", "prompt", "theme"] = "skill",
) -> None:
    """Verify the whole old data Resource set while cutover holds quiescence.

    The function name predates multi-Skill admission; ``plugin_id`` must name
    one member of the verified set before its review command continues.
    """

    if not isinstance(lifecycle, CodingPluginLifecycleStateLayout):
        raise TypeError("Coding lifecycle layout is required")
    if not isinstance(prepared, CodingPreBSnapshotPreparation):
        raise TypeError("Coding pre-B snapshot preparation is required")
    _DATA_ADMISSION.admit(
        lifecycle, prepared, snapshot, plugin_id=plugin_id, resource_kind=resource_kind
    )


def require_coding_fenced_single_legacy_skill_snapshot(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: PackageProductPosixFencedRuntimeOwner,
    *,
    plugin_id: str,
) -> None:
    """Check frozen old inputs without depending on the original live Source."""

    _DATA_ADMISSION.require_frozen_sources(lifecycle, epoch_runtime, plugin_id=plugin_id)


def require_coding_fenced_single_legacy_skill(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: PackageProductPosixFencedRuntimeOwner,
    *,
    plugin_id: str,
) -> None:
    """Also reacquire the exact live Skill before first public acceptance."""

    require_coding_fenced_single_legacy_data(
        lifecycle,
        epoch_runtime,
        plugin_id=plugin_id,
        resource_kind="skill",
    )


def require_coding_fenced_single_legacy_data(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: PackageProductPosixFencedRuntimeOwner,
    *,
    plugin_id: str,
    resource_kind: Literal["skill", "prompt", "theme"],
) -> None:
    """Reacquire exact live bytes and enforce the operator's selected type."""

    _DATA_ADMISSION.require_live_source(
        lifecycle, epoch_runtime, plugin_id=plugin_id, resource_kind=resource_kind
    )


def inspect_coding_legacy_local_data_wheel(
    wheel: CodingLegacyLocalWheelCandidateV1,
) -> CodingLegacyLocalDataWheelInspectionV1:
    """Inspect inert reacquired bytes; Product migration still needs its own gate."""
    if not isinstance(wheel, CodingLegacyLocalWheelCandidateV1):
        raise ValueError("Legacy data Wheel digest is invalid")
    return CodingLegacyLocalDataWheelInspectionV1(
        *_inspect_legacy_local_data_wheel(wheel)
    )


__all__ = [
    "CodingLegacyLocalDataWheelInspectionV1",
    "admit_coding_single_legacy_skill_snapshot",
    "require_coding_fenced_single_legacy_skill",
    "require_coding_fenced_single_legacy_data",
    "require_coding_fenced_single_legacy_skill_snapshot",
    "inspect_coding_legacy_local_data_wheel",
]
