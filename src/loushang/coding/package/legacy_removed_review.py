"""Frozen review for old local Installations removed before Product cutover."""

from __future__ import annotations

from dataclasses import field
from functools import partial

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product._legacy_removed_review import (
    LegacyRemovalEntryRecord,
    LegacyRemovalReviewRecord,
    admit_legacy_removed_snapshot,
    review_legacy_removed_snapshot,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)

from .legacy_classification import CodingScopedLegacyDisableV1
from .legacy_installation_inventory import (
    _BUILTINS,
    _MAX_REMOVAL_BINDINGS,
    CodingLegacyBuiltinIntentV1,
    _legacy_inventory_reader,
)
from .legacy_operation_evidence import (
    CodingLegacyOperationEvidenceError as CodingLegacyOperationEvidenceError,
)
from .legacy_review import shared_coding_legacy_builtin_removal_operation_id
from .legacy_source_evidence import (
    _legacy_snapshot_review,
)
from .pre_b_snapshot import CodingPreBSnapshotPreparation
from .source_snapshot import _PROJECTION_NAME, _source_projection

_REMOVABLE_BUILTINS = _BUILTINS


class CodingLegacyRemovedReviewError(ValueError):
    """The old removal set cannot be reviewed for Product adoption."""


@compatibility_record
class CodingLegacyRemovedReviewEntryV1(LegacyRemovalEntryRecord):
    _error_type = CodingLegacyRemovedReviewError


@compatibility_record
class CodingLegacyRemovedReviewV1(LegacyRemovalReviewRecord):
    disabled_plugins: tuple[CodingScopedLegacyDisableV1, ...]
    builtin_intent: tuple[CodingLegacyBuiltinIntentV1, ...]
    removed_builtin_ids: tuple[str, ...]
    removed_local: tuple[CodingLegacyRemovedReviewEntryV1, ...]
    review_version: int = 1
    operation_journal_digest: str | None = None
    retained_store_roots: tuple[str, ...] = ()
    review_id: str = field(init=False)

    _error_type = CodingLegacyRemovedReviewError
    _entry_type = CodingLegacyRemovedReviewEntryV1
    _disable_type = CodingScopedLegacyDisableV1
    _builtin_intent_type = CodingLegacyBuiltinIntentV1
    _builtin_ids = _BUILTINS
    _removable_builtin_ids = _REMOVABLE_BUILTINS
    _maximum_entries = _MAX_REMOVAL_BINDINGS
    _fence_shared_builtin_id = "coding.base"
    _fence_removal_operation = staticmethod(shared_coding_legacy_builtin_removal_operation_id)
    _removal_operation_prefix = "coding-legacy-local-remove:"


def admit_coding_removed_local_snapshot(
    lifecycle: CodingPluginLifecycleStateLayout,
    prepared: CodingPreBSnapshotPreparation,
    snapshot: PackageEpochCutoverSnapshotReceiptV1,
) -> None:
    """Check the entire old removal set before the first irreversible fence."""

    admit_legacy_removed_snapshot(
        prepared, snapshot, label="Coding", source_member=_PROJECTION_NAME,
        review_type=CodingLegacyRemovedReviewV1,
        operation_error=CodingLegacyOperationEvidenceError,
        inventory_reader=partial(_legacy_inventory_reader, lifecycle),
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
        label="Coding", source_member=_PROJECTION_NAME,
        review_type=CodingLegacyRemovedReviewV1,
        operation_error=CodingLegacyOperationEvidenceError,
        inventory_reader=partial(_legacy_inventory_reader, lifecycle),
        verify_sources=_source_projection.index_configured_local_sources,
    )


__all__ = [
    "CodingLegacyRemovedReviewEntryV1",
    "CodingLegacyRemovedReviewError",
    "CodingLegacyRemovedReviewV1",
    "admit_coding_removed_local_snapshot",
    "review_coding_first_b_removed_local",
]
