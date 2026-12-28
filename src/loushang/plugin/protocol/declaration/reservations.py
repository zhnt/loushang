from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import cast

from loushang.plugin.protocol.contribution_types import (
    PLUGIN_CONTRIBUTION_INDEX_VERSION,
    PLUGIN_CONTRIBUTION_KINDS,
    PLUGIN_CONTRIBUTION_SCHEMAS,
    PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION,
    PLUGIN_LOCAL_WORKER_DECLARATION_DOCUMENT_VERSION,
    PluginContributionExecutionModel,
    PluginContributionKind,
    plugin_contribution_schema_for_index,
)
from loushang.plugin.protocol.declaration.sources import (
    PluginDeclarationSource,
    PluginLocalWorkerConfiguration,
)
from loushang.plugin.protocol.declaration.values import (
    _domain_digest,
    _raise_codec,
    _require_exact_fields,
    _require_object,
    _require_sorted_unique_strings,
    _require_string,
    _require_supported_version,
    _require_union_tag,
    document_digest,
    freeze_json_mapping,
    require_identifier,
    thaw_json,
)

_SUPPORTED_CONTRIBUTION_INDEX_VERSIONS = frozenset(PLUGIN_CONTRIBUTION_SCHEMAS)


@dataclass(frozen=True, slots=True)
class PluginContributionReservation:
    """Exact inert ContributionIndex item and reservation identity v2."""

    contribution_id: str
    kind: PluginContributionKind
    owner: str
    declaration_source: PluginDeclarationSource
    contribution_execution_model: PluginContributionExecutionModel
    requested_authorities: tuple[str, ...]
    configuration: Mapping[str, object] = field(default_factory=dict)
    required: bool = True
    worker_configuration: PluginLocalWorkerConfiguration | None = None
    index_version: int = field(
        default=PLUGIN_CONTRIBUTION_INDEX_VERSION,
        repr=False,
    )

    def __post_init__(self) -> None:
        require_identifier(self.contribution_id, name="contribution id")
        require_identifier(self.owner, name="contribution owner")
        schema = plugin_contribution_schema_for_index(self.index_version)
        if type(self.kind) is not str or self.kind not in PLUGIN_CONTRIBUTION_KINDS:
            raise ValueError("Unsupported Plugin contribution kind")
        if type(self.declaration_source) is not PluginDeclarationSource:
            raise TypeError("Plugin contribution requires a declaration source")
        if schema is None:
            raise ValueError("Unsupported Plugin contribution index version")
        if (
            type(self.contribution_execution_model) is not str
            or self.contribution_execution_model not in schema.execution_models
        ):
            raise ValueError("Unsupported Plugin contribution execution model")
        if self.declaration_source.kind == "document":
            expected_document_version = schema.declaration_document_version
            if self.declaration_source.schema_version != expected_document_version:
                raise ValueError(
                    f"Plugin contribution index v{self.index_version} requires "
                    f"declaration document v{expected_document_version}"
                )
        rule = schema.rule_for(self.kind)
        assert rule is not None
        if self.contribution_execution_model not in rule.execution_models:
            if self.contribution_execution_model == "local_worker":
                raise ValueError(
                    "Plugin local Worker is not supported for this contribution kind"
                )
            if rule.execution_models == frozenset({"data_only"}):
                raise ValueError(f"{self.kind} contribution must be data-only")
            raise ValueError(
                f"{self.kind} contribution must be in-process or an admitted local Worker"
            )
        if any(type(item) is not str for item in self.requested_authorities):
            raise TypeError("Plugin requested authorities must be strings")
        if tuple(sorted(self.requested_authorities)) != self.requested_authorities:
            raise ValueError("Plugin requested authorities must be sorted")
        if len(self.requested_authorities) != len(set(self.requested_authorities)):
            raise ValueError("Plugin requested authorities must be unique")
        for authority in self.requested_authorities:
            require_identifier(authority, name="requested authority")
        if self.requested_authorities and not rule.permits_requested_authorities(
            self.contribution_execution_model
        ):
            if self.contribution_execution_model == "local_worker":
                raise ValueError(
                    "Plugin local Worker cannot receive ambient requested authorities"
                )
            raise ValueError(f"{self.kind} contribution cannot request authorities")
        object.__setattr__(
            self, "configuration", freeze_json_mapping(self.configuration)
        )
        if type(self.required) is not bool:
            raise TypeError("Plugin contribution required must be a boolean")
        if self.contribution_execution_model == "local_worker":
            if self.index_version != PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION:
                raise ValueError("Plugin local Worker requires contribution index v3")
            if "local_worker" not in rule.execution_models:
                raise ValueError(
                    "Plugin local Worker is not supported for this contribution kind"
                )
            if (
                self.declaration_source.kind != "document"
                or self.declaration_source.schema_version
                != PLUGIN_LOCAL_WORKER_DECLARATION_DOCUMENT_VERSION
            ):
                raise ValueError(
                    "Plugin local Worker requires a declaration document v2 source"
                )
            if type(self.worker_configuration) is not PluginLocalWorkerConfiguration:
                raise TypeError(
                    "Plugin local Worker requires a typed Worker configuration"
                )
            if self.configuration:
                raise ValueError(
                    "Plugin local Worker configuration must use the versioned Worker field"
                )
        elif self.worker_configuration is not None:
            raise ValueError(
                "Only a Plugin local Worker may carry Worker configuration"
            )

    @property
    def source_descriptor_fingerprint(self) -> str:
        return self.declaration_source.fingerprint

    @property
    def fingerprint(self) -> str:
        return _domain_digest(
            f"loushang.plugin-contribution-reservation/v{self.index_version}",
            reservation=self.to_dict(),
        )

    @property
    def configuration_fingerprint(self) -> str:
        """Temporary process-local v1 selection projection; never a wire peer."""

        return document_digest(dict(self.configuration))

    def to_dict(self) -> dict[str, object]:
        document: dict[str, object] = {
            "configuration": thaw_json(self.configuration),
            "contributionExecutionModel": self.contribution_execution_model,
            "declarationSource": self.declaration_source.to_dict(),
            "id": self.contribution_id,
            "kind": self.kind,
            "owner": self.owner,
            "requestedAuthorities": list(self.requested_authorities),
            "required": self.required,
        }
        if self.index_version == PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION:
            document["workerConfiguration"] = (
                None
                if self.worker_configuration is None
                else self.worker_configuration.to_dict()
            )
        return document

    @classmethod
    def from_dict(
        cls,
        value: object,
        *,
        index_version: int = PLUGIN_CONTRIBUTION_INDEX_VERSION,
    ) -> PluginContributionReservation:
        document = _require_object(value, name="Plugin contribution reservation")
        if (
            type(index_version) is not int
            or index_version not in _SUPPORTED_CONTRIBUTION_INDEX_VERSIONS
        ):
            _raise_codec(
                "unsupported_plugin_contribution_index_version",
                "Unsupported Plugin contribution index version",
            )
        keys = {
            "configuration",
            "contributionExecutionModel",
            "declarationSource",
            "id",
            "kind",
            "owner",
            "requestedAuthorities",
            "required",
        }
        if index_version == PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION:
            keys.add("workerConfiguration")
        _require_exact_fields(
            document,
            keys=keys,
            name="Plugin contribution reservation",
        )
        contribution_id = _require_string(document["id"], name="contribution id")
        kind = _require_union_tag(
            document,
            key="kind",
            supported=PLUGIN_CONTRIBUTION_KINDS,
            code="unsupported_plugin_contribution_kind",
        )
        owner = _require_string(document["owner"], name="contribution owner")
        schema = plugin_contribution_schema_for_index(index_version)
        assert schema is not None
        execution_model = _require_union_tag(
            document,
            key="contributionExecutionModel",
            supported=schema.execution_models,
            code="unsupported_plugin_contribution_execution_model",
        )
        authorities = _require_sorted_unique_strings(
            document["requestedAuthorities"], name="Plugin requestedAuthorities"
        )
        configuration = document["configuration"]
        if not isinstance(configuration, dict):
            _raise_codec(
                "plugin_declaration_field_type_mismatch",
                "Plugin contribution configuration must be an object",
            )
        required = document["required"]
        if type(required) is not bool:
            _raise_codec(
                "plugin_declaration_field_type_mismatch",
                "Plugin contribution required must be a boolean",
            )
        rule = schema.rule_for(kind)
        assert rule is not None
        if execution_model not in rule.execution_models:
            if execution_model == "local_worker":
                _raise_codec(
                    "plugin_declaration_field_value_mismatch",
                    "Plugin local Worker is not supported for this contribution kind",
                )
            expected = (
                "data_only"
                if rule.execution_models == frozenset({"data_only"})
                else "in_process or local_worker"
            )
            _raise_codec(
                "unsupported_plugin_contribution_execution_model",
                f"{kind} contribution must use {expected}",
            )
        if authorities and not rule.permits_requested_authorities(execution_model):
            if execution_model == "local_worker":
                _raise_codec(
                    "plugin_declaration_field_value_mismatch",
                    "Plugin local Worker cannot receive ambient requested authorities",
                )
            _raise_codec(
                "plugin_declaration_field_value_mismatch",
                f"{kind} contribution cannot request authorities",
            )
        source = PluginDeclarationSource.from_dict(document["declarationSource"])
        worker_configuration = None
        if index_version == PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION:
            worker_value = document["workerConfiguration"]
            if worker_value is not None:
                worker_configuration = PluginLocalWorkerConfiguration.from_dict(
                    worker_value
                )
        try:
            return cls(
                contribution_id=contribution_id,
                kind=cast(PluginContributionKind, kind),
                owner=owner,
                declaration_source=source,
                contribution_execution_model=cast(
                    PluginContributionExecutionModel, execution_model
                ),
                requested_authorities=authorities,
                configuration=configuration,
                required=required,
                worker_configuration=worker_configuration,
                index_version=index_version,
            )
        except (TypeError, ValueError) as exc:
            _raise_codec(
                "plugin_declaration_field_value_mismatch",
                f"Invalid Plugin contribution reservation: {exc}",
                cause=exc,
            )


