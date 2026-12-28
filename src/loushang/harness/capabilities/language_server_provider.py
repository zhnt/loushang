"""Language-server Provider configuration and Workspace-backed Bundle custody."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import ClassVar, Generic, Protocol, Self, TypeVar, cast

from loushang.harness.capabilities.workspace_contracts import (
    LANGUAGE_SERVER_SEMANTIC_FACET as LANGUAGE_SERVER_SEMANTIC_FACET,
)
from loushang.harness.workspace.operations import OperationResult, resolve_operation
from loushang.harness.workspace.process import AuthorizedProcessLauncher
from loushang.harness.workspace.process._lsp_binding import _CodingLspQueries
from loushang.harness.workspace.process._lsp_diagnostics import DiagnosticInboxSnapshot
from loushang.harness.workspace.process._lsp_model import (
    CodeDiagnostic,
    LspServerDefinition,
)
from loushang.harness.workspace.process._lsp_runtime import (
    CodingLspRuntime,
    CodingLspSessionAccess,
    _bind_coding_lsp_runtime_from_launcher,
)
from loushang.harness.workspace.process._lsp_status import LspSessionStatus
from loushang.harness.workspace.process.language_server_config import (
    LanguageServerDefinition,
    decode_lsp_server_definition,
    encode_lsp_server_definition,
)

from .contracts import CapabilityRequirement
from .graph_runtime import ExactCapabilityConsumerView
from .provider_binding import (
    CapabilityBundleValue,
    CapabilityProviderContext,
    _OwnedFacetView,
    bind_owned_bundle_facets,
    require_owned_bundle_runtime,
    require_product_provider_context,
    require_provider_configuration,
    require_provider_dependency_facets,
    require_provider_facet_members,
)
from .workspace_contracts import WORKSPACE_PROCESS_LAUNCH_FACET, WORKSPACE_READ_FACET

_CONFIG_FIELDS = frozenset(
    {"baselineEnvironment", "configVersion", "servers", "workspaceRoot"}
)

_DefinitionT = TypeVar("_DefinitionT", bound=LanguageServerDefinition)
_ConfigT = TypeVar("_ConfigT")


@dataclass(frozen=True, slots=True)
class LanguageServerProviderConfigCodec(Generic[_DefinitionT]):
    """Reuse the definition codec at the Provider wire and runtime boundaries."""

    label: str
    version: int
    definition_type: type[_DefinitionT]
    error: type[ValueError]
    max_servers: int

    def normalize(
        self,
        workspace_root: Path,
        definitions: tuple[_DefinitionT, ...],
        environment: Mapping[str, str],
        config_version: int,
    ) -> tuple[Path, tuple[_DefinitionT, ...], Mapping[str, str]]:
        if config_version != self.version:
            raise self.error(f"{self.label} configuration version is unsupported")
        if not isinstance(workspace_root, Path):
            raise self.error(f"{self.label} workspace root must be a path")
        if not workspace_root.is_absolute():
            raise self.error(f"{self.label} workspace root must be absolute")
        definitions = tuple(definitions)
        if any(not isinstance(item, self.definition_type) for item in definitions):
            raise self.error(f"{self.label} servers contain an invalid definition")
        if len(definitions) > self.max_servers:
            raise self.error(
                f"{self.label} servers exceed the {self.max_servers}-entry limit"
            )
        ids = tuple(item.id for item in definitions)
        if len(ids) != len(set(ids)):
            raise self.error(f"{self.label} servers contain a duplicate id")
        _require_string_environment(environment, label=self.label, error=self.error)
        return (
            workspace_root.resolve(),
            tuple(sorted(definitions, key=lambda item: item.id)),
            MappingProxyType(dict(sorted(environment.items()))),
        )

    def decode(self, value: object, *, construct: Callable[..., _ConfigT]) -> _ConfigT:
        document = require_provider_configuration(
            value,
            fields=_CONFIG_FIELDS,
            name=f"{self.label} configuration",
            error=self.error,
        )
        version = document["configVersion"]
        if (
            not isinstance(version, int)
            or isinstance(version, bool)
            or version != self.version
        ):
            raise self.error(f"{self.label} configuration version is unsupported")
        workspace_root = document["workspaceRoot"]
        if not isinstance(workspace_root, str) or not workspace_root:
            raise self.error(f"{self.label} workspace root must be a non-empty string")
        servers = document["servers"]
        if not isinstance(servers, list | tuple):
            raise self.error(f"{self.label} servers must be an array")
        environment = dict(
            _require_string_environment(
                document["baselineEnvironment"],
                label=self.label,
                error=self.error,
            )
        )
        try:
            definitions = tuple(
                decode_lsp_server_definition(
                    item,
                    definition_type=self.definition_type,
                    require_exact_fields=True,
                )
                for item in servers
            )
            return construct(
                workspace_root=Path(workspace_root),
                definitions=definitions,
                baseline_environment=environment,
                config_version=version,
            )
        except self.error:
            raise
        except (OverflowError, TypeError, ValueError) as exc:
            raise self.error(f"{self.label} configuration is invalid: {exc}") from exc

    def encode(
        self,
        workspace_root: Path,
        definitions: tuple[_DefinitionT, ...],
        environment: Mapping[str, str],
        config_version: int,
    ) -> dict[str, object]:
        return {
            "baselineEnvironment": dict(environment),
            "configVersion": config_version,
            "servers": [
                encode_lsp_server_definition(item, definition_type=self.definition_type)
                for item in definitions
            ],
            "workspaceRoot": str(workspace_root),
        }


class LanguageServerProviderConfig(Generic[_DefinitionT]):
    """Canonical records over the Provider's existing configuration codec."""

    __slots__ = ()
    workspace_root: Path
    definitions: tuple[_DefinitionT, ...]
    baseline_environment: Mapping[str, str]
    config_version: int
    _codec: LanguageServerProviderConfigCodec[_DefinitionT]

    def __post_init__(self) -> None:
        root, definitions, environment = self._codec.normalize(
            self.workspace_root, self.definitions, self.baseline_environment, self.config_version,
        )
        object.__setattr__(self, "workspace_root", root)
        object.__setattr__(self, "definitions", definitions)
        object.__setattr__(self, "baseline_environment", environment)

    @classmethod
    def from_runtime_inputs(
        cls, *, workspace_root: str | Path, definitions: Iterable[_DefinitionT],
        baseline_environment: Mapping[str, str],
    ) -> Self:
        construct = cast(Callable[..., Self], cls)
        return construct(
            workspace_root=Path(workspace_root), definitions=tuple(definitions),
            baseline_environment=baseline_environment,
        )

    @classmethod
    def from_mapping(cls, value: object) -> Self:
        return cls._codec.decode(value, construct=cls)

    def to_dict(self) -> dict[str, object]:
        return self._codec.encode(
            self.workspace_root, self.definitions, self.baseline_environment, self.config_version,
        )


