"""Immutable provider metadata and declared dependency intents."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol, TypeAlias

from loushang.plugin.protocol.locators import parse_plugin_entrypoint
from loushang.plugin.runtime.requirements import (
    CapabilityContractRange,
    CapabilityRequirement,
    CapabilityRequirementBinding,
)

Contract: TypeAlias = int | tuple[int, int]


class ProviderMetadata(Protocol):
    """Read-only subset of an already described provider."""

    @property
    def capability_id(self) -> str: ...
    @property
    def provider_id(self) -> str: ...
    @property
    def implementation_version(self) -> int: ...
    @property
    def compatible_contract(self) -> CapabilityContractRange: ...
    @property
    def facets(self) -> tuple[str, ...]: ...
    @property
    def requirements(self) -> tuple[CapabilityRequirement, ...]: ...
    @property
    def required_authorities(self) -> frozenset[str]: ...


@dataclass(frozen=True, slots=True)
class CapabilityProviderSpec:
    """Immutable author intent for one complete Capability provider."""

    contribution_id: str
    capability: str
    provider_id: str
    implementation_version: int
    compatible_contract: CapabilityContractRange
    facets: tuple[str, ...]
    requirements: tuple[CapabilityRequirement, ...]
    authorities: frozenset[str]
    factory: str
    disposer: str | None

    def __post_init__(self) -> None:
        if type(self.capability) is not str:
            raise TypeError("Capability Provider owner reference must be a string")

    @staticmethod
    def _from_provider(
        provider: ProviderMetadata,
        *,
        contribution_id: str,
        factory: str,
        disposer: str,
    ) -> CapabilityProviderSpec:
        """Declare the metadata of a checked-in Provider through the authoring codec."""
        return capability_provider(
            contribution_id=contribution_id,
            capability=provider.capability_id,
            provider_id=provider.provider_id,
            implementation_version=provider.implementation_version,
            contract=(
                provider.compatible_contract.minimum,
                provider.compatible_contract.maximum,
            ),
            facets=provider.facets,
            requirements=provider.requirements,
            authorities=tuple(sorted(provider.required_authorities)),
            factory=factory,
            disposer=disposer,
        )


def capability_requirement(
    *,
    capability: str,
    facets: Sequence[str],
    contract: Contract,
    optional: bool = False,
    binding: CapabilityRequirementBinding = "direct",
) -> CapabilityRequirement:
    """Construct the canonical Capability requirement data record."""

    return CapabilityRequirement(
        capability=capability,
        facets=_string_tuple(facets, name="Capability requirement facets"),
        compatible_contract=_contract_range(contract),
        optional=optional,
        binding=binding,
    )


def capability_provider(
    *,
    contribution_id: str,
    capability: str,
    provider_id: str,
    implementation_version: int,
    contract: Contract,
    facets: Sequence[str],
    requirements: Sequence[CapabilityRequirement] = (),
    authorities: Sequence[str] = (),
    factory: str,
    disposer: str | None,
) -> CapabilityProviderSpec:
    """Declare one provider without exposing a registry, Graph, or live context."""

    return CapabilityProviderSpec(
        contribution_id=contribution_id,
        capability=capability,
        provider_id=provider_id,
        implementation_version=implementation_version,
        compatible_contract=_contract_range(contract),
        facets=_string_tuple(facets, name="Capability Provider facets"),
        requirements=_requirement_tuple(requirements),
        authorities=frozenset(
            _string_tuple(authorities, name="Capability Provider authorities")
        ),
        factory=_canonical_symbol_locator(factory),
        disposer=(None if disposer is None else _canonical_symbol_locator(disposer)),
    )


def _contract_range(value: Contract) -> CapabilityContractRange:
    if isinstance(value, bool):
        raise TypeError("Capability contract must be an integer or version pair")
    if isinstance(value, int):
        return CapabilityContractRange.exact(value)
    if (
        isinstance(value, tuple)
        and len(value) == 2
        and all(isinstance(item, int) and not isinstance(item, bool) for item in value)
    ):
        return CapabilityContractRange(minimum=value[0], maximum=value[1])
    raise TypeError("Capability contract must be an integer or version pair")


def _string_tuple(values: Sequence[str], *, name: str) -> tuple[str, ...]:
    if isinstance(values, str):
        raise TypeError(f"{name} must be a sequence of strings")
    result = tuple(values)
    if any(not isinstance(item, str) for item in result):
        raise TypeError(f"{name} must contain only strings")
    return result


def _requirement_tuple(
    values: Sequence[CapabilityRequirement],
) -> tuple[CapabilityRequirement, ...]:
    if isinstance(values, CapabilityRequirement):
        raise TypeError("Capability Provider requirements must be a sequence")
    result = tuple(values)
    if any(not isinstance(item, CapabilityRequirement) for item in result):
        raise TypeError(
            "Capability Provider requirements must contain requirement records"
        )
    return result


def _canonical_symbol_locator(value: str) -> str:
    path, symbol = parse_plugin_entrypoint(value)
    return f"{path.as_posix()}:{symbol}"
