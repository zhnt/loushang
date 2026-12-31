"""Read the old removal proof before cutover or from the authenticated fence."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Set
from dataclasses import dataclass
from functools import partial
from typing import TYPE_CHECKING, ClassVar, NamedTuple, Protocol, Self, TypeVar, cast

from loushang.harness.package_product.migration.binding_evidence import (
    LegacyLocalBindingEvidence,
)
from loushang.harness.package_product.migration.evidence import (
    LEGACY_REVIEW_DIGEST,
    LEGACY_REVIEW_ID,
    LegacyInventoryFacts,
    LegacyRemovedBinding,
    LegacyReviewPreparation,
    _LegacyScopedDisable,
)
from loushang.harness.package_product.migration.inventory import (
    LegacyInventoryReader,
    LegacyReviewWireSelections,
    LegacySnapshotReview,
    LegacySourceReviewRecord,
    _BindingHead,
    _LegacyBuiltinIntent,
    _LegacySourceT,
    legacy_operation_digest,
    read_legacy_lock_and_desired,
    valid_legacy_disable_selections,
)
from loushang.harness.package_product.migration.management_evidence import (
    LEGACY_MANAGEMENT_CAPTURE_MAX_BYTES,
    classify_management_members,
    read_settled_management_history,
    require_empty_lock_markers,
)
from loushang.harness.package_product.migration.runtime import (
    LegacyReviewFenceIdentity,
    _LegacyFirstSnapshot,
    guard_legacy_snapshot_admission,
    legacy_review_fence_identity,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    RecordField,
    RecordSchema,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)
from loushang.harness.resources.packages.product_pre_b_snapshot import (
    PackageProductPreBSnapshotOwner,
)
from loushang.harness.resources.packages.product_windows_pre_b_snapshot import (
    PackageProductWindowsPreBSnapshotOwner,
)
from loushang.harness.sdk_surface import _restore_module_identities

_DOMAINS = (
    "binding_history",
    "desired_state",
    "source_configuration",
    "enablement_state",
    "instance_state",
    "lock_history",
    "store_bytes",
)
_JOURNAL_DOMAINS = ("desired_state", "instance_state", "lock_history")
_SHAPE_CHANGED = "Old removal snapshot shape changed"
LEGACY_REMOVAL_STORE_ROOTS = frozenset({"installed", "plugin-revisions"})


def _scalar_review_schema(*names: str) -> RecordSchema:
    return RecordSchema(lambda value: value, tuple(RecordField(name) for name in names))


_ENTRY_SCHEMA = _scalar_review_schema(
    "plugin_id",
    "source_identity",
    "content_digest",
    "manifest_digest",
    "dependency_lock_digest",
    "binding_digest",
    "install_operation_id",
    "remove_operation_id",
)
_REVIEW_SCHEMA = _scalar_review_schema(
    "store_id",
    "namespace_id",
    "scope_id",
    "first_fence_id",
    "snapshot_receipt_id",
    "source_projection_digest",
    "lockfile_digest",
    "desired_journal_digest",
)


class _RemovalEntryEvidence(Protocol):
    @property
    def binding(self) -> _BindingHead: ...
    @property
    def install_operation_id(self) -> str: ...
    @property
    def remove_operation_id(self) -> str: ...
    @property
    def head_operation_id(self) -> str: ...
    @property
    def head_transition_kind(self) -> str: ...


@dataclass(frozen=True, init=False, repr=False, eq=False)
class LegacyRemovalEntryRecord:
    """Versioned install/update/remove identity over one nominal entry."""

    __slots__ = ()
    _error_type: ClassVar[type[ValueError]]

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

    @classmethod
    def _from_removal_evidence(cls, item: _RemovalEntryEvidence, *, review_version: int) -> Self:
        if review_version not in {1, 2} or (
            review_version == 1 and item.head_transition_kind == "update"
        ):
            raise cls._error_type("Old local removal review version is invalid")
        binding = item.binding
        create: Callable[..., Self] = cls
        return create(
            plugin_id=binding.plugin_id,
            source_identity=binding.source_identity,
            content_digest=binding.content_digest,
            manifest_digest=binding.manifest_digest,
            dependency_lock_digest=binding.dependency_lock.digest,
            binding_digest=binding.binding_digest,
            install_operation_id=item.install_operation_id,
            remove_operation_id=item.remove_operation_id,
            head_operation_id=item.head_operation_id if review_version == 2 else None,
            head_transition_kind=item.head_transition_kind if review_version == 2 else None,
        )

    def __post_init__(self) -> None:
        if (
            type(self.plugin_id) is not str
            or LEGACY_REVIEW_ID.fullmatch(self.plugin_id) is None
            or type(self.source_identity) is not str
            or not self.source_identity.startswith("local:/")
            or any(
                type(value) is not str or LEGACY_REVIEW_DIGEST.fullmatch(value) is None
                for value in (
                    self.content_digest,
                    self.manifest_digest,
                    self.dependency_lock_digest,
                    self.binding_digest,
                )
            )
            or any(
                type(value) is not str or not value or len(value) > 1024
                for value in (self.install_operation_id, self.remove_operation_id)
            )
            or ((self.head_operation_id is None) != (self.head_transition_kind is None))
            or (
                self.head_operation_id is not None
                and (
                    type(self.head_operation_id) is not str
                    or not self.head_operation_id
                    or len(self.head_operation_id) > 1024
                    or self.head_transition_kind not in {"install", "update"}
                    or (
                        self.head_transition_kind == "install"
                        and self.head_operation_id != self.install_operation_id
                    )
                )
            )
        ):
            raise self._error_type("Old local removal entry is invalid")

    def to_dict(self) -> dict[str, str]:
        result = cast(dict[str, str], _ENTRY_SCHEMA.encode(self))
        if self.head_operation_id is not None:
            assert self.head_transition_kind is not None
            result["headOperationId"] = self.head_operation_id
            result["headTransitionKind"] = self.head_transition_kind
        return result

    @classmethod
    def from_dict(cls, value: object) -> Self:
        keys = _ENTRY_SCHEMA.keys
        if type(value) is not dict or set(value) not in (
            keys,
            keys | {"headOperationId", "headTransitionKind"},
        ):
            raise cls._error_type("Old local removal entry is invalid")
        if "headOperationId" in value and (
            type(value["headOperationId"]) is not str
            or type(value["headTransitionKind"]) is not str
        ):
            raise cls._error_type("Old local removal entry is invalid")
        create: Callable[..., Self] = cls
        return create(
            **_ENTRY_SCHEMA.decode(dict, value),
            head_operation_id=value.get("headOperationId"),
            head_transition_kind=value.get("headTransitionKind"),
        )


@dataclass(frozen=True, init=False, repr=False, eq=False)
class LegacyRemovalReviewRecord(LegacySourceReviewRecord):
    """Validate and encode an inert review of the authenticated removal facts."""

    __slots__ = ()
    _error_type: ClassVar[type[ValueError]]
    _entry_type: ClassVar[type[LegacyRemovalEntryRecord]]
    _builtin_intent_type: ClassVar[type[_LegacyBuiltinIntent]]
    _builtin_ids: ClassVar[frozenset[str]]
    _removable_builtin_ids: ClassVar[frozenset[str]]
    _maximum_entries: ClassVar[int]
    _fence_shared_builtin_id: ClassVar[str]
    _removal_operation_prefix: ClassVar[str]
    _schema = _REVIEW_SCHEMA
    lockfile_digest: str
    desired_journal_digest: str

    if TYPE_CHECKING:
        @staticmethod
        def _fence_removal_operation(first_fence_id: str, plugin_id: str) -> str: ...
        @property
        def builtin_intent(self) -> tuple[_LegacyBuiltinIntent, ...]: ...
        @property
        def removed_builtin_ids(self) -> tuple[str, ...]: ...
        @property
        def removed_local(self) -> tuple[LegacyRemovalEntryRecord, ...]: ...
        @property
        def review_version(self) -> int: ...
        @property
        def operation_journal_digest(self) -> str | None: ...
        @property
        def retained_store_roots(self) -> tuple[str, ...]: ...

    def removed_operation_id(self, plugin_id: str) -> str:
        if plugin_id == self._fence_shared_builtin_id:
            return self._fence_removal_operation(self.first_fence_id, plugin_id)
        return self._removal_operation_prefix + legacy_operation_digest(
            self.store_id, self.review_id, plugin_id
        )

    @classmethod
    def _from_verified_removals(
        cls,
        identity: LegacyReviewFenceIdentity,
        facts: LegacyRemovalFacts,
        *,
        scope_id: str,
        source_projection_digest: str,
        disables: tuple[_LegacyScopedDisable, ...],
        review_version: int,
        retained_store_roots: tuple[str, ...],
    ) -> Self:
        lockfile_digest = facts.removed[0].binding.lockfile_digest
        intent, removed_builtin_ids = facts.inventory.reviewed_builtin_selections(
            cls._builtin_intent_type, cls._removable_builtin_ids
        )
        create: Callable[..., Self] = cls
        return create(
            **identity,
            scope_id=scope_id,
            source_projection_digest=source_projection_digest,
            lockfile_digest=lockfile_digest,
            desired_journal_digest=facts.desired_digest,
            disabled_plugins=disables,
            builtin_intent=intent,
            removed_builtin_ids=removed_builtin_ids,
            removed_local=tuple(
                cls._entry_type._from_removal_evidence(item, review_version=review_version)
                for item in facts.removed
            ),
            review_version=review_version,
            operation_journal_digest=facts.operation_digest,
            retained_store_roots=retained_store_roots,
        )

    def __post_init__(self) -> None:
        digests = (
            self.namespace_id,
            self.first_fence_id,
            self.snapshot_receipt_id,
            self.source_projection_digest,
            self.lockfile_digest,
            self.desired_journal_digest,
        )
        if (
            type(self.store_id) is not str
            or LEGACY_REVIEW_ID.fullmatch(self.store_id) is None
            or type(self.scope_id) is not str
            or not self.scope_id.startswith("workspace:")
            or type(self.review_version) is not int
            or self.review_version not in {1, 2}
            or type(self.retained_store_roots) is not tuple
            or any(
                type(root) is not str or root not in LEGACY_REMOVAL_STORE_ROOTS
                for root in self.retained_store_roots
            )
            or self.retained_store_roots
            != tuple(sorted(set(self.retained_store_roots)))
            or (
                self.operation_journal_digest is not None
                and (
                    self.review_version != 2
                    or type(self.operation_journal_digest) is not str
                    or LEGACY_REVIEW_DIGEST.fullmatch(self.operation_journal_digest)
                    is None
                )
            )
            or any(
                type(value) is not str or LEGACY_REVIEW_DIGEST.fullmatch(value) is None
                for value in digests
            )
            or not 0 < len(self.removed_local) <= self._maximum_entries
            or any(
                not isinstance(item, self._entry_type) for item in self.removed_local
            )
            or tuple(item.plugin_id for item in self.removed_local)
            != tuple(sorted({item.plugin_id for item in self.removed_local}))
            or any(
                item.plugin_id in self._builtin_ids
                or not item.source_identity.startswith("local:/")
                for item in self.removed_local
            )
            or (
                self.review_version == 1
                and any(
                    item.head_operation_id is not None for item in self.removed_local
                )
            )
            or (
                self.review_version == 2
                and (
                    any(item.head_operation_id is None for item in self.removed_local)
                    or (
                        not any(
                            item.head_transition_kind == "update"
                            for item in self.removed_local
                        )
                        and self.operation_journal_digest is None
                    )
                )
            )
            or any(
                item not in self._removable_builtin_ids
                for item in self.removed_builtin_ids
            )
            or tuple(sorted(set(self.removed_builtin_ids))) != self.removed_builtin_ids
            or any(
                item.plugin_id not in self._builtin_ids for item in self.builtin_intent
            )
            or any(
                item.desired_state not in ("installed_disabled", "installed_enabled")
                for item in self.builtin_intent
            )
            or tuple(item.plugin_id for item in self.builtin_intent)
            != tuple(sorted({item.plugin_id for item in self.builtin_intent}))
            or set(self.removed_builtin_ids).intersection(
                item.plugin_id for item in self.builtin_intent
            )
            or not valid_legacy_disable_selections(
                self.disabled_plugins, self._disable_type
            )
            or any(
                item.plugin_id
                not in self._builtin_ids
                | {local.plugin_id for local in self.removed_local}
                for item in self.disabled_plugins
            )
        ):
            raise self._error_type("Old local removal review is invalid")
        self._seal_review(self._identity())

    def _identity(self) -> dict[str, object]:
        identity = self._selection_identity(self.builtin_intent, self.removed_builtin_ids)
        identity["removedLocal"] = [item.to_dict() for item in self.removed_local]
        identity["reviewVersion"] = self.review_version
        if self.operation_journal_digest is not None:
            identity["operationJournalDigest"] = self.operation_journal_digest
        if self.retained_store_roots:
            identity["retainedStoreRoots"] = list(self.retained_store_roots)
        return identity

    @classmethod
    def from_dict(cls, value: object) -> Self:
        expected = cls._schema.keys | {
            "reviewId",
            "removedLocal",
            "reviewVersion",
            "removedBuiltinIds",
            "builtinIntent",
            "disabledPlugins",
        }
        optional = {"operationJournalDigest", "retainedStoreRoots"}
        if (
            type(value) is not dict
            or not expected <= value.keys() <= expected | optional
        ):
            raise cls._error_type("Old local removal review is invalid")
        if (
            "operationJournalDigest" in value
            and type(value["operationJournalDigest"]) is not str
        ):
            raise cls._error_type("Old local removal review is invalid")
        disabled = value["disabledPlugins"]
        builtins = value["builtinIntent"]
        removed_builtin = value["removedBuiltinIds"]
        removed_local = value["removedLocal"]
        retained_store = value.get("retainedStoreRoots", [])
        if (
            type(disabled) is not list
            or any(
                type(item) is not dict or set(item) != {"scope", "pluginId"}
                for item in disabled
            )
            or type(builtins) is not list
            or any(
                type(item) is not dict or set(item) != {"pluginId", "desiredState"}
                for item in builtins
            )
            or type(removed_builtin) is not list
            or type(removed_local) is not list
            or type(retained_store) is not list
            or ("retainedStoreRoots" in value and not retained_store)
        ):
            raise cls._error_type("Old local removal entries are invalid")
        selections = LegacyReviewWireSelections(disabled, builtins, removed_builtin)
        create: Callable[..., Self] = cls
        try:
            review = create(
                **cls._schema.decode(dict, value),
                **selections.decode(cls._disable_type, cls._builtin_intent_type),
                removed_local=tuple(
                    cls._entry_type.from_dict(item) for item in removed_local
                ),
                review_version=value["reviewVersion"],
                operation_journal_digest=value.get("operationJournalDigest"),
                retained_store_roots=tuple(retained_store),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise cls._error_type("Old local removal review is invalid") from exc
        if review.review_id != value["reviewId"]:
            raise cls._error_type("Old local removal review ID changed")
        return review


class LegacyRemovalFacts(NamedTuple):
    inventory: LegacyInventoryFacts[LegacyLocalBindingEvidence]
    removed: tuple[LegacyRemovedBinding[LegacyLocalBindingEvidence], ...]
    desired_digest: str
    operation_digest: str | None


_RemovalReviewT = TypeVar("_RemovalReviewT", bound=LegacyRemovalReviewRecord)


def admit_legacy_removed_snapshot(
    prepared: LegacyReviewPreparation,
    snapshot: PackageEpochCutoverSnapshotReceiptV1,
    *,
    label: str,
    source_member: str,
    review_type: type[LegacyRemovalReviewRecord],
    operation_error: type[ValueError],
    inventory_reader: Callable[[], LegacyInventoryReader],
    refusal_code: str,
) -> None:
    """Verify a removal-only preparation before publishing the first fence."""
    with guard_legacy_snapshot_admission(
        f"{label} removed local snapshot cannot be admitted before first fence",
        code=refusal_code,
    ):
        classification = prepared.legacy_classification
        capture = LegacyRemovalSnapshot.before_fence(
            prepared.owner, snapshot,
            eligible=classification.kind == "legacy_state"
            and not classification.configured_source_keys,
            source_member=source_member,
            review_error=review_type._error_type,
            operation_error=operation_error, label=label,
        )
        facts = capture.prove(
            inventory_reader=inventory_reader(),
            maximum_bindings=review_type._maximum_entries,
        )
        capture.require_supported_disables(
            classification.disabled_plugins, facts, builtin_ids=review_type._builtin_ids,
        )


def review_legacy_removed_snapshot(
    review: LegacySnapshotReview[_LegacySourceT],
    *,
    review_type: type[_RemovalReviewT],
) -> _RemovalReviewT:
    """Read the original removal proof and check all active Source bindings."""
    label = review.label
    review_error = review_type._error_type
    identity = legacy_review_fence_identity(
        review.epoch, missing=review_error(f"{label} first-B fence is missing")
    )
    snapshot = review.open_snapshot()
    capture = LegacyRemovalSnapshot.after_fence(
        snapshot, source_member=review.source_member,
        review_error=review_error, operation_error=review.operation_error, label=label,
    )
    paths = review.require_settings_paths(
        review.settings_paths(), invalid=review_error("Old settings paths are unavailable")
    )
    source = review.read_source(snapshot, paths)
    reader = review.inventory_reader()
    facts = capture.prove(
        inventory_reader=reader, maximum_bindings=review_type._maximum_entries,
    )
    active = facts.inventory.active_source_identities()
    if active:
        review.verify_sources(json.loads(source.projection_bytes), active)
    elif source.classification.configured_source_keys:
        raise review_error("Old removal Source set is unsupported")
    capture.require_supported_disables(
        source.classification.disabled_plugins, facts, builtin_ids=reader.builtin_ids
    )
    review_version = (
        2 if capture.has_operations or any(item.head_transition_kind == "update" for item in facts.removed) else 1
    )
    review.epoch.assert_current()
    return review_type._from_verified_removals(
        identity, facts, scope_id=review.read_scope_id(),
        source_projection_digest=source.projection_digest,
        disables=source.classification.disabled_plugins,
        review_version=review_version,
        retained_store_roots=capture.retained_store_roots,
    )


@dataclass(frozen=True, slots=True)
class LegacyRemovalSnapshot:
    _read_member: Callable[..., bytes | None]
    _instance_members: tuple[str, ...]
    retained_store_roots: tuple[str, ...]
    has_operations: bool
    _before_fence: bool
    _review_error: type[ValueError]
    _operation_error: type[ValueError]
    _label: str

    def require_supported_disables(
        self,
        disables: tuple[_LegacyScopedDisable, ...],
        facts: LegacyRemovalFacts,
        *,
        builtin_ids: Set[str],
    ) -> None:
        allowed = builtin_ids | {item.binding.plugin_id for item in facts.removed}
        if any(item.plugin_id not in allowed for item in disables):
            raise self._review_error("Old disable set is unsupported")

    @classmethod
    def before_fence(
        cls,
        owner: PackageProductPreBSnapshotOwner | PackageProductWindowsPreBSnapshotOwner,
        snapshot: PackageEpochCutoverSnapshotReceiptV1,
        *,
        eligible: bool,
        source_member: str,
        review_error: type[ValueError],
        operation_error: type[ValueError],
        label: str,
    ) -> LegacyRemovalSnapshot:
        evidence = owner.snapshot(snapshot.receipt_id)
        members = {
            domain: owner.list_domain_members(snapshot.receipt_id, domain=domain) or ()
            for domain in _DOMAINS
        }
        if not eligible or evidence is None or evidence.snapshot != snapshot:
            raise review_error(_SHAPE_CHANGED)
        return cls._verify_members(
            members,
            partial(owner.read_regular_member, snapshot.receipt_id),
            source_member=source_member,
            review_error=review_error,
            operation_error=operation_error,
            label=label,
            before_fence=True,
        )

    @classmethod
    def after_fence(
        cls,
        reader: _LegacyFirstSnapshot,
        *,
        source_member: str,
        review_error: type[ValueError],
        operation_error: type[ValueError],
        label: str,
    ) -> LegacyRemovalSnapshot:
        return cls._verify_members(
            {domain: reader.list_members(domain=domain) for domain in _DOMAINS},
            reader.read_member,
            source_member=source_member,
            review_error=review_error,
            operation_error=operation_error,
            label=label,
            before_fence=False,
        )

    @classmethod
    def _verify_members(
        cls,
        members: Mapping[str, tuple[str, ...]],
        read_member: Callable[..., bytes | None],
        *,
        source_member: str,
        review_error: type[ValueError],
        operation_error: type[ValueError],
        label: str,
        before_fence: bool,
    ) -> LegacyRemovalSnapshot:
        store_roots = members["store_bytes"]
        if (
            members["binding_history"] != ("package-lock.json",)
            or members["source_configuration"] != (source_member,)
            or members["enablement_state"]
            or store_roots
            != tuple(sorted(set(store_roots) & LEGACY_REMOVAL_STORE_ROOTS))
        ):
            raise review_error(_SHAPE_CHANGED)
        instance_members = members["instance_state"]
        try:
            has_operations = classify_management_members(
                desired_members=members["desired_state"],
                instance_members=instance_members,
                lock_members=members["lock_history"],
                has_binding=True,
                allow_retirement=True,
                allow_retired_runtime=True,
                error_type=operation_error,
                label=f"{label} old",
            )
        except operation_error as exc:
            raise review_error(_SHAPE_CHANGED) from exc
        require_empty_lock_markers(
            read_member,
            (
                (domain, name)
                for domain in _JOURNAL_DOMAINS
                for name in members[domain]
                if name.endswith(".lock")
            ),
            error_type=review_error,
            message="Old removal journal lock changed",
        )
        return cls(
            read_member,
            instance_members,
            store_roots,
            has_operations,
            before_fence,
            review_error,
            operation_error,
            label,
        )

    def prove(
        self,
        *,
        inventory_reader: LegacyInventoryReader,
        maximum_bindings: int,
    ) -> LegacyRemovalFacts:
        read = self._read_member
        defaults = self._before_fence
        lock_raw, desired_raw = read_legacy_lock_and_desired(read, bounded=not defaults)
        if lock_raw is None or desired_raw is None:
            raise self._review_error("Old removal evidence is missing")
        bindings = inventory_reader.decode_binding_heads(lock_raw)
        desired, desired_digest, transitions = inventory_reader.decode_desired(desired_raw)

        def check_management_history() -> str | None:
            return read_settled_management_history(
                read,
                layout=inventory_reader.layout,
                instance_members=self._instance_members,
                desired_snapshot=desired,
                desired_transitions=transitions,
                error_type=self._review_error,
                missing_messages=(
                    "Old management operation evidence is missing",
                    "Old retirement evidence is missing",
                    "Old Instance evidence is missing",
                ),
                operation_error=self._operation_error,
                operation_label=f"{self._label} old",
                instance_error=inventory_reader.instance_error,
                operation_maximum_bytes=None
                if defaults
                else LEGACY_MANAGEMENT_CAPTURE_MAX_BYTES,
                retain_operation_digest=not defaults,
            )

        operation_digest = (
            check_management_history() if self.has_operations and not defaults else None
        )
        inventory = inventory_reader.classify(bindings, desired)
        removed = inventory_reader.prove_removals(
            bindings, transitions, inventory, maximum_bindings=maximum_bindings,
        )
        if self.has_operations and defaults:
            check_management_history()
        if self._before_fence and inventory.active_local:
            raise self._review_error(
                "Old removal preparation requires no active local Installation"
            )
        return LegacyRemovalFacts(inventory, removed, desired_digest, operation_digest)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._legacy_removed_review"
)
