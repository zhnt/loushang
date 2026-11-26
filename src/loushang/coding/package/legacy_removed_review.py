"""Frozen review for old local Installations removed before Product cutover."""

from __future__ import annotations

import json as json
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path as Path

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product._legacy_removed_review import (
    LegacyRemovalEntryRecord,
    LegacyRemovalReviewRecord,
    LegacyRemovalSnapshot,
    review_legacy_removed_snapshot,
)
from loushang.harness.package_product._legacy_runtime import (
    guard_legacy_snapshot_admission,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)

from .legacy_classification import CodingScopedLegacyDisableV1
from .legacy_configured_source import _index_configured_sources
from .legacy_installation_inventory import (
    _BUILTINS,
    _MAX_REMOVAL_BINDINGS,
    CodingLegacyBuiltinIntentV1,
    CodingLegacyRemovedLocalInstallationV1,
    _legacy_inventory_reader,
)
from .legacy_operation_evidence import (
    CodingLegacyOperationEvidenceError as CodingLegacyOperationEvidenceError,
)
from .legacy_source_evidence import (
    _legacy_snapshot_review,
)
from .legacy_source_evidence import (
    read_coding_legacy_source_evidence as read_coding_legacy_source_evidence,
)
from .pre_b_snapshot import CodingPreBSnapshotPreparation
from .source_snapshot import _PROJECTION_NAME

_REMOVABLE_BUILTINS = _BUILTINS


class CodingLegacyRemovedReviewError(ValueError):
    """The old removal set cannot be reviewed for Product adoption."""


@dataclass(frozen=True, slots=True)
class CodingLegacyRemovedReviewEntryV1(LegacyRemovalEntryRecord):
    plugin_id: str
    source_identity: str
    content_digest: str
    manifest_digest: str
    dependency_lock_digest: str
    binding_digest: str
    install_operation_id: str
    remove_operation_id: str
    head_operation_id: str | None = None
    head_transition_kind: str | None = None

    _error_type = CodingLegacyRemovedReviewError

    @classmethod
    def from_evidence(
        cls, item: CodingLegacyRemovedLocalInstallationV1, *, review_version: int = 1
    ) -> CodingLegacyRemovedReviewEntryV1:
        return cls._from_removal_evidence(item, review_version=review_version)


@dataclass(frozen=True, slots=True)
class CodingLegacyRemovedReviewV1(LegacyRemovalReviewRecord):
    store_id: str
    namespace_id: str
    scope_id: str
    first_fence_id: str
    snapshot_receipt_id: str
    source_projection_digest: str
    lockfile_digest: str
    desired_journal_digest: str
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


def admit_coding_removed_local_snapshot(
    lifecycle: CodingPluginLifecycleStateLayout,
    prepared: CodingPreBSnapshotPreparation,
    snapshot: PackageEpochCutoverSnapshotReceiptV1,
) -> None:
    """Check the entire old removal set before the first irreversible fence."""

    with guard_legacy_snapshot_admission(
        "Coding removed local snapshot cannot be admitted before first fence",
        code="coding_legacy_removed_snapshot_refused",
    ):
        classification = prepared.legacy_classification
        capture = LegacyRemovalSnapshot.before_fence(
            prepared.owner,
            snapshot,
            eligible=classification.kind == "legacy_state"
            and not classification.configured_source_keys,
            source_member=_PROJECTION_NAME,
            review_error=CodingLegacyRemovedReviewError,
            operation_error=CodingLegacyOperationEvidenceError,
            label="Coding",
        )
        facts = capture.prove(
            inventory_reader=_legacy_inventory_reader(lifecycle),
            maximum_bindings=_MAX_REMOVAL_BINDINGS,
        )
        capture.require_supported_disables(classification.disabled_plugins, facts, builtin_ids=_BUILTINS)


def review_coding_first_b_removed_local(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: PackageProductPosixFencedRuntimeOwner,
    *,
    settings_manager: SettingsManager,
) -> CodingLegacyRemovedReviewV1:
    """Project one authenticated old removal set without Product mutation."""

    identity, source, facts, review_version, retained_roots = review_legacy_removed_snapshot(
        _legacy_snapshot_review(lifecycle, epoch_runtime, settings_manager),
        label="Coding", source_member=_PROJECTION_NAME,
        review_error=CodingLegacyRemovedReviewError,
        operation_error=CodingLegacyOperationEvidenceError,
        inventory_reader=partial(_legacy_inventory_reader, lifecycle),
        maximum_bindings=_MAX_REMOVAL_BINDINGS,
        verify_sources=_index_configured_sources,
    )
    return CodingLegacyRemovedReviewV1._from_verified_removals(
        identity,
        facts,
        scope_id=lifecycle.scope_id,
        source_projection_digest=source.projection_digest,
        disables=source.classification.disabled_plugins,
        review_version=review_version,
        retained_store_roots=retained_roots,
    )


__all__ = [
    "CodingLegacyRemovedReviewEntryV1",
    "CodingLegacyRemovedReviewError",
    "CodingLegacyRemovedReviewV1",
    "admit_coding_removed_local_snapshot",
    "review_coding_first_b_removed_local",
]
