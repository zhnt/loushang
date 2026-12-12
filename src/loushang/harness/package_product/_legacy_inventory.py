"""Authenticate legacy inventory facts and shared review values."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence, Set
from dataclasses import dataclass, fields
from functools import partial
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Generic,
    Literal,
    NamedTuple,
    Protocol,
    Self,
    TypeVar,
)

from loushang.harness.package_product._legacy_binding_evidence import (
    LEGACY_BINDING_LOCK_NAME,
    LegacyLocalBindingEvidence,
    decode_legacy_local_binding_heads,
    read_legacy_binding_lock,
    read_required_legacy_binding_lock,
)
from loushang.harness.package_product._legacy_management_evidence import (
    classify_management_members,
    decode_legacy_desired_evidence,
    read_legacy_desired_journal,
    read_settled_management_history,
    require_captured_package_lock_marker,
)
from loushang.harness.package_product._legacy_runtime import (
    LEGACY_PRODUCT_STATE_DOMAINS,
    LegacyPluginLifecycleLayout,
    LegacyReviewFenceIdentity,
    _FencedRuntime,
    _LegacyFirstSnapshot,
    _SnapshotPreparation,
    guard_legacy_snapshot_admission,
    legacy_review_fence_identity,
    require_legacy_snapshot_members,
)
from loushang.harness.plugin_management.journal_codecs import (
    PluginDesiredStateJournalTransition,
)
from loushang.harness.plugin_management.ledger import PluginDesiredStateSnapshotV1
from loushang.harness.plugin_management.records import PluginPackageRevisionRefV1
from loushang.harness.plugin_management.retirement import (
    inspect_removed_installation_epoch,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    RecordField,
    RecordSchema,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.resources.packages.product_legacy_source_wheel import (
    _LegacyWheelCapture,
    _reacquire_legacy_local_plugin_wheel,
)
from loushang.harness.resources.packages.product_pre_b_snapshot import (
    PackageProductPreBSnapshotOwner,
)
from loushang.harness.resources.packages.product_windows_pre_b_snapshot import (
    PackageProductWindowsPreBSnapshotOwner,
)
from loushang.harness.resources.plugins.dependencies import PluginDependencyClosureLock

_InstalledState = Literal["installed_disabled", "installed_enabled"]

LEGACY_REVIEW_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
LEGACY_REVIEW_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,255}\Z")


class _BindingHead(Protocol):
    @property
    def plugin_id(self) -> str: ...
    @property
    def source_identity(self) -> str: ...
    @property
    def lockfile_digest(self) -> str: ...
    @property
    def content_digest(self) -> str: ...

    @property
    def manifest_digest(self) -> str: ...

    @property
    def binding_digest(self) -> str: ...
    @property
    def dependency_lock(self) -> PluginDependencyClosureLock: ...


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


_LegacySourceT = TypeVar("_LegacySourceT", bound=_LegacyReviewSource)
_BuiltinReviewT = TypeVar("_BuiltinReviewT", bound="LegacyBuiltinReviewRecord")
_DisabledReviewT = TypeVar("_DisabledReviewT", bound="LegacyDisabledReviewRecord")


class _LegacyReviewSettings(Protocol):
    @property
    def global_settings_path(self) -> Path | None: ...
    @property
    def project_settings_path(self) -> Path | None: ...


@dataclass(frozen=True, slots=True)
class LegacySnapshotReview(Generic[_LegacySourceT]):
    """Verify the immutable pre-fence inputs under their original Product owner."""

    epoch: _FencedRuntime
    settings: _LegacyReviewSettings
    open_snapshot: Callable[[], _LegacyFirstSnapshot]
    read_source: Callable[[_LegacyFirstSnapshot, tuple[Path, Path]], _LegacySourceT]
    read_scope_id: Callable[[], str]
    label: str
    source_member: str
    inventory_reader: Callable[[], LegacyInventoryReader]
    operation_error: type[ValueError]
    verify_sources: Callable[[object, tuple[str, ...]], object]

    def settings_paths(self) -> tuple[Path | None, Path | None]:
        return self.settings.global_settings_path, self.settings.project_settings_path

    @staticmethod
    def require_settings_paths(
        paths: tuple[Path | None, Path | None], *, invalid: ValueError
    ) -> tuple[Path, Path]:
        global_path, project_path = paths
        if not isinstance(global_path, Path) or not isinstance(project_path, Path):
            raise invalid
        return global_path, project_path

    def disabled_only(
        self, *, review_error: type[ValueError],
        review_type: type[_DisabledReviewT],
    ) -> _DisabledReviewT:
        label = self.label
        paths = self.require_settings_paths(
            self.settings_paths(), invalid=review_error(f"{label} legacy settings paths are unavailable")
        )
        identity = legacy_review_fence_identity(
            self.epoch, missing=review_error(f"{label} first-B fence is unavailable")
        )
        reader = self.open_snapshot()
        source = self.read_source(reader, paths)
        if not source.classification.disabled_plugins or source.classification.configured_source_keys:
            raise review_error(f"{label} first-B snapshot is not disabled-only")
        require_legacy_snapshot_members(
            reader.list_members,
            dict.fromkeys(LEGACY_PRODUCT_STATE_DOMAINS, ()),
            error=review_error(f"{label} first-B snapshot contains old Plugin state"),
        )
        self.epoch.assert_current()
        create: Callable[..., _DisabledReviewT] = review_type
        return create(
            **identity, scope_id=self.read_scope_id(),
            source_projection_digest=source.projection_digest,
            disabled_plugins=source.classification.disabled_plugins,
        )

    def builtin_only(
        self,
        *,
        review_type: type[_BuiltinReviewT],
    ) -> _BuiltinReviewT:
        label = self.label
        review_error = review_type._error_type
        paths = self.settings_paths()
        identity = legacy_review_fence_identity(
            self.epoch, missing=review_error(f"{label} first-B fence is missing")
        )
        verified_paths = self.require_settings_paths(
            paths, invalid=review_error(f"{label} legacy settings paths are unavailable")
        )
        reader = self.open_snapshot()
        classify_legacy_builtin_snapshot(
            reader.list_members,
            _builtin_snapshot_members(self.source_member),
            shape_error=review_error(f"{label} first-B snapshot is not builtin-only"),
            operation_error=self.operation_error,
            label=label,
        )
        source = self.read_source(reader, verified_paths)
        if source.classification.configured_source_keys:
            raise review_error(f"{label} first-B snapshot has configured Sources")
        self.epoch.assert_current()
        evidence = self.inventory_reader().read(reader)
        evidence.inventory.require_builtin_only(
            desired_digest=evidence.desired_journal_digest,
            removable_ids=review_type._removable_builtin_ids,
            error=review_error(f"{label} old Desired State is not builtin-only"),
        )
        self.epoch.assert_current()
        return review_type._from_verified_inventory(
            identity, evidence, scope_id=self.read_scope_id(),
            source_projection_digest=source.projection_digest,
            disables=source.classification.disabled_plugins,
        )


class _LegacyBuiltinIntent(Protocol):
    def __init__(
        self,
        plugin_id: str,
        desired_state: _InstalledState,
    ) -> None: ...

    @property
    def plugin_id(self) -> str: ...

    @property
    def desired_state(self) -> str: ...


def legacy_review_scalar_schema(record_type: type, *excluded: str) -> RecordSchema:
    names = (member.name for member in fields(record_type) if member.name not in excluded)
    return RecordSchema(lambda value: value, tuple(RecordField(name) for name in names))


def legacy_record_digest(document: dict[str, object]) -> str:
    return sha256(canonical_json_bytes(document)).hexdigest()


def legacy_operation_digest(*parts: str) -> str:
    """Encode the deployed NUL-separated identity of an old replay operation."""
    return sha256("\0".join(f"{part}" for part in parts).encode()).hexdigest()


def legacy_fence_removal_operation_id(
    first_fence_id: str,
    plugin_id: str,
    *,
    builtin_ids: frozenset[str],
    prefix: str,
    domain: str,
    invalid_identity: str,
) -> str:
    """Share a tombstone across independently reviewed installations."""
    if (
        not isinstance(first_fence_id, str)
        or LEGACY_REVIEW_DIGEST.fullmatch(first_fence_id) is None
        or plugin_id not in builtin_ids
    ):
        raise ValueError(invalid_identity)
    return prefix + legacy_operation_digest(domain, first_fence_id, plugin_id)


class LegacyReviewWireSelections(NamedTuple):
    disabled: list[dict[str, Any]]
    intent: list[dict[str, Any]]
    removed: list[str]

    @classmethod
    def read(
        cls,
        document: dict[str, Any],
        *,
        required: bool,
        disabled_error: ValueError,
        intent_error: ValueError,
        removed_error: ValueError,
    ) -> LegacyReviewWireSelections:
        """Read required builtin lists or local lists omitted when empty."""

        def plugin_id_is_text(value: object) -> bool:
            return type(value) is str if required else isinstance(value, str)

        def desired_state_is_valid(value: object) -> bool:
            if required:
                return value in ("installed_disabled", "installed_enabled")
            return type(value) is str

        disabled = read_legacy_disabled_plugins(
            _review_wire_list(document, "disabledPlugins", required, disabled_error),
            plugin_id_is_text=plugin_id_is_text,
            error=disabled_error,
        )
        intent = _review_wire_list(document, "builtinIntent", required, intent_error)
        if any(
            type(item) is not dict
            or set(item) != {"pluginId", "desiredState"}
            or type(item["pluginId"]) is not str
            or not desired_state_is_valid(item["desiredState"])
            for item in intent
        ):
            raise intent_error
        removed = _review_wire_list(document, "removedBuiltinIds", required, removed_error)
        if any(type(item) is not str for item in removed):
            raise removed_error
        return cls(disabled, intent, removed)

    def decode(
        self,
        disable_type: type[_LegacyScopedDisable],
        intent_type: type[_LegacyBuiltinIntent],
    ) -> dict[str, object]:
        return {
            "disabled_plugins": tuple(
                disable_type(item["scope"], item["pluginId"]) for item in self.disabled
            ),
            "builtin_intent": tuple(
                intent_type(item["pluginId"], item["desiredState"]) for item in self.intent
            ),
            "removed_builtin_ids": tuple(self.removed),
        }


def _review_wire_list(
    document: dict[str, Any], key: str, required: bool, error: ValueError
) -> list[Any]:
    value = document[key] if required else document.get(key, [])
    if not isinstance(value, list) or (not required and key in document and not value):
        raise error
    return value


def read_legacy_disabled_plugins(
    value: object, *, plugin_id_is_text: Callable[[object], bool], error: ValueError,
) -> list[dict[str, Any]]:
    if not isinstance(value, list) or any(
        type(item) is not dict
        or set(item) != {"scope", "pluginId"}
        or item["scope"] not in ("global", "project")
        or not plugin_id_is_text(item["pluginId"])
        for item in value
    ):
        raise error
    return value


def legacy_disabled_plugins_wire(
    disables: Sequence[_LegacyScopedDisable],
) -> list[dict[str, str]]:
    return [{"scope": item.scope, "pluginId": item.plugin_id} for item in disables]


def legacy_review_selection_wire(
    disables: Sequence[_LegacyScopedDisable],
    builtin_intent: Sequence[_LegacyBuiltinIntent],
    removed_builtin_ids: Sequence[str],
    *,
    include_empty: bool,
) -> dict[str, object]:
    document: dict[str, object] = {}
    if include_empty or disables:
        document["disabledPlugins"] = legacy_disabled_plugins_wire(disables)
    if include_empty or builtin_intent:
        document["builtinIntent"] = [
            {"pluginId": item.plugin_id, "desiredState": item.desired_state}
            for item in builtin_intent
        ]
    if include_empty or removed_builtin_ids:
        document["removedBuiltinIds"] = list(removed_builtin_ids)
    return document


def valid_legacy_disable_selections(
    disables: Sequence[_LegacyScopedDisable],
    disable_type: type[_LegacyScopedDisable],
    *,
    supported_id: Callable[[str], object] = LEGACY_REVIEW_ID.fullmatch,
) -> bool:
    return not any(
        not isinstance(item, disable_type)
        or item.scope not in ("global", "project")
        or not supported_id(item.plugin_id)
        for item in disables
    ) and len({(item.scope, item.plugin_id) for item in disables}) == len(disables)


def valid_legacy_builtin_intent(
    intent: Sequence[_LegacyBuiltinIntent],
    builtin_ids: frozenset[str],
    *,
    intent_type: type[_LegacyBuiltinIntent],
) -> bool:
    return not any(
        not isinstance(item, intent_type)
        or item.plugin_id not in builtin_ids
        or item.desired_state not in ("installed_disabled", "installed_enabled")
        for item in intent
    ) and tuple(item.plugin_id for item in intent) == tuple(
        sorted({item.plugin_id for item in intent})
    )


@dataclass(frozen=True, init=False, repr=False, eq=False)
class _LegacyFencedReviewRecord:
    """Share the identity seal for the nominal first-fence review records."""

    __slots__ = ()
    _schema: ClassVar[RecordSchema]
    _disable_type: ClassVar[type[_LegacyScopedDisable]]
    store_id: str
    namespace_id: str
    scope_id: str
    first_fence_id: str
    snapshot_receipt_id: str

    if TYPE_CHECKING:
        @property
        def disabled_plugins(self) -> tuple[_LegacyScopedDisable, ...]: ...
        @property
        def review_id(self) -> str: ...

    def _seal_review(self, identity: dict[str, object]) -> None:
        object.__setattr__(self, "review_id", legacy_record_digest(identity))

    def reviewed_disabled_ids(
        self, builtin_intent: Sequence[_LegacyBuiltinIntent] = ()
    ) -> set[str]:
        """Combine explicit settings disables and disabled builtin history."""
        disabled = {item.plugin_id for item in self.disabled_plugins}
        disabled.update(
            item.plugin_id
            for item in builtin_intent
            if item.desired_state == "installed_disabled"
        )
        return disabled

    def _selection_identity(
        self,
        builtin_intent: Sequence[_LegacyBuiltinIntent],
        removed_builtin_ids: Sequence[str],
        *,
        include_empty: bool = True,
    ) -> dict[str, object]:
        identity = self._schema.encode(self)
        identity.update(
            legacy_review_selection_wire(
                self.disabled_plugins, builtin_intent, removed_builtin_ids,
                include_empty=include_empty,
            )
        )
        return identity

    def _identity(self) -> dict[str, object]:
        raise NotImplementedError

    def to_dict(self) -> dict[str, object]:
        return {**self._identity(), "reviewId": self.review_id}


@dataclass(frozen=True, init=False, repr=False, eq=False)
class LegacySourceReviewRecord(_LegacyFencedReviewRecord):
    """Bind a settings review to the authenticated first-fence projection."""

    __slots__ = ()
    source_projection_digest: str


class LegacyDisabledReviewRecord(LegacySourceReviewRecord):
    """Decode the historical settings-only review and verify its exact identity."""

    __slots__ = ()
    _review_label: ClassVar[str]

    if TYPE_CHECKING:
        review_version: int

    def __post_init__(self) -> None:
        if not self.disabled_plugins:
            raise ValueError("Disabled-only review requires scoped disabled Plugins")
        if self.review_version != 1:
            raise ValueError("Unsupported disabled-only review version")
        self._seal_review(self._identity_dict())

    def _identity_dict(self) -> dict[str, object]:
        return {
            **self._schema.encode(self),
            "disabledPlugins": legacy_disabled_plugins_wire(self.disabled_plugins),
        }

    def to_dict(self) -> dict[str, object]:
        return {"reviewId": self.review_id, **self._identity_dict()}

    @classmethod
    def from_dict(cls, value: object) -> Self:
        label = cls._review_label
        if type(value) is not dict or set(value) != cls._schema.keys | {
            "reviewId", "disabledPlugins",
        }:
            raise ValueError(f"{label} record is invalid")
        disabled = read_legacy_disabled_plugins(
            value["disabledPlugins"],
            plugin_id_is_text=lambda item: isinstance(item, str) and bool(item),
            error=ValueError(f"{label} entries are invalid"),
        )
        for name in (
            "namespaceId", "firstFenceId", "snapshotReceiptId",
            "sourceProjectionDigest", "reviewId",
        ):
            if not isinstance(value[name], str) or LEGACY_REVIEW_DIGEST.fullmatch(value[name]) is None:
                raise ValueError(f"{label} digest is invalid")
        for name in ("storeId", "scopeId"):
            if not isinstance(value[name], str) or not value[name]:
                raise ValueError(f"{label} authority is invalid")
        if type(value["reviewVersion"]) is not int or value["reviewVersion"] != 1:
            raise ValueError(f"{label} version is invalid")
        if len({(item["scope"], item["pluginId"]) for item in disabled}) != len(disabled):
            raise ValueError(f"{label} entries are duplicated")
        scalar_fields: dict[str, object] = cls._schema.decode(dict, value)
        del scalar_fields["review_version"]
        create: Callable[..., Self] = cls
        review = create(
            **scalar_fields,
            disabled_plugins=tuple(
                cls._disable_type(item["scope"], item["pluginId"]) for item in disabled
            ),
        )
        if review.review_id != value["reviewId"]:
            raise ValueError(f"{label} identity changed")
        return review


@dataclass(frozen=True, init=False, repr=False, eq=False)
class LegacyBuiltinReviewRecord(LegacySourceReviewRecord):
    """Validate and encode historical builtin intent with Product-supplied IDs."""

    __slots__ = ()
    _error_type: ClassVar[type[ValueError]]
    _builtin_ids: ClassVar[frozenset[str]]
    _removable_builtin_ids: ClassVar[frozenset[str]]
    _builtin_intent_type: ClassVar[type[_LegacyBuiltinIntent]]
    _removal_operation_prefix: ClassVar[str]
    desired_journal_digest: str

    if TYPE_CHECKING:
        @property
        def builtin_intent(self) -> tuple[_LegacyBuiltinIntent, ...]: ...
        @property
        def removed_builtin_ids(self) -> tuple[str, ...]: ...
        @property
        def review_version(self) -> int: ...

    def removed_builtin_operation_id(self, plugin_id: str) -> str:
        if plugin_id not in self.removed_builtin_ids:
            raise ValueError("Builtin removal is not reviewed")
        return self._removal_operation_prefix + legacy_operation_digest(
            self.store_id, self.review_id, plugin_id
        )

    @classmethod
    def _from_verified_inventory(
        cls,
        identity: LegacyReviewFenceIdentity,
        evidence: LegacyInventoryEvidence,
        *,
        scope_id: str,
        source_projection_digest: str,
        disables: tuple[_LegacyScopedDisable, ...],
    ) -> Self:
        intent, removed = evidence.inventory.reviewed_builtin_selections(
            cls._builtin_intent_type, cls._removable_builtin_ids
        )
        create: Callable[..., Self] = cls
        return create(
            **identity,
            scope_id=scope_id,
            source_projection_digest=source_projection_digest,
            desired_journal_digest=evidence.desired_journal_digest or "",
            disabled_plugins=disables,
            builtin_intent=intent,
            removed_builtin_ids=removed,
        )

    def __post_init__(self) -> None:
        if (
            type(self.store_id) is not str
            or not self.store_id
            or type(self.scope_id) is not str
            or not self.scope_id.startswith("workspace:")
            or type(self.review_version) is not int
            or self.review_version != 1
            or type(self.disabled_plugins) is not tuple
            or type(self.builtin_intent) is not tuple
            or type(self.removed_builtin_ids) is not tuple
            or any(
                not isinstance(value, str)
                or len(value) != 64
                or any(char not in "0123456789abcdef" for char in value)
                for value in (
                    self.namespace_id,
                    self.first_fence_id,
                    self.snapshot_receipt_id,
                    self.source_projection_digest,
                    self.desired_journal_digest,
                )
            )
            or not valid_legacy_disable_selections(
                self.disabled_plugins, self._disable_type,
                supported_id=self._builtin_ids.__contains__,
            )
            or not valid_legacy_builtin_intent(
                self.builtin_intent, self._builtin_ids, intent_type=self._builtin_intent_type
            )
            or self.removed_builtin_ids != tuple(sorted(set(self.removed_builtin_ids)))
            or any(item not in self._removable_builtin_ids for item in self.removed_builtin_ids)
            or set(self.removed_builtin_ids).intersection(
                item.plugin_id for item in self.builtin_intent
            )
            or not (self.builtin_intent or self.removed_builtin_ids)
        ):
            raise self._error_type("Builtin-only review is invalid")
        self._seal_review(self._identity())

    def _identity(self) -> dict[str, object]:
        identity = self._selection_identity(self.builtin_intent, self.removed_builtin_ids)
        identity["reviewVersion"] = self.review_version
        return identity

    @classmethod
    def from_dict(cls, value: object) -> Self:
        expected = cls._schema.keys | {
            "reviewId", "reviewVersion", "removedBuiltinIds",
            "builtinIntent", "disabledPlugins",
        }
        if type(value) is not dict or set(value) != expected:
            raise cls._error_type("Builtin-only review record is invalid")
        error = cls._error_type("Builtin-only review entries are invalid")
        selections = LegacyReviewWireSelections.read(
            value, required=True, disabled_error=error, intent_error=error, removed_error=error,
        )
        create: Callable[..., Self] = cls
        try:
            review = create(
                **cls._schema.decode(dict, value),
                **selections.decode(cls._disable_type, cls._builtin_intent_type),
                review_version=value["reviewVersion"],
            )
        except (TypeError, ValueError, KeyError) as exc:
            raise cls._error_type("Builtin-only review record is invalid") from exc
        if review.review_id != value["reviewId"]:
            raise cls._error_type("Builtin-only review identity changed")
        return review


def _builtin_snapshot_members(source_member: str) -> dict[str, tuple[str, ...]]:
    return {
        "binding_history": (),
        "source_configuration": (source_member,),
        "enablement_state": (),
        "lock_history": (),
        "store_bytes": (),
    }


def admit_legacy_builtin_snapshot(
    prepared: LegacyReviewPreparation,
    snapshot: PackageEpochCutoverSnapshotReceiptV1,
    *,
    label: str,
    source_member: str,
    inventory_reader: Callable[[], LegacyInventoryReader],
    review_type: type[LegacyBuiltinReviewRecord],
    refusal_code: str,
) -> None:
    """Check frozen builtin-only evidence before publishing the first fence."""
    with guard_legacy_snapshot_admission(
        f"{label} builtin-only snapshot cannot be admitted before first fence",
        code=refusal_code,
    ):
        classification = prepared.legacy_classification
        if (
            classification.kind != "legacy_state"
            or classification.configured_source_keys
            or any(
                item.plugin_id not in review_type._builtin_ids
                for item in classification.disabled_plugins
            )
        ):
            raise review_type._error_type(f"{label} old snapshot is not builtin-only")
        inventory_reader().read_builtin_admission(
            prepared.owner,
            snapshot,
            expected=_builtin_snapshot_members(source_member),
            removable_ids=review_type._removable_builtin_ids,
            review_error=review_type._error_type,
        )


def classify_legacy_builtin_snapshot(
    list_members: Callable[..., tuple[str, ...] | None],
    expected: Mapping[str, tuple[str, ...]],
    *,
    shape_error: Exception,
    operation_error: type[ValueError],
    label: str,
) -> bool:
    require_legacy_snapshot_members(list_members, expected, error=shape_error)
    return classify_management_members(
        desired_members=list_members(domain="desired_state") or (),
        instance_members=list_members(domain="instance_state") or (),
        lock_members=(),
        has_binding=False,
        allow_retirement=False,
        allow_retired_runtime=False,
        error_type=operation_error,
        label=f"{label} old",
    )


@dataclass(frozen=True, slots=True)
class LegacyInventoryReader:
    """Read and classify the Product's authenticated legacy Installation inventory."""

    layout: LegacyPluginLifecycleLayout
    product_id: str
    builtin_ids: Set[str]
    inventory_error: type[ValueError]
    lock_error: type[ValueError]
    desired_error: type[ValueError]
    operation_error: type[ValueError]
    instance_error: type[ValueError]
    label: str

    def classify_members(
        self,
        desired: tuple[str, ...],
        instance: tuple[str, ...],
        locks: tuple[str, ...],
        *,
        has_binding: bool,
    ) -> bool:
        return classify_management_members(
            desired_members=desired,
            instance_members=instance,
            lock_members=locks,
            has_binding=has_binding,
            allow_retirement=has_binding,
            allow_retired_runtime=has_binding,
            error_type=self.operation_error,
            label=f"{self.label} old",
        )

    def decode_binding_heads(
        self, raw: bytes
    ) -> tuple[LegacyLocalBindingEvidence, ...]:
        return decode_legacy_local_binding_heads(
            raw,
            error_type=self.lock_error,
            label=f"{self.label} legacy",
        )

    def decode_desired(
        self, raw: bytes
    ) -> tuple[
        PluginDesiredStateSnapshotV1,
        str,
        tuple[PluginDesiredStateJournalTransition, ...],
    ]:
        return decode_legacy_desired_evidence(
            raw,
            layout=self.layout,
            product_id=self.product_id,
            error_type=self.desired_error,
            label=f"{self.label} legacy",
        )

    def classify(
        self,
        bindings: tuple[LegacyLocalBindingEvidence, ...],
        desired: PluginDesiredStateSnapshotV1 | None,
    ) -> LegacyInventoryFacts[LegacyLocalBindingEvidence]:
        return classify_legacy_installations(
            bindings,
            desired,
            product_id=self.product_id,
            scope_id=self.layout.scope_id,
            builtin_ids=self.builtin_ids,
            error_type=self.inventory_error,
            label=f"{self.label} legacy",
        )

    def prove_removals(
        self,
        bindings: tuple[_BindingT, ...],
        transitions: tuple[PluginDesiredStateJournalTransition, ...],
        inventory: LegacyInventoryFacts[_BindingT],
        *,
        maximum_bindings: int,
    ) -> tuple[LegacyRemovedBinding[_BindingT], ...]:
        return prove_removed_legacy_bindings(
            bindings, transitions, inventory=inventory, builtin_ids=self.builtin_ids,
            maximum_bindings=maximum_bindings, error_type=self.inventory_error,
            label=f"{self.label} old local removal",
        )

    def check_management_history(
        self,
        read: Callable[..., bytes | None],
        desired: PluginDesiredStateSnapshotV1,
        transitions: tuple[PluginDesiredStateJournalTransition, ...],
        *,
        instance_members: tuple[str, ...],
        builtin_admission_error: type[ValueError] | None = None,
        before_data_cutover: bool = False,
    ) -> None:
        """Verify the same journals on reopened inventory and both admission routes."""
        label = f"{self.label} old"
        diagnostic_label = "Legacy" if before_data_cutover else label
        operations_missing = (
            f"{diagnostic_label} management operation journal is missing"
            if builtin_admission_error is None
            else f"{diagnostic_label} management operations are missing"
        )
        instance_evidence = "Instance evidence" if before_data_cutover else "Instance runtime evidence"
        read_settled_management_history(
            read,
            layout=self.layout,
            instance_members=instance_members,
            desired_snapshot=desired,
            desired_transitions=transitions,
            error_type=ValueError if before_data_cutover else builtin_admission_error or self.inventory_error,
            missing_messages=(
                operations_missing,
                f"{diagnostic_label} retirement journals are missing",
                f"{diagnostic_label} {instance_evidence} is missing",
            ),
            operation_error=self.operation_error,
            operation_label=label,
            instance_error=builtin_admission_error or self.instance_error,
            lock_changed_message=f"{diagnostic_label} management lock changed",
        )

    def read_builtin_admission(
        self,
        owner: PackageProductPreBSnapshotOwner | PackageProductWindowsPreBSnapshotOwner,
        snapshot: PackageEpochCutoverSnapshotReceiptV1,
        *,
        expected: Mapping[str, tuple[str, ...]],
        removable_ids: Set[str],
        review_error: type[ValueError],
    ) -> None:
        """Check exact builtin Desired and management evidence before the first fence."""
        receipt_id = snapshot.receipt_id
        evidence = owner.snapshot(receipt_id)
        shape_error = review_error(f"{self.label} old snapshot is not builtin-only")
        if evidence is None or evidence.snapshot != snapshot:
            raise shape_error
        has_operations = classify_legacy_builtin_snapshot(
            partial(owner.list_domain_members, receipt_id),
            expected,
            shape_error=shape_error,
            operation_error=self.operation_error,
            label=self.label,
        )
        read = partial(owner.read_regular_member, receipt_id)
        raw = read_legacy_desired_journal(read, bounded=False)
        if raw is None:
            raise review_error(f"{self.label} old Desired State is missing")
        desired, digest, transitions = self.decode_desired(raw)
        if has_operations:
            self.check_management_history(
                read, desired, transitions, instance_members=(),
                builtin_admission_error=review_error,
            )
        self.classify((), desired).require_builtin_only(
            desired_digest=digest,
            removable_ids=removable_ids,
            error=review_error(f"{self.label} old Desired State is not builtin-only"),
        )

    def read(self, reader: _LegacyFirstSnapshot) -> LegacyInventoryEvidence:
        """Join first-fence facts using only immutable snapshot read authority."""
        binding_members = reader.list_members(domain="binding_history")
        if binding_members not in ((), (LEGACY_BINDING_LOCK_NAME,)):
            raise self.inventory_error(
                f"{self.label} legacy binding members are ambiguous"
            )
        if not binding_members and any(
            reader.list_members(domain=domain)
            for domain in ("store_bytes", "enablement_state")
        ):
            raise self.inventory_error(
                f"{self.label} legacy state without a binding lock is unsupported"
            )
        bindings: tuple[LegacyLocalBindingEvidence, ...] = ()
        if binding_members:
            lock = read_required_legacy_binding_lock(
                reader.read_required_member, error_type=self.lock_error, label=f"{self.label} legacy"
            )
            bindings = self.decode_binding_heads(lock)

        desired_members = reader.list_members(domain="desired_state")
        instance_members = reader.list_members(domain="instance_state")
        lock_members = reader.list_members(domain="lock_history")
        desired_snapshot = None
        desired_digest = None
        transitions: tuple[PluginDesiredStateJournalTransition, ...] = ()
        if binding_members or desired_members or instance_members or lock_members:
            has_operations = self.classify_members(
                desired_members,
                instance_members,
                lock_members,
                has_binding=bool(binding_members),
            )
            desired_raw = read_legacy_desired_journal(reader.read_member)
            if desired_raw is None:
                raise self.inventory_error(f"{self.label} old Desired state is missing")
            desired_snapshot, desired_digest, transitions = self.decode_desired(
                desired_raw
            )
            require_captured_package_lock_marker(
                reader.read_member, lock_members,
                error_type=self.inventory_error, message=f"{self.label} old Package lock changed",
            )
            if has_operations:
                self.check_management_history(
                    reader.read_member, desired_snapshot, transitions,
                    instance_members=instance_members,
                )
        inventory = self.classify(bindings, desired_snapshot)
        reader.runtime.assert_current()
        fence = reader.runtime.cutover_result.fence
        if fence is None:
            raise self.inventory_error(f"{self.label} legacy first fence is missing")
        return LegacyInventoryEvidence(
            fence.fence_id,
            fence.request.snapshot_receipt_id,
            inventory,
            desired_digest,
            bindings,
            transitions,
        )


