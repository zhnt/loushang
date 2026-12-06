"""Pre-fence admission for old local Skills under the frozen B snapshot."""

from __future__ import annotations

from typing import Literal

from loushang.harness.package_product._coding_legacy_installation_inventory import (
    _MAX_REMOVAL_BINDINGS,
)
from loushang.harness.package_product._coding_legacy_source_evidence import (
    _source_evidence,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._legacy_data_admission import (
    LegacyDataSnapshotAdmission,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)

from .pre_b_snapshot import CodingPreBSnapshotPreparation

_DATA_ADMISSION = LegacyDataSnapshotAdmission(
    source_evidence=_source_evidence,
    maximum_bindings=_MAX_REMOVAL_BINDINGS,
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
