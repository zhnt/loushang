"""Language-server Provider configuration and Workspace-backed Bundle custody."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Generic, Protocol, Self, TypeAlias, TypeVar, cast

from loushang.harness.workspace.operations import OperationResult, resolve_operation
from loushang.harness.workspace.process import AuthorizedProcessLauncher
from loushang.harness.workspace.process.language_server_config import (
    LanguageServerDefinition,
    decode_lsp_server_definition,
    encode_lsp_server_definition,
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
from .workspace_contracts import WORKSPACE_PROCESS_LAUNCH_FACET, WORKSPACE_READ_FACET

_CONFIG_FIELDS = frozenset(
    {"baselineEnvironment", "configVersion", "servers", "workspaceRoot"}
)
_DefinitionT = TypeVar("_DefinitionT", bound=LanguageServerDefinition)
_DefinitionCo = TypeVar("_DefinitionCo", bound=LanguageServerDefinition, covariant=True)
_DefinitionContra = TypeVar(
    "_DefinitionContra", bound=LanguageServerDefinition, contravariant=True
)
_ConfigT = TypeVar("_ConfigT")
_RuntimeCo = TypeVar("_RuntimeCo", bound="_OwnedRuntime", covariant=True)
_RuntimeT = TypeVar("_RuntimeT", bound="_OwnedRuntime")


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


class _RuntimeConfig(Protocol[_DefinitionCo]):
    @property
    def workspace_root(self) -> Path: ...
    @property
    def definitions(self) -> tuple[_DefinitionCo, ...]: ...
    @property
    def baseline_environment(self) -> Mapping[str, str]: ...


class _OwnedRuntime(Protocol):
    async def close(self) -> None: ...


class _RuntimeFactory(Protocol[_DefinitionContra, _RuntimeCo]):
    def __call__(
        self,
        *,
        workspace_root: Path,
        definitions: tuple[_DefinitionContra, ...],
        process_launcher: AuthorizedProcessLauncher,
        read_text: Callable[[Path], Awaitable[str]],
        baseline_environment: Mapping[str, str],
        path_exists: Callable[[Path], Awaitable[bool]],
    ) -> _RuntimeCo: ...


@dataclass(slots=True)
class LanguageServerProviderOwner(Generic[_RuntimeT]):
    runtime: _RuntimeT = field(repr=False)

    async def dispose(self) -> None:
        await self.runtime.close()


_SessionStatusCo = TypeVar("_SessionStatusCo", covariant=True)
_DiagnosticCo = TypeVar("_DiagnosticCo", covariant=True)
_DiagnosticSnapshotCo = TypeVar("_DiagnosticSnapshotCo", covariant=True)


class _RuntimeView(Protocol[_RuntimeCo]):
    @property
    def runtime(self) -> _RuntimeCo: ...


class _SemanticRuntime(_OwnedRuntime, Protocol[_SessionStatusCo]):
    def status(self) -> _SessionStatusCo: ...
    async def stop(self, *, definition_id: str, workspace_root: str | Path) -> bool: ...


class _DiagnosticRuntime(_OwnedRuntime, Protocol[_DiagnosticCo, _DiagnosticSnapshotCo]):
    def current_diagnostics(self) -> tuple[_DiagnosticCo, ...]: ...
    def diagnostics_snapshot(self) -> _DiagnosticSnapshotCo: ...


class LanguageServerSemanticFacet(Generic[_SessionStatusCo]):
    """Borrow status and stop from the same Provider runtime."""

    __slots__ = ()

    if TYPE_CHECKING:
        @property
        def _owner(self) -> _RuntimeView[_SemanticRuntime[_SessionStatusCo]]: ...

    def status(self) -> _SessionStatusCo:
        return self._owner.runtime.status()

    async def stop(self, *, definition_id: str, workspace_root: str | Path) -> bool:
        return await self._owner.runtime.stop(
            definition_id=definition_id, workspace_root=workspace_root,
        )


class LanguageServerDiagnosticsFacet(Generic[_DiagnosticCo, _DiagnosticSnapshotCo]):
    """Borrow diagnostics without exposing Provider disposal or launch."""

    __slots__ = ()

    if TYPE_CHECKING:
        @property
        def _owner(self) -> _RuntimeView[_DiagnosticRuntime[_DiagnosticCo, _DiagnosticSnapshotCo]]: ...

    def current(self) -> tuple[_DiagnosticCo, ...]:
        return self._owner.runtime.current_diagnostics()

    def snapshot(self) -> _DiagnosticSnapshotCo:
        return self._owner.runtime.diagnostics_snapshot()


_OwnerViews: TypeAlias = tuple[
    tuple[str, type[_OwnedFacetView[LanguageServerProviderOwner[_RuntimeT]]]], ...
]


def bind_language_server_provider_bundle(
    context: CapabilityProviderContext,
    *,
    product_id: str,
    product_label: str,
    workspace_requirement: CapabilityRequirement,
    read_config: Callable[[object], _RuntimeConfig[_DefinitionT]],
    make_runtime: _RuntimeFactory[_DefinitionT, _RuntimeT],
    views: _OwnerViews[_RuntimeT],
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
        make_runtime(
            workspace_root=config.workspace_root,
            definitions=config.definitions,
            baseline_environment=config.baseline_environment,
            process_launcher=cast(AuthorizedProcessLauncher, launcher),
            read_text=read_text,
            path_exists=path_exists,
        )
    )
    return bind_owned_bundle_facets(owner, views)


async def dispose_language_server_provider_bundle(
    value: CapabilityBundleValue,
    views: _OwnerViews[_RuntimeT],
    *,
    product_label: str,
) -> None:
    owner = require_owned_bundle_runtime(
        value, views, label=f"{product_label} LSP Provider"
    )
    await owner.dispose()
