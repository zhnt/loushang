"""Compare immutable Wheel source identities and binding fields."""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Protocol,
    Self,
    TypeVar,
)

from loushang.harness.journal import (
    FunctionalJournalRecordCodec,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    RecordField,
    RecordSchema,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.resources.packages.product_legacy_source_wheel import (
    _LegacyLocalWheelFields,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWheelBindingV1,
    PackageProductLocalWheelPolicy,
    PackageProductLocalWorkerAdmissionV1,
    local_wheel_bindings_in_source_order,
)
from loushang.harness.sdk_surface import _restore_module_identities

if TYPE_CHECKING:

    from loushang.harness.package_product.sources.legacy import (
        _AcceptedSource,
    )


class _CatalogRecord(Protocol):
    @property
    def record_revision(self) -> int: ...

    @property
    def store_id(self) -> str: ...

    @property
    def namespace_id(self) -> str: ...

    @property
    def scope_id(self) -> str: ...

    @property
    def wheel_filename(self) -> str: ...

    @property
    def artifact_digest(self) -> str: ...


class _SourceRecord(_CatalogRecord, Protocol):
    @property
    def original_source(self) -> str: ...

    @classmethod
    def _record_codec(cls) -> FunctionalJournalRecordCodec[Self]: ...

    @classmethod
    def create(cls, *args: Any, **kwargs: Any) -> Self: ...


class _LegacyRecord(_CatalogRecord, Protocol):
    @property
    def plugin_id(self) -> str: ...

    @property
    def policy_revision(self) -> str: ...

    def to_dict(self) -> dict[str, object]: ...

    def to_policy_binding(
        self, source_root: Path
    ) -> PackageProductLocalWheelBindingV1: ...

    def _matches_approval(self, accepted: _AcceptedSource) -> bool: ...


CatalogRecordT = TypeVar("CatalogRecordT", bound=_CatalogRecord)
LegacyRecordT = TypeVar("LegacyRecordT", bound=_LegacyRecord)
LegacyCandidateT = TypeVar("LegacyCandidateT", bound=_LegacyLocalWheelFields)
LegacyAcceptanceT = TypeVar("LegacyAcceptanceT", bound="_AcceptedSource")


class _PluginSourceRecord(_SourceRecord, Protocol):
    _wheel_name: ClassVar[re.Pattern[str]]
    _max_wheel_filename: ClassVar[int]

    @property
    def plugin_id(self) -> str: ...
    @property
    def version(self) -> str: ...
    def to_dict(self) -> dict[str, object]: ...
    def policy_binding(
        self, source_root: Path
    ) -> PackageProductLocalWheelBindingV1: ...


_SOURCE_RECORD_DIGEST = re.compile(r"[0-9a-f]{64}\Z")


def _source_binding_scope_matches(
    record: _SourceRecord,
    *,
    require_strings: bool = False,
) -> bool:
    return (
        type(record.record_revision) is int
        and record.record_revision >= 1
        and (not require_strings or isinstance(record.store_id, str))
        and bool(record.store_id)
        and (not require_strings or isinstance(record.namespace_id, str))
        and _SOURCE_RECORD_DIGEST.fullmatch(record.namespace_id) is not None
        and (not require_strings or isinstance(record.scope_id, str))
        and bool(record.scope_id)
        and (not require_strings or isinstance(record.original_source, str))
        and Path(record.original_source).is_absolute()
        and os.path.normpath(record.original_source) == record.original_source
    )


def plugin_wheel_source_fields_match(
    record: _PluginSourceRecord, match: re.Match[str] | None, *, maximum_filename: int
) -> bool:
    """Check shared identity and path fields of a controlled Plugin Wheel."""
    return (
        _source_binding_scope_matches(record)
        and match is not None
        and len(record.wheel_filename) <= maximum_filename
        and record.plugin_id == match["plugin"]
        and record.version == match["version"]
        and _SOURCE_RECORD_DIGEST.fullmatch(record.artifact_digest) is not None
    )


RecordT = TypeVar("RecordT", bound=_SourceRecord)
PluginRecordT = TypeVar("PluginRecordT", bound=_PluginSourceRecord)


def project_local_source_policy_group(
    policy: PackageProductLocalWheelPolicy,
    bindings: Iterable[PackageProductLocalWheelBindingV1],
    *,
    trust_classes: frozenset[str],
) -> tuple[
    tuple[PackageProductLocalWheelBindingV1, ...],
    tuple[PackageProductLocalWheelBindingV1, ...],
]:
    """Return observed bindings and the corresponding existing policy partition."""
    return local_wheel_bindings_in_source_order(bindings), tuple(
        item for item in policy.bindings if item.source_trust_class in trust_classes
    )


def wheel_source_binding_digest(document: Mapping[str, object]) -> str:
    """Hash the canonical record content without the stored digest."""
    fields = {key: value for key, value in document.items() if key != "recordId"}
    return sha256(canonical_json_bytes(fields)).hexdigest()


class _WheelSourceBindingMethods:
    """Encode and authenticate a controlled Wheel using its declared wire fields."""

    __slots__ = ()
    record_id: str
    _binding_schema: ClassVar[RecordSchema]
    _binding_label: ClassVar[str]
    _sort_binding_fields: ClassVar[bool] = False

    @classmethod
    def _seal_binding(cls, **attributes: object) -> Self:
        """Seal the declared wire fields before constructing the nominal record."""
        document: dict[str, object] = {}
        for field in cls._binding_schema.fields:
            if field.attribute == "record_id":
                continue
            value = attributes[field.attribute]
            document[field.wire_key] = (
                value if field.encoder is None else field.encoder(value)
            )
        construct: Callable[..., Self] = cls
        return construct(**attributes, record_id=wheel_source_binding_digest(document))

    def to_dict(self) -> dict[str, object]:
        return self._binding_schema.encode(self, sort_keys=self._sort_binding_fields)

    @classmethod
    def from_dict(cls, value: object) -> Self:
        if type(value) is not dict or set(value) != cls._binding_schema.keys:
            raise ValueError(f"{cls._binding_label} binding record is invalid")
        return cls._binding_schema.decode(cls, value)

    @classmethod
    def _record_codec(cls) -> FunctionalJournalRecordCodec[Self]:
        return FunctionalJournalRecordCodec(encoder=cls.to_dict, decoder=cls.from_dict)

    @classmethod
    def _bind_record_schema(cls, *overrides: RecordField) -> None:
        cls._binding_schema = RecordSchema.for_dataclass(cls, lambda value: value, *overrides)

    def _require_binding_identity(self) -> None:
        if self.record_id != wheel_source_binding_digest(self.to_dict()):
            raise ValueError(f"{self._binding_label} binding identity changed")


@dataclass(frozen=True, init=False, repr=False, eq=False)
class _ExternalWheelBindingMethods(_WheelSourceBindingMethods):
    """Seal captured Wheel Source metadata before constructing its nominal receipt."""

    __slots__ = ()
    record_revision: int
    store_id: str
    namespace_id: str
    scope_id: str
    original_source: str
    wheel_filename: str

    @classmethod
    def _wheel_identity_fields(cls, wheel_filename: str) -> dict[str, str]:
        raise NotImplementedError

    @classmethod
    def create(
        cls,
        *,
        record_revision: int,
        store_id: str,
        namespace_id: str,
        scope_id: str,
        original_source: str,
        wheel_filename: str,
        artifact_digest: str,
    ) -> Self:
        return cls._seal_binding(
            **cls._wheel_identity_fields(wheel_filename),
            record_revision=record_revision,
            store_id=store_id,
            namespace_id=namespace_id,
            scope_id=scope_id,
            original_source=original_source,
            wheel_filename=wheel_filename,
            artifact_digest=artifact_digest,
        )


@dataclass(frozen=True, init=False, repr=False, eq=False)
class _DataWheelBindingMethods(_ExternalWheelBindingMethods):
    """Use the controlled Plugin filename as the original binding identity."""

    __slots__ = ()
    plugin_id: str
    version: str
    artifact_digest: str
    record_id: str
    _wheel_name: ClassVar[re.Pattern[str]]
    _max_wheel_filename: ClassVar[int]
    _data_trust_class: ClassVar[str]

    @classmethod
    def _wheel_identity_fields(cls, wheel_filename: str) -> dict[str, str]:
        return plugin_wheel_identity_fields(
            wheel_filename, cls._wheel_name, cls._binding_label
        )

    def __post_init__(self) -> None:
        if (
            not plugin_wheel_source_fields_match(
                self,
                self._wheel_name.fullmatch(self.wheel_filename),
                maximum_filename=self._max_wheel_filename,
            )
            or _SOURCE_RECORD_DIGEST.fullmatch(self.record_id) is None
        ):
            raise ValueError(f"{self._binding_label} binding is invalid")
        self._require_binding_identity()

    def policy_binding(self, source_root: Path) -> PackageProductLocalWheelBindingV1:
        return project_plugin_wheel_binding(
            self, source_root, trust_class=self._data_trust_class
        )


_DataWheelBindingMethods._bind_record_schema()


@dataclass(frozen=True, init=False, repr=False, eq=False)
class _WorkerWheelBindingMethods(_WheelSourceBindingMethods):
    """Validate and seal an inert Worker Wheel Source and its exact admission."""

    __slots__ = ()
    record_revision: int
    store_id: str
    namespace_id: str
    scope_id: str
    original_source: str
    wheel_filename: str
    plugin_id: str
    version: str
    artifact_digest: str
    admission: PackageProductLocalWorkerAdmissionV1
    record_id: str

    _binding_label = "External Worker Wheel"
    _sort_binding_fields = True
    _wheel_name: ClassVar[re.Pattern[str]]
    _max_wheel_filename: ClassVar[int]

    def __post_init__(self) -> None:
        if not all(
            isinstance(getattr(self, field.attribute), str)
            for field in self._binding_schema.fields
            if field.attribute not in {"record_revision", "admission"}
        ):
            raise ValueError(f"{self._binding_label} binding fields are invalid")
        match = self._wheel_name.fullmatch(self.wheel_filename)
        platform = (
            "windows-amd64"
            if match is not None and match["tag"] == "win_amd64"
            else "linux-x86_64"
        )
        if (
            not plugin_wheel_source_fields_match(
                self, match, maximum_filename=self._max_wheel_filename
            )
            or not isinstance(self.admission, PackageProductLocalWorkerAdmissionV1)
            or self.admission.native_platform != platform
            or _SOURCE_RECORD_DIGEST.fullmatch(self.record_id) is None
        ):
            raise ValueError(f"{self._binding_label} binding is invalid")
        self._require_binding_identity()

    @classmethod
    def create(
        cls,
        *,
        record_revision: int,
        store_id: str,
        namespace_id: str,
        scope_id: str,
        original_source: str,
        wheel_filename: str,
        artifact_digest: str,
        admission: PackageProductLocalWorkerAdmissionV1,
    ) -> Self:
        return cls._seal_binding(
            record_revision=record_revision,
            store_id=store_id,
            namespace_id=namespace_id,
            scope_id=scope_id,
            original_source=original_source,
            wheel_filename=wheel_filename,
            **plugin_wheel_identity_fields(
                wheel_filename, cls._wheel_name, cls._binding_label
            ),
            artifact_digest=artifact_digest,
            admission=admission,
        )

    def policy_binding(self, source_root: Path) -> PackageProductLocalWheelBindingV1:
        return project_plugin_wheel_binding(
            self,
            source_root,
            trust_class="local-worker-candidate",
            admission=self.admission,
        )


_WorkerWheelBindingMethods._bind_record_schema(
    RecordField(
        "admission",
        decoder=PackageProductLocalWorkerAdmissionV1._from_record_payload,
        encoder=PackageProductLocalWorkerAdmissionV1._to_record_payload,
    ),
)


def plugin_wheel_identity_fields(
    wheel_filename: str,
    pattern: re.Pattern[str],
    label: str,
) -> dict[str, str]:
    match = pattern.fullmatch(wheel_filename)
    if match is None:
        raise ValueError(f"{label} filename is unsupported")
    return {"plugin_id": match["plugin"], "version": match["version"]}


def project_plugin_wheel_binding(
    record: _PluginSourceRecord,
    source_root: Path,
    *,
    trust_class: str,
    admission: PackageProductLocalWorkerAdmissionV1 | None = None,
) -> PackageProductLocalWheelBindingV1:
    return PackageProductLocalWheelBindingV1(
        source_identity=str(source_root / record.wheel_filename),
        requested_package=f"{record.plugin_id}=={record.version}",
        plugin_id=record.plugin_id,
        artifact_digest=record.artifact_digest,
        plugin_manifest_path=f"{record.plugin_id}/plugin.json",
        source_trust_class=trust_class,
        worker_admission=admission,
    )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._local_source_catalog"
)
