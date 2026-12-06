"""Retained review and first-fence acceptance values consumed by Package Product.

The historical format fixes the builtin IDs and original record identities.
The Coding binding still selects the source projection and authorizes adoption.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages.product_legacy_source_wheel import (
    LEGACY_SOURCE_WHEEL_FILENAME as _WHEEL_NAME,
)
from loushang.harness.sdk_surface import _restore_identity

from ._legacy_inventory import (
    LegacyBuiltinReviewRecord,
    LegacyDisabledReviewRecord,
    legacy_fence_removal_operation_id,
    legacy_review_scalar_schema,
)
from ._legacy_local_migration import (
    LegacyLocalAcceptance,
    LegacyLocalAcceptanceRecord,
    _AcceptanceLayoutT,
    _AcceptanceRuntimeT,
    _FirstAcceptanceEnvelope,
    _FirstAcceptanceJournal,
    _FirstAcceptancePosixDiagnostics,
    _FirstAcceptanceRecord,
    _ReadFirstReview,
)
from ._legacy_local_review import LegacyLocalReviewRecord, LegacyLocalReviews
from ._legacy_removed_review import LegacyRemovalEntryRecord, LegacyRemovalReviewRecord
from ._legacy_runtime import LegacyWorkspaceKind, _LegacyEpoch

# Original pre-B builtin identities used by inventory, review and Source reservation.
CODING_LEGACY_BUILTIN_IDS = frozenset(
    {"coding.base", "coding.lsp.default", "coding.arch.default"}
)


CodingLegacyWorkspaceKindV1 = LegacyWorkspaceKind


CodingSourceScopeV1 = Literal["global", "project"]


@dataclass(frozen=True, slots=True)
class CodingScopedLegacyDisableV1:
    scope: CodingSourceScopeV1
    plugin_id: str


@dataclass(frozen=True, slots=True)
class CodingLegacyWorkspaceClassificationV1:
    """Inventory only; neither Source nor Product admission follows from it."""

    kind: CodingLegacyWorkspaceKindV1
    disabled_plugins: tuple[CodingScopedLegacyDisableV1, ...]
    configured_source_keys: tuple[str, ...]
    lifecycle_members: tuple[str, ...]
    package_members: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CodingLegacySourceConfigurationV1:
    """Scope-preserving settings classification without consulting old roots."""

    disabled_plugins: tuple[CodingScopedLegacyDisableV1, ...]
    configured_source_keys: tuple[str, ...]


_MAX_REMOVAL_BINDINGS = 16


CodingLegacyInstalledState = Literal["installed_disabled", "installed_enabled"]


class CodingLegacyInventoryError(ValueError):
    """Old lock and desired authorities cannot be reconciled exactly."""


@dataclass(frozen=True, slots=True)
class CodingLegacyBuiltinIntentV1:
    plugin_id: str
    desired_state: CodingLegacyInstalledState


def shared_coding_legacy_builtin_removal_operation_id(
    first_fence_id: str, plugin_id: str
) -> str:
    """Use one tombstone across separately reviewed active local Installations."""
    return legacy_fence_removal_operation_id(
        first_fence_id,
        plugin_id,
        builtin_ids=CODING_LEGACY_BUILTIN_IDS,
        prefix="coding-legacy-builtin-remove:",
        domain="loushang.coding-legacy-builtin-removal/v1",
        invalid_identity="Coding legacy builtin removal identity is invalid",
    )


@compatibility_record
class CodingLegacyLocalAdoptionReviewV1(LegacyLocalReviewRecord):
    """Exact inputs to show an operator; this grants no publication authority."""

    desired_state: CodingLegacyInstalledState
    disabled_plugins: tuple[CodingScopedLegacyDisableV1, ...] = ()
    builtin_intent: tuple[CodingLegacyBuiltinIntentV1, ...] = ()
    removed_builtin_ids: tuple[str, ...] = ()
    configured_plugin_source_scope: str | None = None
    review_id: str = field(init=False)

    _review_label = "Coding legacy review"
    _wheel_name = _WHEEL_NAME
    _builtin_ids = CODING_LEGACY_BUILTIN_IDS
    _disable_type = CodingScopedLegacyDisableV1
    _builtin_intent_type = CodingLegacyBuiltinIntentV1

    _fence_removal_operation = staticmethod(
        shared_coding_legacy_builtin_removal_operation_id
    )


CodingLegacyLocalAdoptionReviewV1._schema = legacy_review_scalar_schema(
    CodingLegacyLocalAdoptionReviewV1,
    "disabled_plugins",
    "builtin_intent",
    "removed_builtin_ids",
    "configured_plugin_source_scope",
    "review_id",
)


_REMOVABLE_BUILTINS = CODING_LEGACY_BUILTIN_IDS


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
    _builtin_ids = CODING_LEGACY_BUILTIN_IDS
    _removable_builtin_ids = _REMOVABLE_BUILTINS
    _maximum_entries = _MAX_REMOVAL_BINDINGS
    _fence_shared_builtin_id = "coding.base"
    _fence_removal_operation = staticmethod(
        shared_coding_legacy_builtin_removal_operation_id
    )
    _removal_operation_prefix = "coding-legacy-local-remove:"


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
    _builtin_ids = CODING_LEGACY_BUILTIN_IDS
    _removable_builtin_ids = CODING_LEGACY_BUILTIN_IDS
    _builtin_intent_type = CodingLegacyBuiltinIntentV1

    _removal_operation_prefix = "coding-legacy-builtin-remove:"


CodingLegacyBuiltinOnlyReviewV1._schema = legacy_review_scalar_schema(
    CodingLegacyBuiltinOnlyReviewV1,
    "disabled_plugins",
    "builtin_intent",
    "removed_builtin_ids",
    "review_version",
    "review_id",
)


class CodingLegacyDisabledOnlyReviewError(ValueError):
    """The first-B snapshot cannot be treated as disabled-only input."""


@compatibility_record
class CodingLegacyDisabledOnlyReviewV1(LegacyDisabledReviewRecord):
    disabled_plugins: tuple[CodingScopedLegacyDisableV1, ...]
    review_version: Literal[1] = 1
    review_id: str = field(init=False)

    _disable_type = CodingScopedLegacyDisableV1
    _review_label = "Coding disabled-only review"


CodingLegacyDisabledOnlyReviewV1._schema = legacy_review_scalar_schema(
    CodingLegacyDisabledOnlyReviewV1, "disabled_plugins", "review_id"
)


class CodingLegacyDisabledOnlyAcceptanceError(RuntimeError):
    """The accepted review or its durable Product receipt is inconsistent."""


_POSIX_DIAGNOSTICS = _FirstAcceptancePosixDiagnostics(
    error_type=CodingLegacyDisabledOnlyAcceptanceError,
    read_label="Disabled-only Product",
    untouched_message="Disabled-only adoption requires an untouched Product Desired State",
)


_DISABLED_ACCEPTANCE_ENVELOPE = _FirstAcceptanceEnvelope(
    invalid_message="Invalid Coding disabled-only acceptance",
    invalid_code="coding_disabled_acceptance_invalid",
    version_error="Unsupported acceptance version",
    identity_error="Acceptance identity changed",
)


@compatibility_record
class CodingLegacyDisabledOnlyAcceptanceV1(
    _FirstAcceptanceRecord[CodingLegacyDisabledOnlyReviewV1]
):
    review: CodingLegacyDisabledOnlyReviewV1

    _envelope = _DISABLED_ACCEPTANCE_ENVELOPE
    _review_type = CodingLegacyDisabledOnlyReviewV1
    _review_required = "Coding disabled-only review is required"

    @classmethod
    def _check_review(cls, review: CodingLegacyDisabledOnlyReviewV1) -> None:
        if any(
            item.plugin_id not in CODING_LEGACY_BUILTIN_IDS
            for item in review.disabled_plugins
        ):
            raise CodingLegacyDisabledOnlyAcceptanceError(
                "Disabled-only adoption supports built-in Coding Plugins only"
            )


class CodingLegacyBuiltinOnlyAcceptanceError(RuntimeError):
    """The reviewed builtin-only Product acceptance is inconsistent."""


_BUILTIN_ACCEPTANCE_ENVELOPE = _FirstAcceptanceEnvelope(
    invalid_message="Invalid Coding builtin-only acceptance",
    invalid_code="coding_builtin_acceptance_invalid",
    version_error="Unsupported builtin-only acceptance version",
    identity_error="Builtin-only acceptance identity changed",
)


@compatibility_record
class CodingLegacyBuiltinOnlyAcceptanceV1(
    _FirstAcceptanceRecord[CodingLegacyBuiltinOnlyReviewV1]
):
    review: CodingLegacyBuiltinOnlyReviewV1

    _envelope = _BUILTIN_ACCEPTANCE_ENVELOPE
    _review_type = CodingLegacyBuiltinOnlyReviewV1
    _review_required = "Coding builtin-only review is required"


class CodingLegacyRemovedAcceptanceError(RuntimeError):
    """The accepted old removal does not match the frozen Product input."""


_REMOVED_ACCEPTANCE_ENVELOPE = _FirstAcceptanceEnvelope(
    invalid_message="Invalid Coding old removal acceptance",
    invalid_code="coding_removed_acceptance_invalid",
    version_error="Unsupported old removal acceptance version",
    identity_error="Old removal acceptance identity changed",
)


@compatibility_record
class CodingLegacyRemovedAcceptanceV1(
    _FirstAcceptanceRecord[CodingLegacyRemovedReviewV1]
):
    review: CodingLegacyRemovedReviewV1

    _envelope = _REMOVED_ACCEPTANCE_ENVELOPE
    _review_type = CodingLegacyRemovedReviewV1
    _review_required = "Old local removal review is required"


_ACCEPTANCE_LABEL = "Coding legacy local"


_ACCEPTANCE_CODEC_ERROR_CODE = "coding_legacy_local_acceptance_invalid"


class CodingLegacyLocalAcceptanceError(RuntimeError):
    """An operator review choice or its Product receipt is inconsistent."""


@compatibility_record
class CodingLegacyLocalAcceptanceV1(
    LegacyLocalAcceptanceRecord[CodingLegacyLocalAdoptionReviewV1]
):
    review: CodingLegacyLocalAdoptionReviewV1
    resource_kind: Literal["skill", "prompt", "theme"] = "skill"

    _label = _ACCEPTANCE_LABEL
    _review_type = CodingLegacyLocalAdoptionReviewV1
    _review_required = f"{_ACCEPTANCE_LABEL} review is required"
    _envelope = _FirstAcceptanceEnvelope(
        invalid_message=f"Invalid {_ACCEPTANCE_LABEL} acceptance",
        invalid_code=_ACCEPTANCE_CODEC_ERROR_CODE,
        version_error=f"Unsupported {_ACCEPTANCE_LABEL} acceptance version",
        identity_error=f"{_ACCEPTANCE_LABEL} acceptance identity changed",
    )

    @classmethod
    def _check_review(cls, review: CodingLegacyLocalAdoptionReviewV1) -> None:
        if any(
            item.plugin_id not in CODING_LEGACY_BUILTIN_IDS
            for item in review.disabled_plugins
        ):
            raise ValueError("Legacy local adoption supports built-in disables only")


def bind_coding_legacy_disabled_acceptance(
    review: _ReadFirstReview[
        _AcceptanceLayoutT, _AcceptanceRuntimeT, CodingLegacyDisabledOnlyReviewV1
    ],
    resolve_epoch: Callable[[_AcceptanceLayoutT], _LegacyEpoch],
) -> _FirstAcceptanceJournal[
    _AcceptanceLayoutT,
    _AcceptanceRuntimeT,
    CodingLegacyDisabledOnlyReviewV1,
    CodingLegacyDisabledOnlyAcceptanceV1,
]:
    return _FirstAcceptanceJournal(
        review=review,
        resolve_epoch=resolve_epoch,
        filename="legacy-disabled-acceptance.jsonl",
        record_type=CodingLegacyDisabledOnlyAcceptanceV1,
        error_type=CodingLegacyDisabledOnlyAcceptanceError,
        directory_label="Disabled-only Product state directory",
        posix=_POSIX_DIAGNOSTICS,
        changed_review="Disabled-only review ID changed",
        accept_conflict="Disabled-only Product acceptance conflicts with prior review",
        read_conflict="Disabled-only Product acceptance conflicts with first-B review",
        empty_is_missing=False,
    )


def bind_coding_legacy_builtin_acceptance(
    review: _ReadFirstReview[
        _AcceptanceLayoutT, _AcceptanceRuntimeT, CodingLegacyBuiltinOnlyReviewV1
    ],
    resolve_epoch: Callable[[_AcceptanceLayoutT], _LegacyEpoch],
    windows_receipts: WindowsPrivateReceiptIO,
) -> _FirstAcceptanceJournal[
    _AcceptanceLayoutT,
    _AcceptanceRuntimeT,
    CodingLegacyBuiltinOnlyReviewV1,
    CodingLegacyBuiltinOnlyAcceptanceV1,
]:
    return _FirstAcceptanceJournal(
        review=review,
        resolve_epoch=resolve_epoch,
        filename="legacy-builtin-acceptance.jsonl",
        record_type=CodingLegacyBuiltinOnlyAcceptanceV1,
        error_type=CodingLegacyBuiltinOnlyAcceptanceError,
        directory_label="Builtin-only Product state directory",
        posix=_POSIX_DIAGNOSTICS,
        changed_review="Builtin-only review ID changed",
        accept_conflict="Builtin-only acceptance conflicts with prior review",
        read_conflict="Builtin-only acceptance conflicts with first-B review",
        check_epoch_before_read=True,
        windows_receipts=windows_receipts,
        windows_untouched_message="Builtin-only adoption requires untouched Windows Product Desired State",
        check_replay_epoch=True,
    )


def bind_coding_legacy_removed_acceptance(
    review: _ReadFirstReview[
        _AcceptanceLayoutT, _AcceptanceRuntimeT, CodingLegacyRemovedReviewV1
    ],
    resolve_epoch: Callable[[_AcceptanceLayoutT], _LegacyEpoch],
) -> _FirstAcceptanceJournal[
    _AcceptanceLayoutT,
    _AcceptanceRuntimeT,
    CodingLegacyRemovedReviewV1,
    CodingLegacyRemovedAcceptanceV1,
]:
    return _FirstAcceptanceJournal(
        review=review,
        resolve_epoch=resolve_epoch,
        filename="legacy-removed-acceptance.jsonl",
        record_type=CodingLegacyRemovedAcceptanceV1,
        error_type=CodingLegacyRemovedAcceptanceError,
        directory_label="Old removal Product state directory",
        posix=_POSIX_DIAGNOSTICS,
        changed_review="Old removal review ID changed",
        accept_conflict="Old removal acceptance conflicts with prior review",
        read_conflict="Old removal acceptance conflicts with first-B review",
        postcheck="combined",
    )


def bind_coding_legacy_local_acceptance(
    reviews: LegacyLocalReviews[_AcceptanceLayoutT, CodingLegacyLocalAdoptionReviewV1],
    resolve_epoch: Callable[[_AcceptanceLayoutT], _LegacyEpoch],
) -> LegacyLocalAcceptance[
    _AcceptanceLayoutT, CodingLegacyLocalAdoptionReviewV1, CodingLegacyLocalAcceptanceV1
]:
    return LegacyLocalAcceptance(
        error_type=CodingLegacyLocalAcceptanceError,
        label=_ACCEPTANCE_LABEL,
        product_id="coding",
        record_type=CodingLegacyLocalAcceptanceV1,
        resolve_epoch=resolve_epoch,
        reviews=reviews,
    )


for _legacy_name, _records in {
    "legacy_classification": (
        CodingScopedLegacyDisableV1,
        CodingLegacyWorkspaceClassificationV1,
        CodingLegacySourceConfigurationV1,
    ),
    "legacy_installation_inventory": (
        CodingLegacyInventoryError,
        CodingLegacyBuiltinIntentV1,
    ),
    "legacy_review": (
        shared_coding_legacy_builtin_removal_operation_id,
        CodingLegacyLocalAdoptionReviewV1,
    ),
    "legacy_removed_review": (
        CodingLegacyRemovedReviewError,
        CodingLegacyRemovedReviewEntryV1,
        CodingLegacyRemovedReviewV1,
    ),
    "legacy_builtin_review": (
        CodingLegacyBuiltinOnlyReviewError,
        CodingLegacyBuiltinOnlyReviewV1,
    ),
    "legacy_disabled_review": (
        CodingLegacyDisabledOnlyReviewError,
        CodingLegacyDisabledOnlyReviewV1,
    ),
    "legacy_disabled_acceptance": (
        CodingLegacyDisabledOnlyAcceptanceError,
        CodingLegacyDisabledOnlyAcceptanceV1,
    ),
    "legacy_builtin_acceptance": (
        CodingLegacyBuiltinOnlyAcceptanceError,
        CodingLegacyBuiltinOnlyAcceptanceV1,
    ),
    "legacy_removed_acceptance": (
        CodingLegacyRemovedAcceptanceError,
        CodingLegacyRemovedAcceptanceV1,
    ),
    "legacy_local_acceptance": (
        CodingLegacyLocalAcceptanceError,
        CodingLegacyLocalAcceptanceV1,
    ),
}.items():
    _legacy_module = f"loushang.coding.package_{_legacy_name}"
    _seen: set[int] = set()
    for _record in _records:
        _restore_identity(_record, __name__, _legacy_module, _seen)
