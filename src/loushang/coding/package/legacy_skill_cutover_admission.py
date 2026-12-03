"""Pre-fence admission for old local Skills under the frozen B snapshot."""

from __future__ import annotations

from typing import Literal

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._legacy_data_admission import (
    LegacyDataSnapshotAdmission,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)

from .legacy_installation_inventory import (
    _MAX_REMOVAL_BINDINGS,
    _legacy_inventory_reader,
)
from .legacy_snapshot_member import _snapshot_reader
from .pre_b_snapshot import CodingPreBSnapshotPreparation
from .source_snapshot import _source_projection

_DATA_ADMISSION = LegacyDataSnapshotAdmission(
    source_projection=_source_projection,
    maximum_bindings=_MAX_REMOVAL_BINDINGS,
    inventory_reader=_legacy_inventory_reader,
    open_snapshot=_snapshot_reader,
    label="Coding",
    refusal_codes={
        "skill": "coding_legacy_skill_snapshot_refused",
        "prompt": "coding_legacy_prompt_snapshot_refused",
        "theme": "coding_legacy_theme_snapshot_refused",
    },
)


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


__all__ = ["admit_coding_single_legacy_skill_snapshot"]
