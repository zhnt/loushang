"""Frozen first-B review for old Coding builtin-only Desired State."""

from __future__ import annotations

from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product._coding_legacy_records import (
    CodingLegacyBuiltinIntentV1 as CodingLegacyBuiltinIntentV1,
)
from loushang.harness.package_product._coding_legacy_records import (
    CodingLegacyBuiltinOnlyReviewError,
    CodingLegacyBuiltinOnlyReviewV1,
)
from loushang.harness.package_product._coding_legacy_records import (
    CodingScopedLegacyDisableV1 as CodingScopedLegacyDisableV1,
)
from loushang.harness.package_product._coding_legacy_snapshot_member import (
    CodingFencedEpochRuntime,
)
from loushang.harness.package_product._coding_legacy_source_evidence import (
    _legacy_snapshot_review,
    _source_evidence,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)
from loushang.harness.sdk_surface import _restore_identity

from ._coding_legacy_snapshot_member import CodingPreBSnapshotPreparation


def admit_coding_builtin_only_snapshot(
    lifecycle: CodingPluginLifecycleStateLayout,
    prepared: CodingPreBSnapshotPreparation,
    snapshot: PackageEpochCutoverSnapshotReceiptV1,
) -> None:
    """Refuse unsupported old state before the irreversible first fence."""

    _source_evidence.admit_builtin(
        lifecycle, prepared, snapshot,
        review_type=CodingLegacyBuiltinOnlyReviewV1,
        refusal_code="coding_legacy_builtin_snapshot_refused",
    )


def review_coding_first_b_builtin_only(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: CodingFencedEpochRuntime,
    *,
    settings_manager: SettingsManager,
) -> CodingLegacyBuiltinOnlyReviewV1:
    """Review only the authenticated snapshot and exact old builtin intent."""

    return _legacy_snapshot_review(
        lifecycle, epoch_runtime, settings_manager
    ).builtin_only(
        review_type=CodingLegacyBuiltinOnlyReviewV1,
    )


__all__ = [
    "CodingLegacyBuiltinOnlyReviewError",
    "CodingLegacyBuiltinOnlyReviewV1",
    "admit_coding_builtin_only_snapshot",
    "review_coding_first_b_builtin_only",
]


_seen_exports: set[int] = set()
for _export in (
    admit_coding_builtin_only_snapshot,
    review_coding_first_b_builtin_only,
):
    _restore_identity(_export, __name__, "loushang.coding.package_legacy_builtin_review", _seen_exports)
