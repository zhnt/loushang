"""Frozen first-B review for old Coding builtin-only Desired State."""

from __future__ import annotations

from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyBuiltinIntentV1 as CodingLegacyBuiltinIntentV1,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyBuiltinOnlyReviewError as CodingLegacyBuiltinOnlyReviewError,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyBuiltinOnlyReviewV1 as CodingLegacyBuiltinOnlyReviewV1,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingScopedLegacyDisableV1 as CodingScopedLegacyDisableV1,
)
from loushang.harness.package_product.migration.coding.snapshot_member import (
    CodingFencedEpochRuntime,
    CodingPreBSnapshotPreparation,
)
from loushang.harness.package_product.migration.coding.source_evidence import (
    _legacy_snapshot_review,
    _source_evidence,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)
from loushang.harness.sdk_surface import _restore_module_identities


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


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_legacy_builtin_review"
)
