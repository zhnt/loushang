"""Declaration port implemented by the host reservation builder."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping
from functools import wraps
from typing import Generic, TypeAlias, TypeVar

from loushang.plugin.protocol.declarations import PluginDeclaration
from loushang.plugin.sdk.providers import CapabilityProviderSpec, ProviderMetadata
from loushang.plugin.sdk.resources import ResourceItemSpec

_Result = TypeVar("_Result", covariant=True)


class DeclarationPort(ABC, Generic[_Result]):
    """Only the host evaluator can accept its builder's sealed result."""

    @abstractmethod
    def effective_configuration(
        self, *, contribution_id: str
    ) -> Mapping[str, object]: ...

    @abstractmethod
    def submit(
        self, contribution: CapabilityProviderSpec | ResourceItemSpec
    ) -> None: ...

    @abstractmethod
    def build(self) -> tuple[_Result, ...]: ...


PluginDeclarationBuilder: TypeAlias = DeclarationPort[PluginDeclaration]


class PluginDefinitionBuilder:
    """Narrow declaration builder; it carries no Host or owner authority."""

    __slots__ = ("__builder", "__contribution_ids")

    def __init__(self, builder: PluginDeclarationBuilder) -> None:
        self.__builder = builder
        self.__contribution_ids: set[str] = set()

    def effective_configuration(
        self,
        *,
        contribution_id: str,
    ) -> Mapping[str, object]:
        """Read the Product-frozen, non-secret contribution configuration."""

        return self.__builder.effective_configuration(contribution_id=contribution_id)

    def add(self, contribution: CapabilityProviderSpec | ResourceItemSpec) -> None:
        """Add one immutable contribution intent to its exact reservation."""

        if not isinstance(contribution, CapabilityProviderSpec | ResourceItemSpec):
            raise TypeError("Plugin Definition accepts a documented contribution spec")
        if contribution.contribution_id in self.__contribution_ids:
            raise ValueError(
                "Plugin Definition repeats contribution: "
                f"{contribution.contribution_id}"
            )
        self.__builder.submit(contribution)
        self.__contribution_ids.add(contribution.contribution_id)

    def add_reserved_provider(
        self,
        *,
        contribution_id: str,
        validate_configuration: Callable[[object], object],
        describe: Callable[[], ProviderMetadata],
        factory: str,
        disposer: str,
    ) -> None:
        """Validate the reserved inputs before describing this checked-in Provider."""
        validate_configuration(
            self.effective_configuration(contribution_id=contribution_id)
        )
        self.add(
            CapabilityProviderSpec._from_provider(
                describe(),
                contribution_id=contribution_id,
                factory=factory,
                disposer=disposer,
            )
        )

    _add_reserved_provider = add_reserved_provider

    def _build(self) -> tuple[PluginDeclaration, ...]:
        return self.__builder.build()


PluginDefinitionFunction: TypeAlias = Callable[[PluginDefinitionBuilder], object | None]


def plugin_definition(
    definition: PluginDefinitionFunction,
) -> Callable[[PluginDeclarationBuilder], tuple[PluginDeclaration, ...]]:
    """Compile a public declaration function through the sole internal builder."""

    if not callable(definition):
        raise TypeError("Plugin Definition must be callable")

    @wraps(definition)
    def compiled(
        builder: PluginDeclarationBuilder,
    ) -> tuple[PluginDeclaration, ...]:
        if not isinstance(builder, DeclarationPort):
            raise TypeError("Plugin Definition requires a Host-issued builder")
        public_builder = PluginDefinitionBuilder(builder)
        result = definition(public_builder)
        if result is not None:
            raise ValueError("Plugin Definition functions must return None")
        return public_builder._build()

    return compiled
