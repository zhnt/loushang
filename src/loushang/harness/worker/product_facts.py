"""Worker opt-in and native closure evidence with the deployed wire contracts."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from re import Pattern
from typing import ClassVar, Self

from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    RecordSchema,
)

from .history._base_codec import retain_history_value_identity
from .product_activation import (
    _POSIX_QUERY_CONTAINED_PROFILE_ID,
    _WINDOWS_LPAC_PROFILE_ID,
)


@dataclass(frozen=True, slots=True)
class _ProductWorkerFactPolicy:
    max_text: int
    identifier: Pattern[str]
    opaque: Pattern[str]
    digest: Pattern[str]
    native_profiles: Mapping[str, str]
    label: str


@dataclass(frozen=True, init=False, repr=False, eq=False)
class ProductWorkerOptInFacts:
    __slots__ = ()
    plugin_id: str
    contribution_id: str
    owner_id: str
    artifact_digest: str
    native_platform: str
    owner_selection_generation: int
    kill_switch_generation: int
    require_worker: bool

    _fact_policy: ClassVar[_ProductWorkerFactPolicy]
    _record_schema: ClassVar[RecordSchema]

    def __post_init__(self) -> None:
        policy = self._fact_policy
        self._validate_opt_in(
            max_text=policy.max_text, identifier=policy.identifier,
            digest=policy.digest, native_profiles=policy.native_profiles,
            label=policy.label,
        )

    def to_dict(self) -> dict[str, object]:
        return self._record_schema.encode(self, sort_keys=True)

    @classmethod
    def _decode_opt_in(cls, value: object) -> Self:
        schema = cls._record_schema
        if type(value) is not dict or set(value) != schema.keys:
            raise ValueError(f"{cls._fact_policy.label} opt-in record is invalid")
        return schema.decode(cls, value)

    def _validate_opt_in(
        self,
        *,
        max_text: int,
        identifier: Pattern[str],
        digest: Pattern[str],
        native_profiles: Mapping[str, str],
        label: str,
    ) -> None:
        for value in (self.plugin_id, self.contribution_id, self.owner_id):
            if (
                not isinstance(value, str)
                or len(value) > max_text
                or identifier.fullmatch(value) is None
            ):
                raise ValueError(f"{label} opt-in identity is invalid")
        if (
            not isinstance(self.artifact_digest, str)
            or digest.fullmatch(self.artifact_digest) is None
        ):
            raise ValueError(f"{label} opt-in digest is invalid")
        if (
            not isinstance(self.native_platform, str)
            or self.native_platform not in native_profiles
        ):
            raise ValueError(f"{label} opt-in platform is unsupported")
        if (
            type(self.owner_selection_generation) is not int
            or self.owner_selection_generation < 1
            or type(self.kill_switch_generation) is not int
            or self.kill_switch_generation < 0
            or type(self.require_worker) is not bool
        ):
            raise ValueError(f"{label} opt-in generation or requiredness is invalid")


@dataclass(frozen=True, init=False, repr=False, eq=False)
class ProductWorkerNativeClosureFacts:
    __slots__ = ()
    native_platform: str
    native_profile_catalog_revision: str
    containment_launcher_digest: str
    containment_profile_digest: str

    _fact_policy: ClassVar[_ProductWorkerFactPolicy]
    _record_schema: ClassVar[RecordSchema]

    def __post_init__(self) -> None:
        policy = self._fact_policy
        self._validate_native_closure(
            max_text=policy.max_text, opaque=policy.opaque,
            digest=policy.digest, native_profiles=policy.native_profiles,
            label=policy.label,
        )

    def to_dict(self) -> dict[str, object]:
        return self._record_schema.encode(self)

    def _validate_native_closure(
        self,
        *,
        max_text: int,
        opaque: Pattern[str],
        digest: Pattern[str],
        native_profiles: Mapping[str, str],
        label: str,
    ) -> None:
        if (
            not isinstance(self.native_platform, str)
            or self.native_platform not in native_profiles
            or not isinstance(self.native_profile_catalog_revision, str)
            or len(self.native_profile_catalog_revision) > max_text
            or opaque.fullmatch(self.native_profile_catalog_revision) is None
        ):
            raise ValueError(f"{label} native closure identity is invalid")
        for value in (
            self.containment_launcher_digest,
            self.containment_profile_digest,
        ):
            if not isinstance(value, str) or digest.fullmatch(value) is None:
                raise ValueError(f"{label} native closure digest is invalid")


_IDENTIFIER = re.compile(r"[a-z0-9](?:[a-z0-9._-]*[a-z0-9])?\Z")
_OPAQUE = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._:@+-]*[A-Za-z0-9])?\Z")
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_NATIVE_PROFILES = {
    "linux-x86_64": _POSIX_QUERY_CONTAINED_PROFILE_ID,
    "windows-amd64": _WINDOWS_LPAC_PROFILE_ID,
}
_FACT_POLICY = _ProductWorkerFactPolicy(
    max_text=128,
    identifier=_IDENTIFIER,
    opaque=_OPAQUE,
    digest=_DIGEST,
    native_profiles=_NATIVE_PROFILES,
    label="Coding Worker",
)


@compatibility_record
class CodingWorkerOptInV1(ProductWorkerOptInFacts):
    """An exact per-install decision input; this record grants no authority."""

    _fact_policy = _FACT_POLICY

    @classmethod
    def from_dict(cls, value: object) -> CodingWorkerOptInV1:
        return cls._decode_opt_in(value)


CodingWorkerOptInV1._record_schema = RecordSchema.for_dataclass(
    CodingWorkerOptInV1, lambda value: value,
)


@compatibility_record
class CodingWorkerNativeClosureV1(ProductWorkerNativeClosureFacts):
    """Authority-free native facts supplied by a separate Product owner."""

    _fact_policy = _FACT_POLICY


CodingWorkerNativeClosureV1._record_schema = RecordSchema.for_dataclass(
    CodingWorkerNativeClosureV1, lambda value: value
)

# The policy type is also visible in the historical records' annotations.
_ProductWorkerFactPolicy.__module__ = "loushang.harness.package_product.product_worker_candidate"


retain_history_value_identity(
    __name__,
    "product_worker_policy",
    CodingWorkerOptInV1,
    CodingWorkerNativeClosureV1,
)