def read_legacy_lock_and_desired(
    read_member: Callable[..., bytes | None], *, bounded: bool,
) -> tuple[bytes | None, bytes | None]:
    """Read the old lock and Desired pair in order, using the fence's original bounds."""
    return (
        read_legacy_binding_lock(read_member, bounded=bounded),
        read_legacy_desired_journal(read_member, bounded=bounded),
    )


def _matches_binding(
    package: PluginPackageRevisionRefV1, binding: _BindingHead
) -> bool:
    return (
        package.plugin_id == binding.plugin_id
        and package.package_source_identity == binding.source_identity
        and package.package_content_digest == binding.content_digest
        and package.dependency_lock_digest == binding.dependency_lock.digest
    )


def reacquire_legacy_bound_wheel(
    binding: _BindingHead,
    *,
    legacy_package_root: Path,
    staging_prefix: str,
) -> _LegacyWheelCapture:
    """Use disposable staging while the original Source is recaptured."""
    with TemporaryDirectory(prefix=staging_prefix) as staging:
        return _reacquire_legacy_local_plugin_wheel(
            Path(binding.source_identity.removeprefix("local:")),
            legacy_package_root=legacy_package_root,
            staging_parent=Path(staging),
            plugin_id=binding.plugin_id,
            expected_source_identity=binding.source_identity,
            expected_content_digest=binding.content_digest,
            expected_manifest_digest=binding.manifest_digest,
            expected_dependency_lock=binding.dependency_lock,
            record_type=_LegacyWheelCapture,
        )


