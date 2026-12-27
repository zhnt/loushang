from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Literal

from loushang.plugin.protocol.contribution_types import (
    PLUGIN_CONTRIBUTION_SCHEMAS,
    PLUGIN_DECLARATION_DOCUMENT_VERSION,
)
from loushang.plugin.protocol.declaration.values import (
    PluginDeclarationCodecError,
    _domain_digest,
    _raise_codec,
    _require_exact_fields,
    _require_integer,
    _require_object,
    _require_string,
    _require_union_tag,
    _require_version,
    require_identifier,
)
from loushang.plugin.protocol.locators import (
    canonical_plugin_relative_path,
    parse_plugin_entrypoint,
)

PLUGIN_DECLARATION_SOURCE_VERSION = 1
PLUGIN_LOCAL_WORKER_CONFIGURATION_VERSION = 1
PLUGIN_DECLARATION_DOCUMENT_MEDIA_TYPE = (
    "application/vnd.loushang.plugin-declarations+json"
)
PLUGIN_DECLARATION_DOCUMENT_SCHEMA_ID = "loushang.plugin-declaration-document"
PluginDeclarationSourceKind = Literal["document", "in_process"]
_SUPPORTED_DECLARATION_DOCUMENT_VERSIONS = frozenset(
    schema.declaration_document_version
    for schema in PLUGIN_CONTRIBUTION_SCHEMAS.values()
)
_MAX_LOCAL_WORKER_IDENTIFIER_LENGTH = 128


@dataclass(frozen=True, slots=True)
class PluginLocalWorkerConfiguration:
    """Inert, authority-free local Worker topology descriptor v1."""

    entrypoint: str
    protocol: str
    protocol_version: int
    configuration_version: int = PLUGIN_LOCAL_WORKER_CONFIGURATION_VERSION

    def __post_init__(self) -> None:
        if (
            type(self.configuration_version) is not int
            or self.configuration_version != PLUGIN_LOCAL_WORKER_CONFIGURATION_VERSION
        ):
            raise ValueError("Unsupported Plugin local Worker configuration version")
        path = canonical_plugin_relative_path(self.entrypoint)
        if path.as_posix() in {"", "."}:
            raise ValueError("Plugin local Worker entrypoint must name a file")
        require_identifier(self.protocol, name="Worker protocol")
        if len(self.protocol) > _MAX_LOCAL_WORKER_IDENTIFIER_LENGTH:
            raise ValueError("Worker protocol must be a bounded identifier")
        if type(self.protocol_version) is not int or self.protocol_version < 1:
            raise ValueError("Plugin local Worker protocol version must be positive")
        object.__setattr__(self, "entrypoint", path.as_posix())

    @property
    def fingerprint(self) -> str:
        return _domain_digest(
            "loushang.plugin-local-worker-configuration/v1",
            configuration=self.to_dict(),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "configurationVersion": self.configuration_version,
            "entrypoint": self.entrypoint,
            "protocol": self.protocol,
            "protocolVersion": self.protocol_version,
        }

    @classmethod
    def from_dict(cls, value: object) -> PluginLocalWorkerConfiguration:
        document = _require_object(value, name="Plugin local Worker configuration")
        _require_exact_fields(
            document,
            keys={
                "configurationVersion",
                "entrypoint",
                "protocol",
                "protocolVersion",
            },
            name="Plugin local Worker configuration",
        )
        _require_version(
            document,
            key="configurationVersion",
            supported=PLUGIN_LOCAL_WORKER_CONFIGURATION_VERSION,
            code="unsupported_plugin_local_worker_configuration_version",
        )
        try:
            return cls(
                entrypoint=_require_string(
                    document["entrypoint"], name="Worker entrypoint"
                ),
                protocol=_require_string(document["protocol"], name="Worker protocol"),
                protocol_version=_require_integer(
                    document["protocolVersion"], name="Worker protocolVersion"
                ),
            )
        except PluginDeclarationCodecError:
            raise
        except (TypeError, ValueError) as exc:
            _raise_codec(
                "plugin_local_worker_configuration_invalid",
                f"Invalid Plugin local Worker configuration: {exc}",
                cause=exc,
            )