def _require_string_environment(
    value: object,
    *,
    label: str,
    error: type[ValueError],
) -> Mapping[str, str]:
    if not isinstance(value, Mapping) or any(
        not isinstance(key, str) or not isinstance(item, str)
        for key, item in value.items()
    ):
        raise error(f"{label} baseline environment must map strings to strings")
    return cast(Mapping[str, str], value)


class _WorkspaceReadFacet(Protocol):
    def exists(self, path: Path) -> OperationResult[bool]: ...
    def read_bytes(self, path: Path) -> OperationResult[bytes]: ...


@dataclass(slots=True)
class LanguageServerProviderOwner:
    runtime: CodingLspRuntime = field(repr=False)
    product_id: str = field(repr=False)

    async def dispose(self) -> None:
        await self.runtime.close()


@dataclass(frozen=True, slots=True)
class LanguageServerSemanticFacet:
    """Borrow status and stop from the same Provider runtime."""

    _owner: LanguageServerProviderOwner = field(repr=False)

    def status(self) -> LspSessionStatus:
        return self._owner.runtime.status()

    async def stop(self, *, definition_id: str, workspace_root: str | Path) -> bool:
        return await self._owner.runtime.stop(
            definition_id=definition_id, workspace_root=workspace_root,
        )


class LanguageServerSemanticConsumer(ExactCapabilityConsumerView):
    """Borrow status and stop from the exact graph generation chosen by the Session."""

    __slots__ = ()
    _semantic_facet_label: ClassVar[str]

    @property
    def access(self) -> CodingLspSessionAccess:
        value = self.facets.require(LANGUAGE_SERVER_SEMANTIC_FACET)
        require_provider_facet_members(value, ("status", "stop"), label=self._semantic_facet_label)
        return cast(CodingLspSessionAccess, value)