def reacquire_legacy_inventory_source(
    inventory: LegacyInventoryEvidence,
    read_inventory: Callable[[], LegacyInventoryEvidence],
    epoch_runtime: _FencedRuntime,
    *,
    legacy_package_root: Path,
    plugin_id: str,
    error_type: type[ValueError],
    label: str,
) -> tuple[LegacyInventoryEvidence, int, _LegacyWheelCapture]:
    """Rebuild a live Source and revalidate the caller's authenticated inventory."""
    facts = inventory.inventory
    position = facts.active_local_position(plugin_id)
    if position is None:
        raise error_type(f"{label} legacy Plugin is not an installed local candidate")
    binding = facts.active_local[position][0]
    if not binding.source_identity.startswith("local:/"):
        raise error_type(f"{label} legacy local Source changed")
    wheel = reacquire_legacy_bound_wheel(
        binding,
        legacy_package_root=legacy_package_root,
        staging_prefix="loushang-legacy-review-",
    )
    epoch_runtime.assert_current()
    if read_inventory() != inventory:
        raise error_type(
            f"{label} legacy Installation snapshot changed during Source reacquisition"
        )
    epoch_runtime.assert_current()
    return inventory, position, wheel


def classify_legacy_installations(
    bindings: tuple[_BindingT, ...],
    desired: PluginDesiredStateSnapshotV1 | None,
    *,
    product_id: str,
    scope_id: str,
    builtin_ids: Set[str],
    error_type: type[ValueError],
    label: str,
) -> LegacyInventoryFacts[_BindingT]:
    if not isinstance(scope_id, str) or not scope_id.startswith("workspace:"):
        raise ValueError(f"{label} workspace scope is invalid")
    by_plugin: dict[str, _BindingT] = {}
    source_ids: set[str] = set()
    lock_digests = {item.lockfile_digest for item in bindings}
    for binding in bindings:
        if (
            binding.plugin_id in by_plugin
            or binding.plugin_id in builtin_ids
            or binding.source_identity in source_ids
        ):
            raise error_type(f"{label} binding identity is ambiguous")
        by_plugin[binding.plugin_id] = binding
        source_ids.add(binding.source_identity)
    if len(lock_digests) > 1:
        raise error_type(f"{label} lock snapshot changed")

    active: list[tuple[_BindingT, _InstalledState, str | None]] = []
    builtins: list[tuple[str, _InstalledState]] = []
    removed: list[str] = []
    selected_ids: set[str] = set()
    for state in () if desired is None else desired.installations:
        key = state.installation_key
        selection = state.selection
        if (
            key.product_id != product_id
            or key.installation_scope != "workspace"
            or key.scope_id != scope_id
        ):
            raise error_type(f"{label} Installation scope changed")
        plugin_id = key.plugin_id
        if selection.desired_state == "absent":
            removed.append(plugin_id)
            continue
        package = selection.package_revision
        if package is None or package.plugin_id != plugin_id:
            raise error_type(f"{label} installed revision is missing")
        if plugin_id in builtin_ids:
            if (
                plugin_id in by_plugin
                or package.package_source_identity != f"embedded:{plugin_id}"
            ):
                raise error_type(f"{label} builtin Source is unsupported")
            builtins.append((plugin_id, selection.desired_state))
            continue
        matched = by_plugin.get(plugin_id)
        if matched is None or not _matches_binding(package, matched):
            raise error_type(
                f"{label} installed revision differs from current Source head"
            )
        selected_ids.add(plugin_id)
        active.append((matched, selection.desired_state, package.plugin_version))
    return LegacyInventoryFacts(
        active_local=tuple(sorted(active, key=lambda item: item[0].plugin_id)),
        builtin_intent=tuple(sorted(builtins, key=lambda item: item[0])),
        removed_plugin_ids=tuple(sorted(removed)),
        unselected_source_identities=tuple(
            sorted(
                binding.source_identity
                for plugin_id, binding in by_plugin.items()
                if plugin_id not in selected_ids
            )
        ),
        lockfile_digest=next(iter(lock_digests), None),
    )


