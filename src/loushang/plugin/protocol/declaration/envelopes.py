from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import cast

from loushang.plugin.protocol.contribution_types import (
    PLUGIN_CONTRIBUTION_KINDS,
    PLUGIN_CONTRIBUTION_SCHEMAS_BY_IR_VERSION,
    PLUGIN_DECLARATION_IR_VERSION,
    PLUGIN_LOCAL_WORKER_DECLARATION_IR_VERSION,
    PluginContributionExecutionModel,
    PluginContributionKind,
    plugin_contribution_schema_for_ir,
)
from loushang.plugin.protocol.declaration.sources import (
    PluginDeclarationSourceKind,
    PluginLocalWorkerConfiguration,
)
from loushang.plugin.protocol.declaration.values import (
    PluginDeclarationCodecError,
    _domain_digest,
    _raise_codec,
    _require_exact_fields,
    _require_object,
    _require_sha256,
    _require_string,
    _require_supported_version,
    _require_union_tag,
    freeze_json_mapping,
    require_identifier,
    thaw_json,
)

_SUPPORTED_DECLARATION_IR_VERSIONS = frozenset(
    PLUGIN_CONTRIBUTION_SCHEMAS_BY_IR_VERSION
)


@dataclass(frozen=True, slots=True)
class PluginDeclaration:
    """Exact serializable declaration IR v2 or local-Worker IR v3."""

    plugin_id: str
    contribution_id: str
    kind: PluginContributionKind
    owner: str
    reservation_fingerprint: str
    source_descriptor_fingerprint: str
    source_kind: PluginDeclarationSourceKind
    payload: Mapping[str, object]
    ir_version: int = PLUGIN_DECLARATION_IR_VERSION
    contribution_execution_model: PluginContributionExecutionModel | None = None
    worker_configuration: PluginLocalWorkerConfiguration | None = None

    def __post_init__(self) -> None:
        require_identifier(self.plugin_id, name="Plugin id")
        require_identifier(self.contribution_id, name="contribution id")
        require_identifier(self.owner, name="contribution owner")
        if type(self.kind) is not str or self.kind not in PLUGIN_CONTRIBUTION_KINDS:
            raise ValueError("Unsupported Plugin declaration kind")
        schema = plugin_contribution_schema_for_ir(self.ir_version)
        if schema is None:
            raise ValueError("Unsupported Plugin declaration IR version")
        if type(self.source_kind) is not str or self.source_kind not in {
            "document",
            "in_process",
        }:
            raise ValueError("Unsupported Plugin declaration source kind")
        _require_sha256(self.reservation_fingerprint, name="reservation fingerprint")
        _require_sha256(
            self.source_descriptor_fingerprint, name="source descriptor fingerprint"
        )
        object.__setattr__(self, "payload", freeze_json_mapping(self.payload))
        if self.ir_version == PLUGIN_DECLARATION_IR_VERSION:
            if (
                self.contribution_execution_model is not None
                or self.worker_configuration is not None
            ):
                raise ValueError(
                    "Plugin declaration IR v2 cannot carry execution topology"
                )
            return
        if (
            type(self.contribution_execution_model) is not str
            or self.contribution_execution_model not in schema.execution_models
        ):
            raise ValueError(
                "Plugin declaration IR v3 requires a supported execution model"
            )
        rule = schema.rule_for(self.kind)
        assert rule is not None
        if self.contribution_execution_model not in rule.execution_models:
            if self.contribution_execution_model == "local_worker":
                raise ValueError(
                    "Plugin local Worker declaration kind is not supported"
                )
            if rule.execution_models == frozenset({"data_only"}):
                raise ValueError(f"{self.kind} declaration must be data-only")
            raise ValueError(
                f"{self.kind} declaration must be in-process or an admitted local Worker"
            )
        if self.contribution_execution_model == "local_worker":
            if type(self.worker_configuration) is not PluginLocalWorkerConfiguration:
                raise TypeError(
                    "Plugin local Worker declaration requires Worker configuration"
                )
            if self.source_kind != "document":
                raise ValueError(
                    "Plugin local Worker declaration must be document sourced"
                )
        elif self.worker_configuration is not None:
            raise ValueError(
                "Only a Plugin local Worker declaration may carry Worker configuration"
            )

    @property
    def fingerprint(self) -> str:
        return _domain_digest(
            f"loushang.plugin-declaration/v{self.ir_version}",
            declaration=self.to_dict(),
        )

    def to_dict(self) -> dict[str, object]:
        document: dict[str, object] = {
            "contributionId": self.contribution_id,
            "irVersion": self.ir_version,
            "kind": self.kind,
            "owner": self.owner,
            "payload": thaw_json(self.payload),
            "pluginId": self.plugin_id,
            "reservationFingerprint": self.reservation_fingerprint,
            "sourceDescriptorFingerprint": self.source_descriptor_fingerprint,
            "sourceKind": self.source_kind,
        }
        if self.ir_version == PLUGIN_LOCAL_WORKER_DECLARATION_IR_VERSION:
            document["contributionExecutionModel"] = self.contribution_execution_model
            document["workerConfiguration"] = (
                None
                if self.worker_configuration is None
                else self.worker_configuration.to_dict()
            )
        return document

    @classmethod
    def from_dict(cls, value: object) -> PluginDeclaration:
        document = _require_object(value, name="Plugin declaration")
        ir_version = _require_supported_version(
            document,
            key="irVersion",
            supported=_SUPPORTED_DECLARATION_IR_VERSIONS,
            code="unsupported_plugin_declaration_ir_version",
        )
        keys = {
            "contributionId",
            "irVersion",
            "kind",
            "owner",
            "payload",
            "pluginId",
            "reservationFingerprint",
            "sourceDescriptorFingerprint",
            "sourceKind",
        }
        if ir_version == PLUGIN_LOCAL_WORKER_DECLARATION_IR_VERSION:
            keys.update({"contributionExecutionModel", "workerConfiguration"})
        _require_exact_fields(
            document,
            keys=keys,
            name="Plugin declaration",
        )
        kind = _require_union_tag(
            document,
            key="kind",
            supported=PLUGIN_CONTRIBUTION_KINDS,
            code="unsupported_plugin_contribution_kind",
        )
        source_kind = _require_union_tag(
            document,
            key="sourceKind",
            supported={"document", "in_process"},
            code="unsupported_plugin_declaration_source_kind",
        )
        payload = document["payload"]
        if not isinstance(payload, dict):
            _raise_codec(
                "plugin_declaration_field_type_mismatch",
                "Plugin declaration payload must be an object",
            )
        execution_model = None
        worker_configuration = None
        if ir_version == PLUGIN_LOCAL_WORKER_DECLARATION_IR_VERSION:
            schema = plugin_contribution_schema_for_ir(ir_version)
            assert schema is not None
            execution_model = _require_union_tag(
                document,
                key="contributionExecutionModel",
                supported=schema.execution_models,
                code="unsupported_plugin_contribution_execution_model",
            )
            worker_value = document["workerConfiguration"]
            if worker_value is not None:
                worker_configuration = PluginLocalWorkerConfiguration.from_dict(
                    worker_value
                )
        try:
            return cls(
                plugin_id=_require_string(document["pluginId"], name="Plugin id"),
                contribution_id=_require_string(
                    document["contributionId"], name="contribution id"
                ),
                kind=cast(PluginContributionKind, kind),
                owner=_require_string(document["owner"], name="contribution owner"),
                reservation_fingerprint=_require_string(
                    document["reservationFingerprint"], name="reservation fingerprint"
                ),
                source_descriptor_fingerprint=_require_string(
                    document["sourceDescriptorFingerprint"],
                    name="source descriptor fingerprint",
                ),
                source_kind=cast(PluginDeclarationSourceKind, source_kind),
                payload=payload,
                ir_version=ir_version,
                contribution_execution_model=cast(
                    PluginContributionExecutionModel | None,
                    execution_model,
                ),
                worker_configuration=worker_configuration,
            )
        except PluginDeclarationCodecError:
            raise
        except (TypeError, ValueError) as exc:
            _raise_codec(
                "plugin_declaration_field_value_mismatch",
                f"Invalid Plugin declaration: {exc}",
                cause=exc,
            )
