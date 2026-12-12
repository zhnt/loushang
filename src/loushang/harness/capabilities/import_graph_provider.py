"""Workspace-backed import graph Provider configuration and Bundle custody."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar, Protocol, Self, TypeVar, cast

from loushang.harness.tools.workspace.import_graph.cache import ImportFactCache
from loushang.harness.tools.workspace.import_graph.inspection import (
    WorkspaceImportGraph,
    WorkspaceImportGraphAnalysisView,
    WorkspaceImportGraphDiagnosticsView,
    WorkspaceImportGraphToolView,
)
from loushang.harness.tools.workspace.import_graph.providers.python import (
    WorkspacePythonReadPort,
    WorkspacePythonSearchPort,
)

from .contracts import CapabilityRequirement
from .provider_binding import (
    CapabilityBundleValue,
    CapabilityProviderContext,
    _OwnedFacetView,
    bind_owned_bundle_facets,
    require_owned_bundle_runtime,
    require_product_provider_context,
    require_provider_configuration,
    require_provider_dependency_facets,
)
from .workspace_contracts import (
    WORKSPACE_LIST_FACET,
    WORKSPACE_READ_FACET,
    WORKSPACE_SEARCH_FACET,
)

_CONFIG_FIELDS = frozenset({
    "configVersion", "privateDataRoot", "privateStateQuotaBytes",
    "privateStateSchemaVersion", "workspaceRoot",
})
_ConfigT = TypeVar("_ConfigT")


class _ImportGraphConfig(Protocol):
    @property
    def workspace_root(self) -> Path: ...
    @property
    def private_data_root(self) -> Path: ...
    @property
    def private_state_quota_bytes(self) -> int: ...
    @property
    def private_state_schema_version(self) -> int: ...
    @property
    def config_version(self) -> int: ...


@dataclass(frozen=True, slots=True)
class ImportGraphProviderConfigCodec:
    """Validate the exact Provider inputs using the Product's versions and quota."""

    label: str
    version: int
    schema_version: int
    max_quota_bytes: int
    error: type[ValueError]

    def _absolute_path(self, value: object, *, name: str) -> Path:
        if not isinstance(value, Path):
            raise self.error(f"{self.label} Plugin {name} must be a path")
        if not value.is_absolute():
            raise self.error(f"{self.label} Plugin {name} must be absolute")
        return value.resolve()

    def normalize(self, config: _ImportGraphConfig) -> tuple[Path, Path]:
        if config.config_version != self.version:
            raise self.error(f"{self.label} Plugin configuration version is unsupported")
        if config.private_state_schema_version != self.schema_version:
            raise self.error(f"{self.label} private-state schema version is unsupported")
        workspace = self._absolute_path(config.workspace_root, name="workspace root")
        private_data = self._absolute_path(config.private_data_root, name="private-data root")
        quota = config.private_state_quota_bytes
        if isinstance(quota, bool) or not isinstance(quota, int):
            raise self.error(f"{self.label} private-state quota must be an integer")
        if not 1 <= quota <= self.max_quota_bytes:
            raise self.error(f"{self.label} private-state quota is out of range")
        return workspace, private_data

    def decode(self, value: object, *, construct: Callable[..., _ConfigT]) -> _ConfigT:
        document = require_provider_configuration(
            value, fields=_CONFIG_FIELDS, name=f"{self.label} Plugin configuration", error=self.error,
        )
        for field_name in ("configVersion", "privateStateSchemaVersion"):
            field_value = document[field_name]
            if isinstance(field_value, bool) or not isinstance(field_value, int):
                raise self.error(f"{self.label} Plugin {field_name} must be an integer")
        workspace = document["workspaceRoot"]
        private_data = document["privateDataRoot"]
        if not isinstance(workspace, str) or not workspace:
            raise self.error(f"{self.label} Plugin workspace root must be a non-empty string")
        if not isinstance(private_data, str) or not private_data:
            raise self.error(f"{self.label} Plugin private-data root must be a non-empty string")
        try:
            return construct(
                workspace_root=Path(workspace), private_data_root=Path(private_data),
                private_state_quota_bytes=document["privateStateQuotaBytes"],
                private_state_schema_version=document["privateStateSchemaVersion"],
                config_version=document["configVersion"],
            )
        except self.error:
            raise
        except (OSError, OverflowError, TypeError, ValueError) as exc:
            raise self.error(f"{self.label} Plugin configuration is invalid: {exc}") from exc

    @staticmethod
    def encode(config: _ImportGraphConfig) -> dict[str, object]:
        return {
            "configVersion": config.config_version,
            "privateDataRoot": str(config.private_data_root),
            "privateStateQuotaBytes": config.private_state_quota_bytes,
            "privateStateSchemaVersion": config.private_state_schema_version,
            "workspaceRoot": str(config.workspace_root),
        }


