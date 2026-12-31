"""Bind frozen legacy local sources to settings consumption receipts."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import (
    ClassVar,
    Literal,
    Protocol,
    Self,
)

from loushang.harness.journal import (
    FunctionalJournalRecordCodec,
    JournalCodecError,
)
from loushang.harness.journal._rooted_io import (
    RootedFile,
    read_optional_bytes,
)
from loushang.harness.package_product.migration.acceptance import (
    _RESOURCE_KIND_VERSION,
    _bind_legacy_posix_receipt,
    _legacy_resource_kind,
)
from loushang.harness.package_product.migration.evidence import (
    LEGACY_REVIEW_DIGEST,
    LEGACY_REVIEW_ID,
    LegacyInventoryEvidence,
    _LegacyReviewSource,
)
from loushang.harness.package_product.migration.inventory import (
    legacy_review_scalar_schema,
)
from loushang.harness.package_product.migration.local_review import (
    _LayoutT,
)
from loushang.harness.package_product.migration.projection import (
    _ConfiguredSource,
    _LegacySourceProjection,
)
from loushang.harness.package_product.sources.legacy import (
    _AcceptedSource,
    _LegacyResourceKind,
)
from loushang.harness.package_product.sources.wheel import (
    wheel_source_binding_digest,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    RecordSchema,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_legacy_source_wheel import (
    LEGACY_SOURCE_WHEEL_FILENAME,
    _LegacyLocalWheelFields,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWheelBindingV1,
)
from loushang.harness.sdk_surface import _restore_module_identities


@dataclass(frozen=True, init=False, repr=False, eq=False)
class LegacyLocalBindingRecord:
    """Validate and encode the exact binding produced by an accepted legacy review."""

    __slots__ = ()
    record_revision: int
    store_id: str
    namespace_id: str
    scope_id: str
    plugin_id: str
    legacy_source_identity: str
    legacy_binding_digest: str
    source_content_digest: str
    manifest_digest: str
    dependency_lock_digest: str
    wheel_filename: str
    artifact_digest: str
    requested_package: str
    plugin_manifest_path: str
    policy_revision: str
    approval_id: str
    record_id: str
    record_version: int
    resource_kind: _LegacyResourceKind
    _binding_schema: ClassVar[RecordSchema]
    _candidate_type: ClassVar[type[_LegacyLocalWheelFields]]
    _reserved_plugin_ids: ClassVar[frozenset[str]]
    _invalid_record: ClassVar[str]
    _invalid_code: ClassVar[str]

    @staticmethod
    def _trust_class_for(resource_kind: _LegacyResourceKind) -> str:
        raise NotImplementedError

    def __post_init__(self) -> None:
        if type(self.record_revision) is not int or self.record_revision < 1:
            raise ValueError("Legacy Product binding revision is invalid")
        for value, name in (
            (self.store_id, "Store"),
            (self.scope_id, "scope"),
            (self.plugin_id, "Plugin"),
            (self.policy_revision, "policy"),
            (self.approval_id, "approval"),
        ):
            if not isinstance(value, str) or LEGACY_REVIEW_ID.fullmatch(value) is None:
                raise ValueError(f"Legacy Product {name} identity is invalid")
        if self.plugin_id in self._reserved_plugin_ids:
            raise ValueError("Legacy Product binding cannot replace a builtin Plugin")
        for value, name in (
            (self.namespace_id, "namespace"),
            (self.legacy_binding_digest, "old binding"),
            (self.source_content_digest, "Source content"),
            (self.manifest_digest, "manifest"),
            (self.dependency_lock_digest, "dependency lock"),
            (self.artifact_digest, "Wheel artifact"),
            (self.record_id, "record"),
        ):
            if (
                not isinstance(value, str)
                or LEGACY_REVIEW_DIGEST.fullmatch(value) is None
            ):
                raise ValueError(f"Legacy Product {name} digest is invalid")
        if (
            not isinstance(self.legacy_source_identity, str)
            or not self.legacy_source_identity.startswith("local:")
            or len(self.legacy_source_identity) > 4096
            or LEGACY_SOURCE_WHEEL_FILENAME.fullmatch(self.wheel_filename) is None
            or type(self.record_version) is not int
            or _RESOURCE_KIND_VERSION.get(self.resource_kind) != self.record_version
        ):
            raise ValueError("Legacy Product binding Source shape is invalid")
        if not self._wheel_names_match():
            raise ValueError("Legacy Product binding Wheel identity is inconsistent")
        binding = self.to_policy_binding(Path("/"))
        if binding.requested_package != self.requested_package:
            raise ValueError("Legacy Product binding package is invalid")
        if self.record_id != wheel_source_binding_digest(self.to_dict()):
            raise ValueError("Legacy Product binding record identity is invalid")

    @classmethod
    def create(
        cls,
        *,
        record_revision: int,
        store_id: str,
        namespace_id: str,
        scope_id: str,
        legacy_source_identity: str,
        legacy_binding_digest: str,
        dependency_lock_digest: str,
        policy_revision: str,
        approval_id: str,
        candidate: _LegacyLocalWheelFields,
        resource_kind: _LegacyResourceKind = "skill",
    ) -> Self:
        if not isinstance(candidate, cls._candidate_type):
            raise TypeError("Reacquired legacy Wheel candidate is required")
        if legacy_source_identity != candidate.original_source_identity:
            raise ValueError("Legacy Product original Source identity changed")
        record_version = _RESOURCE_KIND_VERSION.get(resource_kind)
        if record_version is None:
            raise ValueError("Unsupported legacy Product Resource type")
        values: dict[str, object] = {
            "recordRevision": record_revision,
            "storeId": store_id,
            "namespaceId": namespace_id,
            "scopeId": scope_id,
            "pluginId": candidate.plugin_id,
            "legacySourceIdentity": legacy_source_identity,
            "legacyBindingDigest": legacy_binding_digest,
            "sourceContentDigest": candidate.source_content_digest,
            "manifestDigest": candidate.manifest_digest,
            "dependencyLockDigest": dependency_lock_digest,
            "wheelFilename": candidate.filename,
            "artifactDigest": candidate.artifact_digest,
            "requestedPackage": candidate.requested_package,
            "pluginManifestPath": candidate.plugin_manifest_path,
            "policyRevision": policy_revision,
            "approvalId": approval_id,
            "recordVersion": record_version,
        }
        if record_version >= 2:
            values["resourceKind"] = resource_kind
        values["recordId"] = wheel_source_binding_digest(values)
        construct: Callable[..., Self] = cls
        return construct(
            **cls._binding_schema.decode(dict, values), resource_kind=resource_kind
        )

    def to_dict(self) -> dict[str, object]:
        record = self._binding_schema.encode(self)
        if self.record_version >= 2:
            record["resourceKind"] = self.resource_kind
        return record

    @classmethod
    def from_dict(cls, value: object) -> Self:
        expected = cls._binding_schema.keys
        if type(value) is not dict or set(value) not in (
            expected,
            expected | {"resourceKind"},
        ):
            raise JournalCodecError(cls._invalid_record, code=cls._invalid_code)
        try:
            kind = _legacy_resource_kind(
                value,
                value["recordVersion"],
                invalid_version="Unsupported legacy Product binding version",
                invalid_kind="Unsupported legacy Product binding type",
            )
            construct: Callable[..., Self] = cls
            return construct(
                **cls._binding_schema.decode(dict, value), resource_kind=kind
            )
        except (TypeError, ValueError) as exc:
            raise JournalCodecError(
                cls._invalid_record, code=cls._invalid_code
            ) from exc

    def to_policy_binding(self, source_root: Path) -> PackageProductLocalWheelBindingV1:
        return PackageProductLocalWheelBindingV1(
            source_identity=str(source_root / self.wheel_filename),
            requested_package=self.requested_package,
            plugin_id=self.plugin_id,
            artifact_digest=self.artifact_digest,
            plugin_manifest_path=self.plugin_manifest_path,
            source_trust_class=self._trust_class_for(self.resource_kind),
        )

    @classmethod
    def _record_codec(cls) -> FunctionalJournalRecordCodec[Self]:
        return FunctionalJournalRecordCodec(encoder=cls.to_dict, decoder=cls.from_dict)

    def _wheel_names_match(self) -> bool:
        prefix = self.wheel_filename.removesuffix("-1-py3-none-any.whl")
        return (
            self.requested_package == f"{prefix.replace('_', '-')}==1"
            and self.plugin_manifest_path == f"{prefix}/plugin.json"
        )

    def _matches_approval(self, accepted: _AcceptedSource) -> bool:
        review = accepted.review
        return (
            self.approval_id == accepted.acceptance_id
            and self.resource_kind == accepted.resource_kind
            and self.store_id == review.store_id
            and self.namespace_id == review.namespace_id
            and self.scope_id == review.scope_id
            and self.plugin_id == review.plugin_id
            and self.legacy_source_identity == review.legacy_source_identity
            and self.legacy_binding_digest == review.legacy_binding_digest
            and self.source_content_digest == review.source_content_digest
            and self.manifest_digest == review.manifest_digest
            and self.dependency_lock_digest == review.dependency_lock_digest
            and self.wheel_filename == review.wheel_filename
            and self.artifact_digest == review.wheel_artifact_digest
            and self._wheel_names_match()
            and self.policy_revision == review.policy_revision
        )


LegacyLocalBindingRecord._binding_schema = legacy_review_scalar_schema(
    LegacyLocalBindingRecord, "resource_kind"
)


@dataclass(frozen=True, slots=True)
class _FrozenSources:
    projection_digest: str
    by_plugin: Mapping[str, _ConfiguredSource | None]
    ordered_paths: dict[str, tuple[str, ...]]
    raw_digests: dict[str, str]


def project_frozen_legacy_sources(
    acceptance: _AcceptedSource,
    projection_bytes: bytes,
    *,
    projection_digest: str,
    read_inventory: Callable[[], LegacyInventoryEvidence],
    source_projection: _LegacySourceProjection,
    error_type: type[Exception],
) -> _FrozenSources:
    """Join authenticated settings and installations for the accepted Source."""
    projection = json.loads(projection_bytes)
    inventory = read_inventory().inventory
    installations = inventory.active_local
    configured_sources = (
        source_projection.index_configured_local_sources(
            projection, inventory.active_source_identities()
        )
        if installations
        else {}
    )
    by_plugin = {
        binding.plugin_id: configured_sources.get(binding.source_identity)
        for binding, _, _ in installations
    }

    review = acceptance.review
    if review.plugin_id not in by_plugin:
        raise error_type("Accepted Plugin differs from first-fence Installation")
    configured = by_plugin[review.plugin_id]
    if (
        None if configured is None else configured.scope
    ) != review.configured_plugin_source_scope:
        raise error_type("Accepted configured Source differs from first fence")
    scopes = projection["scopes"]
    assert isinstance(scopes, dict)
    ordered_paths: dict[str, tuple[str, ...]] = {}
    raw_digests: dict[str, str] = {}
    for scope in ("global", "project"):
        layer = scopes[scope]
        paths = tuple(layer["sourcePatch"].get("plugin_sources", ()))
        ordered_paths[scope] = paths
        if paths:
            raw_digest = layer["rawSha256"]
            if not isinstance(raw_digest, str):
                raise error_type(
                    "Configured Source settings snapshot has no raw digest"
                )
            raw_digests[scope] = raw_digest
    matched = {item.path for item in by_plugin.values() if item is not None}
    if matched != set(ordered_paths["global"] + ordered_paths["project"]):
        raise error_type("Installed Source set differs from configured Sources")
    return _FrozenSources(projection_digest, by_plugin, ordered_paths, raw_digests)


class _SourceConsumptionSettings(Protocol):
    @property
    def global_settings_path(self) -> Path | None: ...

    @property
    def project_settings_path(self) -> Path | None: ...

    def transaction(self) -> AbstractContextManager[object]: ...

    def get_session_settings(self) -> Mapping[str, object]: ...

    def get_global_settings(self) -> Mapping[str, object]: ...

    def get_project_settings(self) -> Mapping[str, object]: ...

    def update_settings(
        self,
        *,
        scope: Literal["global", "project"],
        plugin_sources: tuple[str, ...],
    ) -> None: ...


def _source_consumption_receipt_bytes(identity: dict[str, object], phase: str) -> bytes:
    return canonical_json_bytes({**identity, "phase": phase}) + b"\n"


@dataclass(frozen=True)
class _SourceConsumptionProtocol:
    epoch_runtime: PackageProductPosixFencedRuntimeOwner
    acceptance: _AcceptedSource
    settings: _SourceConsumptionSettings
    frozen: _FrozenSources
    reopen_acceptance: Callable[[str], _AcceptedSource | None]
    projection: _LegacySourceProjection
    other_source_keys: frozenset[str]
    error_type: type[Exception]
    max_receipt_bytes: int

    @classmethod
    def from_snapshot(
        cls,
        lifecycle: _LayoutT,
        epoch_runtime: PackageProductPosixFencedRuntimeOwner,
        acceptance: _AcceptedSource,
        settings: _SourceConsumptionSettings,
        *,
        read_source: Callable[..., _LegacyReviewSource],
        read_inventory: Callable[
            [_LayoutT, PackageProductPosixFencedRuntimeOwner], LegacyInventoryEvidence
        ],
        reopen_acceptance: Callable[..., _AcceptedSource | None],
        projection: _LegacySourceProjection,
        other_source_keys: frozenset[str],
        error_type: type[Exception],
        max_receipt_bytes: int,
    ) -> Self:
        global_path, project_path = cls._settings_paths(settings, error_type)
        evidence = read_source(
            lifecycle, epoch_runtime,
            global_settings_path=global_path, project_settings_path=project_path
        )
        frozen = project_frozen_legacy_sources(
            acceptance,
            evidence.projection_bytes,
            projection_digest=evidence.projection_digest,
            read_inventory=partial(read_inventory, lifecycle, epoch_runtime),
            source_projection=projection,
            error_type=error_type,
        )
        return cls(
            epoch_runtime,
            acceptance,
            settings,
            frozen,
            lambda plugin_id: reopen_acceptance(
                lifecycle, epoch_runtime,
                plugin_id=plugin_id, policy_revision=acceptance.review.policy_revision
            ),
            projection,
            other_source_keys,
            error_type,
            max_receipt_bytes,
        )

    def consume(self) -> None:
        epoch_runtime, acceptance = self.epoch_runtime, self.acceptance
        frozen = self.frozen
        configured = frozen.by_plugin[acceptance.review.plugin_id]
        if configured is None:
            self._observe_live_state(None)
            epoch_runtime.assert_current()
            return
        state_root = epoch_runtime.prepare_product_state_root()
        path = self._receipt_path(state_root, acceptance.review.plugin_id)
        expected = self._identity(acceptance, configured)
        with self._rooted_file(path) as target:
            target.acquire_lock(exclusive=True, suffix=".lock")
            phase = self._read_phase(target, expected)
            with self.settings.transaction():
                settled_others = self._settled_other_paths()
                state = self._live_state(configured, settled_others)
                if phase is None:
                    if state != "original":
                        raise self.error_type(
                            "Accepted configured Source changed before consumption"
                        )
                    epoch_runtime.assert_current()
                    target.atomic_write(
                        _source_consumption_receipt_bytes(expected, "prepared"),
                        exclusive=True,
                    )
                    phase = "prepared"
                if phase == "settled":
                    if state != "cleared":
                        raise self.error_type("Consumed configured Source was restored")
                    epoch_runtime.assert_current()
                    return
                if state == "original":
                    remaining = tuple(
                        path
                        for path in frozen.ordered_paths[configured.scope]
                        if path not in settled_others and path != configured.path
                    )
                    self.settings.update_settings(
                        scope=configured.scope, plugin_sources=remaining
                    )
                    if self._live_state(configured, settled_others) != "cleared":
                        raise self.error_type(
                            "Configured Source setting was not consumed"
                        )
                epoch_runtime.assert_current()
                target.atomic_write(
                    _source_consumption_receipt_bytes(expected, "settled")
                )
                epoch_runtime.assert_current()

    def consumed(self) -> bool:
        epoch_runtime, acceptance = self.epoch_runtime, self.acceptance
        frozen = self.frozen
        configured = frozen.by_plugin[acceptance.review.plugin_id]
        state_root = epoch_runtime.control_root / "product-state"
        if configured is not None:
            phase = self._source_phase(state_root, acceptance, configured)
            if phase != "settled":
                return False
        result = self._observe_live_state(configured) == "cleared"
        epoch_runtime.assert_current()
        return result

    def _observe_live_state(
        self, configured: _ConfiguredSource | None
    ) -> Literal["original", "cleared"]:
        with self.settings.transaction():
            return self._live_state(configured, self._settled_other_paths())

    def _source_phase(
        self,
        state_root: Path,
        acceptance: _AcceptedSource,
        configured: _ConfiguredSource,
    ) -> Literal["prepared", "settled"] | None:
        path = self._receipt_path(state_root, acceptance.review.plugin_id)
        try:
            with self._rooted_file(path) as target:
                return self._read_phase(
                    target,
                    self._identity(acceptance, configured),
                )
        except FileNotFoundError:
            return None

    def _settled_other_paths(self) -> frozenset[str]:
        state_root = self.epoch_runtime.control_root / "product-state"
        settled: set[str] = set()
        for plugin_id, configured in self.frozen.by_plugin.items():
            if configured is None or plugin_id == self.acceptance.review.plugin_id:
                continue
            other = self.reopen_acceptance(plugin_id)
            if other is None:
                continue
            if (
                other.review.legacy_source_identity != f"local:{configured.path}"
                or other.review.configured_plugin_source_scope != configured.scope
            ):
                raise self.error_type("Other configured Source acceptance changed")
            if self._source_phase(state_root, other, configured) == "settled":
                settled.add(configured.path)
        return frozenset(settled)

    def _live_state(
        self,
        configured: _ConfiguredSource | None,
        settled_others: frozenset[str],
    ) -> Literal["original", "cleared"]:
        settings, frozen = self.settings, self.frozen
        if settings.get_session_settings():
            raise self.error_type(
                "Session settings cannot enter configured Source consumption"
            )
        scoped = {
            "global": settings.get_global_settings(),
            "project": settings.get_project_settings(),
        }
        state: Literal["original", "cleared"] = "cleared"
        for scope, patch in scoped.items():
            if any(patch.get(key) for key in self.other_source_keys):
                raise self.error_type(
                    "Another configured Source appeared during consumption"
                )
            selected = patch.get("plugin_sources", [])
            if not isinstance(selected, list):
                raise self.error_type(
                    "Configured Source setting changed during consumption"
                )
            original = frozen.ordered_paths[scope]
            pending = [path for path in original if path not in settled_others]
            if configured is not None and configured.scope == scope:
                without_current = [path for path in pending if path != configured.path]
                if selected == pending:
                    state = "original"
                elif selected == without_current:
                    state = "cleared"
                else:
                    raise self.error_type(
                        "Configured Source setting changed during consumption"
                    )
            elif selected != pending:
                raise self.error_type(
                    "Other configured Source changed during consumption"
                )
            if original and selected == list(original):
                path = (
                    self._settings_paths(settings, self.error_type)[0]
                    if scope == "global"
                    else self._settings_paths(settings, self.error_type)[1]
                )
                _present, observed = self.projection.verify_loaded_settings(path, patch)
                if observed != frozen.raw_digests[scope]:
                    raise self.error_type(
                        "Configured Source settings changed since first fence"
                    )
        return state

    def _identity(
        self,
        acceptance: _AcceptedSource,
        configured: _ConfiguredSource,
    ) -> dict[str, object]:
        return {
            "receiptVersion": 1,
            "acceptanceId": acceptance.acceptance_id,
            "reviewId": acceptance.review.review_id,
            "projectionDigest": self.frozen.projection_digest,
            "scope": configured.scope,
            "sourcePath": configured.path,
        }

    @staticmethod
    def _receipt_path(state_root: Path, plugin_id: str) -> Path:
        return state_root / (
            "legacy-local-source-consumption-"
            + sha256(plugin_id.encode()).hexdigest()[:24]
            + ".json"
        )

    def _read_phase(
        self, target: RootedFile, identity: dict[str, object]
    ) -> Literal["prepared", "settled"] | None:
        raw = read_optional_bytes(target, max_bytes=self.max_receipt_bytes)
        if raw is None:
            return None
        if raw == _source_consumption_receipt_bytes(identity, "prepared"):
            return "prepared"
        if raw == _source_consumption_receipt_bytes(identity, "settled"):
            return "settled"
        raise self.error_type(
            "Configured Source consumption receipt conflicts with accepted review"
        )

    @staticmethod
    def _settings_paths(
        settings: _SourceConsumptionSettings, error_type: type[Exception]
    ) -> tuple[Path, Path]:
        global_path = settings.global_settings_path
        project_path = settings.project_settings_path
        if not isinstance(global_path, Path) or not isinstance(project_path, Path):
            raise error_type("Configured Source settings paths are required")
        return global_path, project_path

    @contextmanager
    def _rooted_file(self, path: Path) -> Iterator[RootedFile]:
        with _bind_legacy_posix_receipt(
            path,
            error_type=self.error_type,
            directory_label="Configured Source Product state directory",
        ) as target:
            assert target is not None
            yield target


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._legacy_local_migration"
)
