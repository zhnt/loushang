"""Inventory evidence and review input contracts."""

from __future__ import annotations

import re
from collections.abc import Callable, Set
from typing import (
    Generic,
    Literal,
    NamedTuple,
    Protocol,
    TypeVar,
)

from loushang.harness.package_product.migration.binding_evidence import (
    LegacyLocalBindingEvidence,
)
from loushang.harness.package_product.migration.runtime import (
    _SnapshotPreparation,
)
from loushang.harness.package_product.sources.legacy import _BindingHead
from loushang.harness.plugin_management.journal_codecs import (
    PluginDesiredStateJournalTransition,
)
from loushang.harness.sdk_surface import _restore_module_identities

_InstalledState = Literal["installed_disabled", "installed_enabled"]

LEGACY_REVIEW_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
LEGACY_REVIEW_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,255}\Z")


_BindingT = TypeVar("_BindingT", bound=_BindingHead)
_BuiltinIntentT = TypeVar("_BuiltinIntentT")


class LegacyInventoryFacts(NamedTuple, Generic[_BindingT]):
    active_local: tuple[tuple[_BindingT, _InstalledState, str | None], ...]
    builtin_intent: tuple[tuple[str, _InstalledState], ...]
    removed_plugin_ids: tuple[str, ...]
    unselected_source_identities: tuple[str, ...]
    lockfile_digest: str | None

    def active_source_identities(self) -> tuple[str, ...]:
        return tuple(binding.source_identity for binding, _, _ in self.active_local)

    def active_local_position(self, plugin_id: str) -> int | None:
        return next(
            (i for i, (binding, _, _) in enumerate(self.active_local) if binding.plugin_id == plugin_id),
            None,
        )

    def builtin_intent_records(
        self, bind: Callable[[str, _InstalledState], _BuiltinIntentT],
    ) -> tuple[_BuiltinIntentT, ...]:
        return tuple(bind(*item) for item in self.builtin_intent)

    def require_builtin_only(
        self, *, desired_digest: str | None, removable_ids: Set[str], error: ValueError
    ) -> None:
        if (
            self.active_local
            or self.unselected_source_identities
            or self.lockfile_digest is not None
            or desired_digest is None
            or not (self.builtin_intent or self.removed_plugin_ids)
            or any(item not in removable_ids for item in self.removed_plugin_ids)
        ):
            raise error

    def reviewed_builtin_selections(
        self,
        intent_type: Callable[[str, _InstalledState], _BuiltinIntentT],
        removable_ids: Set[str],
    ) -> tuple[tuple[_BuiltinIntentT, ...], tuple[str, ...]]:
        return (
            self.builtin_intent_records(intent_type),
            tuple(item for item in self.removed_plugin_ids if item in removable_ids),
        )


class LegacyRemovedBinding(NamedTuple, Generic[_BindingT]):
    binding: _BindingT
    install_operation_id: str
    remove_operation_id: str
    head_operation_id: str
    head_transition_kind: Literal["install", "update"]


class LegacyInventoryEvidence(NamedTuple):
    first_fence_id: str
    snapshot_receipt_id: str
    inventory: LegacyInventoryFacts[LegacyLocalBindingEvidence]
    desired_journal_digest: str | None
    binding_heads: tuple[LegacyLocalBindingEvidence, ...]
    desired_transitions: tuple[PluginDesiredStateJournalTransition, ...]


class _LegacyScopedDisable(Protocol):
    def __init__(self, scope: Literal["global", "project"], plugin_id: str) -> None: ...

    @property
    def scope(self) -> str: ...

    @property
    def plugin_id(self) -> str: ...


class _LegacyReviewConfiguration(Protocol):
    @property
    def disabled_plugins(self) -> tuple[_LegacyScopedDisable, ...]: ...
    @property
    def configured_source_keys(self) -> tuple[str, ...]: ...


class _LegacyReviewWorkspaceConfiguration(_LegacyReviewConfiguration, Protocol):
    @property
    def kind(self) -> str: ...


class LegacyReviewPreparation(_SnapshotPreparation, Protocol):
    @property
    def legacy_classification(self) -> _LegacyReviewWorkspaceConfiguration: ...


class _LegacyReviewSource(Protocol):
    @property
    def classification(self) -> _LegacyReviewConfiguration: ...
    @property
    def projection_bytes(self) -> bytes: ...
    @property
    def projection_digest(self) -> str: ...


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._legacy_inventory"
)
