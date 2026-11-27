"""Frozen first-B review for old Coding builtin-only Desired State."""

from __future__ import annotations

from dataclasses import field
from functools import partial
from hashlib import sha256

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product._legacy_inventory import (
    LegacyBuiltinReviewRecord,
    admit_legacy_builtin_snapshot,
    legacy_review_scalar_schema,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)

from .legacy_classification import CodingScopedLegacyDisableV1
from .legacy_installation_inventory import (
    _BUILTINS,
    CodingLegacyBuiltinIntentV1,
    _legacy_inventory_query,
    _legacy_inventory_reader,
)
from .legacy_operation_evidence import CodingLegacyOperationEvidenceError
from .legacy_snapshot_member import CodingFencedEpochRuntime
from .legacy_source_evidence import (
    _legacy_snapshot_review,
)
from .pre_b_snapshot import CodingPreBSnapshotPreparation
from .source_snapshot import _PROJECTION_NAME


class CodingLegacyBuiltinOnlyReviewError(ValueError):
    """The frozen old snapshot cannot become a builtin-only Product review."""


@compatibility_record
class CodingLegacyBuiltinOnlyReviewV1(LegacyBuiltinReviewRecord):
    disabled_plugins: tuple[CodingScopedLegacyDisableV1, ...]
    builtin_intent: tuple[CodingLegacyBuiltinIntentV1, ...]
    removed_builtin_ids: tuple[str, ...]
    review_version: int = 1
    review_id: str = field(init=False)

    _disable_type = CodingScopedLegacyDisableV1
    _error_type = CodingLegacyBuiltinOnlyReviewError
    _builtin_ids = _BUILTINS
    _removable_builtin_ids = _BUILTINS
    _builtin_intent_type = CodingLegacyBuiltinIntentV1

    def removed_builtin_operation_id(self, plugin_id: str) -> str:
        if plugin_id not in self.removed_builtin_ids:
            raise ValueError("Builtin removal is not reviewed")
        return (
            "coding-legacy-builtin-remove:"
            + sha256(
                f"{self.store_id}\0{self.review_id}\0{plugin_id}".encode()
            ).hexdigest()
        )


CodingLegacyBuiltinOnlyReviewV1._schema = legacy_review_scalar_schema(
    CodingLegacyBuiltinOnlyReviewV1,
    "disabled_plugins",
    "builtin_intent",
    "removed_builtin_ids",
    "review_version",
    "review_id",
)


def admit_coding_builtin_only_snapshot(
    lifecycle: CodingPluginLifecycleStateLayout,
    prepared: CodingPreBSnapshotPreparation,
    snapshot: PackageEpochCutoverSnapshotReceiptV1,
) -> None:
    """Refuse unsupported old state before the irreversible first fence."""

    admit_legacy_builtin_snapshot(
        prepared, snapshot, label="Coding", source_member=_PROJECTION_NAME,
        inventory_reader=partial(_legacy_inventory_reader, lifecycle),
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
        label="Coding", source_member=_PROJECTION_NAME,
        review_type=CodingLegacyBuiltinOnlyReviewV1,
        operation_error=CodingLegacyOperationEvidenceError,
        read_inventory=lambda: _legacy_inventory_query(lifecycle, epoch_runtime)(),
        read_scope_id=lambda: lifecycle.scope_id,
    )


__all__ = [
    "CodingLegacyBuiltinOnlyReviewError",
    "CodingLegacyBuiltinOnlyReviewV1",
    "admit_coding_builtin_only_snapshot",
    "review_coding_first_b_builtin_only",
]
