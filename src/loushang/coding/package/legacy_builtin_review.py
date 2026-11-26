"""Frozen first-B review for old Coding builtin-only Desired State."""

from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path as Path

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product._legacy_inventory import (
    LegacyBuiltinReviewRecord,
    legacy_review_scalar_schema,
)
from loushang.harness.package_product._legacy_runtime import (
    guard_legacy_snapshot_admission,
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
from .legacy_source_evidence import (
    read_coding_legacy_source_evidence as read_coding_legacy_source_evidence,
)
from .pre_b_snapshot import CodingPreBSnapshotPreparation
from .source_snapshot import _PROJECTION_NAME

_REMOVABLE = _BUILTINS
_EXPECTED = {
    "binding_history": (),
    "source_configuration": (_PROJECTION_NAME,),
    "enablement_state": (),
    "lock_history": (),
    "store_bytes": (),
}


class CodingLegacyBuiltinOnlyReviewError(ValueError):
    """The frozen old snapshot cannot become a builtin-only Product review."""


@dataclass(frozen=True, slots=True)
class CodingLegacyBuiltinOnlyReviewV1(LegacyBuiltinReviewRecord):
    store_id: str
    namespace_id: str
    scope_id: str
    first_fence_id: str
    snapshot_receipt_id: str
    source_projection_digest: str
    desired_journal_digest: str
    disabled_plugins: tuple[CodingScopedLegacyDisableV1, ...]
    builtin_intent: tuple[CodingLegacyBuiltinIntentV1, ...]
    removed_builtin_ids: tuple[str, ...]
    review_version: int = 1
    review_id: str = field(init=False)

    _disable_type = CodingScopedLegacyDisableV1
    _error_type = CodingLegacyBuiltinOnlyReviewError
    _builtin_ids = _BUILTINS
    _removable_builtin_ids = _REMOVABLE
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

    with guard_legacy_snapshot_admission(
        "Coding builtin-only snapshot cannot be admitted before first fence",
        code="coding_legacy_builtin_snapshot_refused",
    ):
        classification = prepared.legacy_classification
        if (
            classification.kind != "legacy_state"
            or classification.configured_source_keys
            or any(
                item.plugin_id not in _BUILTINS
                for item in classification.disabled_plugins
            )
        ):
            raise CodingLegacyBuiltinOnlyReviewError(
                "Coding old snapshot is not builtin-only"
            )
        _legacy_inventory_reader(lifecycle).read_builtin_admission(
            prepared.owner,
            snapshot,
            expected=_EXPECTED,
            removable_ids=_REMOVABLE,
            review_error=CodingLegacyBuiltinOnlyReviewError,
        )


def review_coding_first_b_builtin_only(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: CodingFencedEpochRuntime,
    *,
    settings_manager: SettingsManager,
) -> CodingLegacyBuiltinOnlyReviewV1:
    """Review only the authenticated snapshot and exact old builtin intent."""

    identity, source, evidence = _legacy_snapshot_review(
        lifecycle, epoch_runtime, settings_manager
    ).builtin_only(
        label="Coding", expected=_EXPECTED, removable_ids=_REMOVABLE,
        review_error=CodingLegacyBuiltinOnlyReviewError,
        operation_error=CodingLegacyOperationEvidenceError,
        read_inventory=lambda: _legacy_inventory_query(lifecycle, epoch_runtime)(),
    )
    return CodingLegacyBuiltinOnlyReviewV1._from_verified_inventory(
        identity,
        evidence,
        scope_id=lifecycle.scope_id,
        source_projection_digest=source.projection_digest,
        disables=source.classification.disabled_plugins,
    )


__all__ = [
    "CodingLegacyBuiltinOnlyReviewError",
    "CodingLegacyBuiltinOnlyReviewV1",
    "admit_coding_builtin_only_snapshot",
    "review_coding_first_b_builtin_only",
]
