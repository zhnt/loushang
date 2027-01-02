from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from hashlib import sha256

from loushang.plugin.protocol.contribution_types import (
    PLUGIN_CONTRIBUTION_SCHEMAS_BY_IR_VERSION,
    PLUGIN_DECLARATION_DOCUMENT_VERSION,
    PLUGIN_LOCAL_WORKER_DECLARATION_DOCUMENT_VERSION,
)
from loushang.plugin.protocol.declaration.envelopes import PluginDeclaration
from loushang.plugin.protocol.declaration.matching import compare_declarations
from loushang.plugin.protocol.declaration.reservations import (
    PluginContributionReservation,
)
from loushang.plugin.protocol.declaration.sources import (
    _SUPPORTED_DECLARATION_DOCUMENT_VERSIONS,
)
from loushang.plugin.protocol.declaration.values import (
    _raise_codec,
    _require_exact_fields,
    _require_object,
    _require_supported_version,
    encode_document,
)

MAX_PLUGIN_DECLARATIONS_PER_DOCUMENT = 1_024


@dataclass(frozen=True, slots=True)
class PluginDeclarationDocument:
    """Canonical non-empty declaration document envelope v1 or Worker v2."""

    declarations: tuple[PluginDeclaration, ...]
    document_version: int = PLUGIN_DECLARATION_DOCUMENT_VERSION

    def __post_init__(self) -> None:
        if (
            type(self.document_version) is not int
            or self.document_version not in _SUPPORTED_DECLARATION_DOCUMENT_VERSIONS
        ):
            raise ValueError("Unsupported Plugin declaration document version")
        if not self.declarations:
            raise ValueError("Plugin declaration document must not be empty")
        if len(self.declarations) > MAX_PLUGIN_DECLARATIONS_PER_DOCUMENT:
            raise ValueError("Plugin declaration document has too many declarations")
        if any(not isinstance(item, PluginDeclaration) for item in self.declarations):
            raise TypeError(
                "Plugin declaration document contains an invalid declaration"
            )
        identities = tuple(
            (item.plugin_id, item.contribution_id) for item in self.declarations
        )
        if identities != tuple(sorted(identities)):
            raise ValueError("Plugin declaration document must be sorted")
        if len(identities) != len(set(identities)):
            raise ValueError(
                "Plugin declaration document contains duplicate identities"
            )
        if any(
            PLUGIN_CONTRIBUTION_SCHEMAS_BY_IR_VERSION[
                item.ir_version
            ].declaration_document_version
            != self.document_version
            for item in self.declarations
        ):
            raise ValueError(
                "Plugin declaration IR version must match its document version"
            )
        if (
            self.document_version == PLUGIN_LOCAL_WORKER_DECLARATION_DOCUMENT_VERSION
            and not any(
                item.contribution_execution_model == "local_worker"
                for item in self.declarations
            )
        ):
            raise ValueError(
                "Plugin declaration document v2 requires a local Worker declaration"
            )

    def matches_reservations(
        self,
        plugin_id: str,
        reservations: Iterable[PluginContributionReservation],
    ) -> bool:
        """Check the stored declaration identities against their manifest reservations."""
        result = compare_declarations(
            self.declarations, ((plugin_id, item) for item in reservations)
        )
        return (
            result.exact_keys
            and not result.mismatches
            and all(item.source_kind == "document" for item in self.declarations)
        )

    @property
    def bytes_digest(self) -> str:
        return sha256(encode_document(self.to_dict())).hexdigest()

    def to_dict(self) -> dict[str, object]:
        return {
            "declarations": [item.to_dict() for item in self.declarations],
            "documentVersion": self.document_version,
        }

    @classmethod
    def from_dict(cls, value: object) -> PluginDeclarationDocument:
        document = _require_object(value, name="Plugin declaration document")
        document_version = _require_supported_version(
            document,
            key="documentVersion",
            supported=_SUPPORTED_DECLARATION_DOCUMENT_VERSIONS,
            code="unsupported_plugin_declaration_document_version",
        )
        _require_exact_fields(
            document,
            keys={"declarations", "documentVersion"},
            name="Plugin declaration document",
        )
        declarations = document["declarations"]
        if not isinstance(declarations, list):
            _raise_codec(
                "plugin_declaration_field_type_mismatch",
                "Plugin declaration document declarations must be a list",
            )
        if not declarations:
            _raise_codec(
                "plugin_declaration_field_value_mismatch",
                "Plugin declaration document must not be empty",
            )
        if len(declarations) > MAX_PLUGIN_DECLARATIONS_PER_DOCUMENT:
            _raise_codec(
                "plugin_declaration_document_too_many_declarations",
                "Plugin declaration document has too many declarations",
            )
        decoded = tuple(PluginDeclaration.from_dict(item) for item in declarations)
        identities = tuple((item.plugin_id, item.contribution_id) for item in decoded)
        if identities != tuple(sorted(identities)):
            _raise_codec(
                "plugin_declaration_document_unsorted",
                "Plugin declaration document declarations must be sorted",
            )
        if len(identities) != len(set(identities)):
            _raise_codec(
                "duplicate_plugin_declaration_identity",
                "Plugin declaration document contains duplicate identities",
            )
        if (
            document_version == PLUGIN_LOCAL_WORKER_DECLARATION_DOCUMENT_VERSION
            and not any(
                item.contribution_execution_model == "local_worker" for item in decoded
            )
        ):
            _raise_codec(
                "plugin_local_worker_declaration_missing",
                "Plugin declaration document v2 requires a local Worker declaration",
            )
        try:
            return cls(
                declarations=decoded,
                document_version=document_version,
            )
        except (TypeError, ValueError) as exc:
            _raise_codec(
                "plugin_declaration_document_version_mismatch",
                f"Invalid Plugin declaration document: {exc}",
                cause=exc,
            )