@dataclass(frozen=True, slots=True)
class PluginDeclarationSource:
    """Exact revision-independent declaration-source union v1."""

    kind: PluginDeclarationSourceKind
    locator: str | None = None
    entrypoint: str | None = None
    media_type: str | None = None
    schema_id: str | None = None
    schema_version: int | None = None
    source_version: int = PLUGIN_DECLARATION_SOURCE_VERSION

    def __post_init__(self) -> None:
        if (
            type(self.source_version) is not int
            or self.source_version != PLUGIN_DECLARATION_SOURCE_VERSION
        ):
            raise ValueError("Unsupported Plugin declaration source version")
        if type(self.kind) is not str:
            raise ValueError("Unsupported Plugin declaration source kind")
        if self.kind == "document":
            if (
                self.entrypoint is not None
                or type(self.media_type) is not str
                or self.media_type != PLUGIN_DECLARATION_DOCUMENT_MEDIA_TYPE
                or type(self.schema_id) is not str
                or self.schema_id != PLUGIN_DECLARATION_DOCUMENT_SCHEMA_ID
                or type(self.schema_version) is not int
                or self.schema_version not in _SUPPORTED_DECLARATION_DOCUMENT_VERSIONS
            ):
                raise ValueError("Invalid document Plugin declaration source")
            path = canonical_plugin_relative_path(self.locator)
            if path.suffix != ".json":
                raise ValueError("Plugin declaration document must be a JSON path")
            object.__setattr__(self, "locator", path.as_posix())
            return
        if self.kind == "in_process":
            if any(
                value is not None
                for value in (
                    self.locator,
                    self.media_type,
                    self.schema_id,
                    self.schema_version,
                )
            ):
                raise ValueError("Invalid in-process Plugin declaration source")
            path, symbol = parse_plugin_entrypoint(self.entrypoint)
            object.__setattr__(self, "entrypoint", f"{path.as_posix()}:{symbol}")
            return
        raise ValueError("Unsupported Plugin declaration source kind")

    @classmethod
    def document(
        cls,
        locator: str,
        *,
        schema_version: int = PLUGIN_DECLARATION_DOCUMENT_VERSION,
    ) -> PluginDeclarationSource:
        return cls(
            kind="document",
            locator=locator,
            media_type=PLUGIN_DECLARATION_DOCUMENT_MEDIA_TYPE,
            schema_id=PLUGIN_DECLARATION_DOCUMENT_SCHEMA_ID,
            schema_version=schema_version,
        )

    @classmethod
    def in_process(cls, entrypoint: str) -> PluginDeclarationSource:
        return cls(kind="in_process", entrypoint=entrypoint)

    @property
    def relative_path(self) -> PurePosixPath:
        if self.kind == "document":
            assert self.locator is not None
            return PurePosixPath(self.locator)
        assert self.entrypoint is not None
        path, _ = parse_plugin_entrypoint(self.entrypoint)
        return path

    @property
    def fingerprint(self) -> str:
        return _domain_digest(
            "loushang.plugin-declaration-source-descriptor/v1",
            source=self.to_dict(),
        )

    def to_dict(self) -> dict[str, object]:
        if self.kind == "document":
            assert self.locator is not None
            assert self.media_type is not None
            assert self.schema_id is not None
            assert self.schema_version is not None
            return {
                "kind": self.kind,
                "locator": self.locator,
                "mediaType": self.media_type,
                "schemaId": self.schema_id,
                "schemaVersion": self.schema_version,
                "sourceVersion": self.source_version,
            }
        assert self.entrypoint is not None
        return {
            "entrypoint": self.entrypoint,
            "kind": self.kind,
            "sourceVersion": self.source_version,
        }

    @classmethod
    def from_dict(cls, value: object) -> PluginDeclarationSource:
        document = _require_object(value, name="Plugin declaration source")
        _require_version(
            document,
            key="sourceVersion",
            supported=PLUGIN_DECLARATION_SOURCE_VERSION,
            code="unsupported_plugin_declaration_source_version",
        )
        kind = _require_union_tag(
            document,
            key="kind",
            supported={"document", "in_process"},
            code="unsupported_plugin_declaration_source_kind",
        )
        if kind == "document":
            _require_exact_fields(
                document,
                keys={
                    "kind",
                    "locator",
                    "mediaType",
                    "schemaId",
                    "schemaVersion",
                    "sourceVersion",
                },
                name="document Plugin declaration source",
            )
            locator = _require_string(document["locator"], name="source locator")
            media_type = _require_string(document["mediaType"], name="source mediaType")
            schema_id = _require_string(document["schemaId"], name="source schemaId")
            schema_version = _require_integer(
                document["schemaVersion"], name="source schemaVersion"
            )
            if schema_version not in _SUPPORTED_DECLARATION_DOCUMENT_VERSIONS:
                _raise_codec(
                    "unsupported_plugin_declaration_document_version",
                    "Unsupported Plugin declaration document schema version",
                )
            if (
                media_type != PLUGIN_DECLARATION_DOCUMENT_MEDIA_TYPE
                or schema_id != PLUGIN_DECLARATION_DOCUMENT_SCHEMA_ID
            ):
                _raise_codec(
                    "plugin_declaration_field_value_mismatch",
                    "Plugin declaration document source schema identity is invalid",
                )
            try:
                return cls.document(locator, schema_version=schema_version)
            except (TypeError, ValueError) as exc:
                _raise_codec(
                    "plugin_declaration_field_value_mismatch",
                    f"Invalid Plugin declaration document locator: {exc}",
                    cause=exc,
                )
        _require_exact_fields(
            document,
            keys={"entrypoint", "kind", "sourceVersion"},
            name="in-process Plugin declaration source",
        )
        entrypoint = _require_string(document["entrypoint"], name="source entrypoint")
        try:
            return cls.in_process(entrypoint)
        except (TypeError, ValueError) as exc:
            _raise_codec(
                "plugin_declaration_field_value_mismatch",
                f"Invalid Plugin declaration entrypoint: {exc}",
                cause=exc,
            )