class ImportGraphProviderConfiguration:
    """Normalize and serialize the Workspace graph's Provider input fields."""

    __slots__ = ()
    workspace_root: Path
    private_data_root: Path
    private_state_quota_bytes: int
    private_state_schema_version: int
    config_version: int
    _codec: ClassVar[ImportGraphProviderConfigCodec]

    @classmethod
    def from_mapping(cls, value: object) -> Self:
        return cls._codec.decode(value, construct=cls)

    def __post_init__(self) -> None:
        workspace, private_data = self._codec.normalize(self)
        object.__setattr__(self, "workspace_root", workspace)
        object.__setattr__(self, "private_data_root", private_data)

    def to_dict(self) -> dict[str, object]:
        return self._codec.encode(self)


@dataclass(slots=True)
class _ImportGraphProviderOwner(WorkspaceImportGraph):
    product_id: str = field(repr=False)


_IMPORT_GRAPH_VIEWS: tuple[
    tuple[str, type[_OwnedFacetView[WorkspaceImportGraph]]], ...
] = (
    ("analysis", WorkspaceImportGraphAnalysisView),
    ("tool-runtime", WorkspaceImportGraphToolView),
    ("diagnostics", WorkspaceImportGraphDiagnosticsView),
)


def bind_import_graph_provider_bundle(
    context: CapabilityProviderContext,
    *,
    product_id: str,
    product_label: str,
    label: str,
    workspace_requirement: CapabilityRequirement,
    read_config: Callable[[object], _ImportGraphConfig],
    private_writer: Callable[[Path, bytes], None] | None = None,
) -> CapabilityBundleValue:
    """Bind the read-only Workspace facets and retain one lazy graph owner."""
    provider_label = f"{label} Provider"
    context = require_product_provider_context(
        context, product_id=product_id, product_label=product_label, label=provider_label,
    )
    config = read_config(context.binding_inputs)
    read, _, search = require_provider_dependency_facets(
        context, workspace_requirement,
        (
            (WORKSPACE_READ_FACET, "read", ("exists", "is_file", "read_bytes")),
            (WORKSPACE_LIST_FACET, "list", ("exists", "is_dir", "iterdir")),
            (WORKSPACE_SEARCH_FACET, "search", ("exists", "is_file", "is_dir", "read_text", "walk_files")),
        ),
        label=provider_label,
    )
    if private_writer is None:
        from loushang.harness.resources.packages.plugin_lifecycle.windows_snapshot_io import (
            write_coding_arch_private_windows_snapshot,
        )

        private_writer = write_coding_arch_private_windows_snapshot
    cache = ImportFactCache(
        config.private_data_root / f"import-facts-v{config.private_state_schema_version}.json",
        max_bytes=config.private_state_quota_bytes, private_writer=private_writer,
    )
    owner: WorkspaceImportGraph = _ImportGraphProviderOwner(
        product_id=product_id,
        workspace_root=config.workspace_root,
        workspace_read=cast(WorkspacePythonReadPort, read),
        workspace_search=cast(WorkspacePythonSearchPort, search),
        cache=cache,
        label=label,
    )
    return bind_owned_bundle_facets(owner, _IMPORT_GRAPH_VIEWS)


def dispose_import_graph_provider_bundle(
    value: CapabilityBundleValue, *, product_id: str, label: str,
) -> None:
    provider_label = f"{label} Provider"
    owner = require_owned_bundle_runtime(value, _IMPORT_GRAPH_VIEWS, label=provider_label)
    if not isinstance(owner, _ImportGraphProviderOwner) or owner.product_id != product_id:
        raise TypeError(f"{provider_label} Bundle contains a foreign access view")
    owner.dispose()