def prove_removed_legacy_bindings(
    bindings: tuple[_BindingT, ...],
    transitions: tuple[PluginDesiredStateJournalTransition, ...],
    *,
    inventory: LegacyInventoryFacts[_BindingT],
    builtin_ids: Set[str],
    maximum_bindings: int,
    error_type: type[ValueError],
    label: str,
) -> tuple[LegacyRemovedBinding[_BindingT], ...]:
    unselected = set(inventory.unselected_source_identities)
    removed_ids = set(inventory.removed_plugin_ids)
    removed_bindings = {
        binding.plugin_id: binding
        for binding in bindings
        if binding.source_identity in unselected
    }
    if (
        not 0 < len(bindings) <= maximum_bindings
        or not removed_bindings
        or unselected
        != {binding.source_identity for binding in removed_bindings.values()}
        or not set(removed_bindings) <= removed_ids
        or removed_ids - removed_bindings.keys() - builtin_ids
        or not transitions
    ):
        raise error_type(f"{label} set is unsupported")
    mismatch_message = f"{label} does not match its lock head"
    removed: list[LegacyRemovedBinding[_BindingT]] = []
    for plugin_id, binding in sorted(removed_bindings.items()):
        history = tuple(
            item
            for item in transitions
            if item.mutation.installation_key.plugin_id == plugin_id
        )
        proof = inspect_removed_installation_epoch(
            history,
            error_type=error_type,
            label=label,
            mismatch_message=mismatch_message,
        )
        if not _matches_binding(proof.package_revision, binding):
            raise error_type(mismatch_message)
        removed.append(
            LegacyRemovedBinding(
                binding,
                proof.install.mutation.operation_id,
                proof.removal.mutation.operation_id,
                proof.head.mutation.operation_id,
                proof.head_transition_kind,
            )
        )
    return tuple(removed)
