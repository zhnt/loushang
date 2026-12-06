"""Frozen review for old local Installations removed before Product cutover."""

from __future__ import annotations

from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product._coding_legacy_operation_evidence import (
    CodingLegacyOperationEvidenceError as CodingLegacyOperationEvidenceError,
)
from loushang.harness.package_product._coding_legacy_records import (
    _REMOVABLE_BUILTINS as _REMOVABLE_BUILTINS,
)
from loushang.harness.package_product._coding_legacy_records import (
    CodingLegacyBuiltinIntentV1 as CodingLegacyBuiltinIntentV1,
)
from loushang.harness.package_product._coding_legacy_records import (
    CodingLegacyRemovedReviewEntryV1,
    CodingLegacyRemovedReviewError,
    CodingLegacyRemovedReviewV1,
)
from loushang.harness.package_product._coding_legacy_records import (
    CodingScopedLegacyDisableV1 as CodingScopedLegacyDisableV1,
)
from loushang.harness.package_product._coding_legacy_source_evidence import (
    _legacy_snapshot_review,
    _source_evidence,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._legacy_removed_review import (
    review_legacy_removed_snapshot,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.sdk_surface import _restore_identity

from ._coding_legacy_snapshot_member import CodingPreBSnapshotPreparation


def admit_coding_removed_local_snapshot(
    lifecycle: CodingPluginLifecycleStateLayout,
    prepared: CodingPreBSnapshotPreparation,
    snapshot: PackageEpochCutoverSnapshotReceiptV1,
) -> None:
    """Check the entire old removal set before the first irreversible fence."""

    _source_evidence.admit_removed(
        lifecycle, prepared, snapshot,
        review_type=CodingLegacyRemovedReviewV1,
        refusal_code="coding_legacy_removed_snapshot_refused",
    )


def review_coding_first_b_removed_local(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: PackageProductPosixFencedRuntimeOwner,
    *,
    settings_manager: SettingsManager,
) -> CodingLegacyRemovedReviewV1:
    """Project one authenticated old removal set without Product mutation."""

    return review_legacy_removed_snapshot(
        _legacy_snapshot_review(lifecycle, epoch_runtime, settings_manager),
        review_type=CodingLegacyRemovedReviewV1,
    )


__all__ = [
    "CodingLegacyRemovedReviewEntryV1",
    "CodingLegacyRemovedReviewError",
    "CodingLegacyRemovedReviewV1",
    "admit_coding_removed_local_snapshot",
    "review_coding_first_b_removed_local",
]


_seen_exports: set[int] = set()
for _export in (
    admit_coding_removed_local_snapshot,
    review_coding_first_b_removed_local,
):
    _restore_identity(_export, __name__, "loushang.coding.package_legacy_removed_review", _seen_exports)