@dataclass(frozen=True, slots=True)
class _LanguageServerToolFacet(_CodingLspQueries):
    _owner: LanguageServerProviderOwner = field(repr=False)

    def _query_target(self) -> CodingLspRuntime:
        return self._owner.runtime


@dataclass(frozen=True, slots=True)
class LanguageServerDiagnosticsFacet:
    """Borrow diagnostics without exposing Provider disposal or launch."""

    _owner: LanguageServerProviderOwner = field(repr=False)

    def current(self) -> tuple[CodeDiagnostic, ...]:
        return self._owner.runtime.current_diagnostics()

    def snapshot(self) -> DiagnosticInboxSnapshot:
        return self._owner.runtime.diagnostics_snapshot()


_LANGUAGE_SERVER_VIEWS: tuple[
    tuple[str, type[_OwnedFacetView[LanguageServerProviderOwner]]], ...
] = (
    (LANGUAGE_SERVER_SEMANTIC_FACET, LanguageServerSemanticFacet),
    ("tool-runtime", _LanguageServerToolFacet),
    ("diagnostics", LanguageServerDiagnosticsFacet),
)


def bind_language_server_provider_bundle(
    context: CapabilityProviderContext,
    *,
    product_id: str,
    product_label: str,
    workspace_requirement: CapabilityRequirement,
    read_config: Callable[[object], LanguageServerProviderConfig[LspServerDefinition]],
) -> CapabilityBundleValue:
    """Create a lazy runtime from the admitted read and process facets only."""
    label = f"{product_label} LSP Provider"
    context = require_product_provider_context(
        context, product_id=product_id, product_label=product_label, label=label,
    )
    config = read_config(context.binding_inputs)
    read_value, launcher = require_provider_dependency_facets(
        context,
        workspace_requirement,
        (
            (WORKSPACE_READ_FACET, "workspace read", ("exists", "read_bytes")),
            (WORKSPACE_PROCESS_LAUNCH_FACET, "workspace process", ("start",)),
        ),
        label=label,
    )
    read = cast(_WorkspaceReadFacet, read_value)

    async def read_text(path: Path) -> str:
        value = await resolve_operation(read.read_bytes(path))
        if not isinstance(value, bytes):
            raise TypeError("workspace read facet must return bytes")
        return value.decode("utf-8")

    async def path_exists(path: Path) -> bool:
        value = await resolve_operation(read.exists(path))
        if not isinstance(value, bool):
            raise TypeError("workspace read facet must return bool for exists")
        return value

    owner = LanguageServerProviderOwner(
        runtime=_bind_coding_lsp_runtime_from_launcher(
            workspace_root=config.workspace_root,
            definitions=config.definitions,
            baseline_environment=config.baseline_environment,
            process_launcher=cast(AuthorizedProcessLauncher, launcher),
            read_text=read_text,
            path_exists=path_exists,
        ),
        product_id=product_id,
    )
    return bind_owned_bundle_facets(owner, _LANGUAGE_SERVER_VIEWS)


async def dispose_language_server_provider_bundle(
    value: CapabilityBundleValue,
    *,
    product_id: str,
    product_label: str,
) -> None:
    label = f"{product_label} LSP Provider"
    owner = require_owned_bundle_runtime(value, _LANGUAGE_SERVER_VIEWS, label=label)
    if not isinstance(owner, LanguageServerProviderOwner) or owner.product_id != product_id:
        raise TypeError(f"{label} Bundle contains a foreign access view")
    await owner.dispose()