@dataclass(frozen=True, slots=True)
class PluginContributionIndex:
    """Exact inert contribution reservation index v2 or local-Worker v3."""

    items: tuple[PluginContributionReservation, ...] = ()
    version: int = PLUGIN_CONTRIBUTION_INDEX_VERSION

    def __post_init__(self) -> None:
        if (
            type(self.version) is not int
            or self.version not in _SUPPORTED_CONTRIBUTION_INDEX_VERSIONS
        ):
            raise ValueError("Unsupported Plugin contribution index version")
        if any(
            not isinstance(item, PluginContributionReservation) for item in self.items
        ):
            raise TypeError("Plugin contribution index items have an invalid type")
        identities = tuple(item.contribution_id for item in self.items)
        if identities != tuple(sorted(identities)):
            raise ValueError("Plugin contribution index items must be sorted")
        if len(identities) != len(set(identities)):
            raise ValueError("Plugin contribution index contains duplicate identities")
        if any(item.index_version != self.version for item in self.items):
            raise ValueError(
                "Plugin contribution reservation version must match its index"
            )
        if self.version == PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION and not any(
            item.contribution_execution_model == "local_worker" for item in self.items
        ):
            raise ValueError(
                "Plugin contribution index v3 requires a local Worker contribution"
            )

    @property
    def fingerprint(self) -> str:
        return _domain_digest(
            f"loushang.plugin-contribution-index/v{self.version}",
            index=self.to_dict(),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "items": [item.to_dict() for item in self.items],
            "version": self.version,
        }

    @classmethod
    def from_dict(cls, value: object) -> PluginContributionIndex:
        document = _require_object(value, name="Plugin contribution index")
        version = _require_supported_version(
            document,
            key="version",
            supported=_SUPPORTED_CONTRIBUTION_INDEX_VERSIONS,
            code="unsupported_plugin_contribution_index_version",
        )
        _require_exact_fields(
            document, keys={"items", "version"}, name="Plugin contribution index"
        )
        items = document["items"]
        if not isinstance(items, list):
            _raise_codec(
                "plugin_declaration_field_type_mismatch",
                "Plugin contribution index items must be a list",
            )
        decoded = tuple(
            PluginContributionReservation.from_dict(item, index_version=version)
            for item in items
        )
        identities = tuple(item.contribution_id for item in decoded)
        if identities != tuple(sorted(identities)):
            _raise_codec(
                "plugin_contribution_index_unsorted",
                "Plugin contribution index items must be contribution-id sorted",
            )
        if len(identities) != len(set(identities)):
            _raise_codec(
                "duplicate_plugin_contribution_identity",
                "Plugin contribution index contains duplicate identities",
            )
        if version == PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION and not any(
            item.contribution_execution_model == "local_worker" for item in decoded
        ):
            _raise_codec(
                "plugin_local_worker_contribution_missing",
                "Plugin contribution index v3 requires a local Worker contribution",
            )
        return cls(items=decoded, version=version)
