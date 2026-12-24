"""Construction inputs and callable contracts for trusted providers."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from typing import TypeAlias

from loushang.plugin.runtime._validation import _require_nonempty
from loushang.plugin.runtime.bundle import CapabilityBundleValue
from loushang.plugin.runtime.registration import CapabilityRegistrationCollector
from loushang.plugin.runtime.requirements import CapabilityRequirement


@dataclass(frozen=True)
class CapabilityDependencyBinding:
    """Provider-visible view containing only one declared dependency requirement."""

    requirement: CapabilityRequirement
    _value: CapabilityBundleValue = field(repr=False, compare=False)

    def __post_init__(self) -> None:
        if not isinstance(self.requirement, CapabilityRequirement):
            raise TypeError("dependency binding requires a CapabilityRequirement")
        if not isinstance(self._value, CapabilityBundleValue):
            raise TypeError("dependency binding requires a CapabilityBundleValue")
        if set(self.requirement.facets) - set(self._value.facet_ids):
            raise ValueError("dependency binding is missing a required facet")

    @property
    def capability_id(self) -> str:
        return self.requirement.capability

    def require(self, facet_id: str) -> object:
        if facet_id not in self.requirement.facets:
            raise KeyError(f"facet is outside the declared dependency view: {facet_id}")
        return self._value.require(facet_id)


@dataclass(frozen=True)
class CapabilityProviderContext:
    """Explicit construction inputs; this is not a broad runtime/service locator."""

    product_id: str
    runtime_id: str
    generation: int
    registrations: CapabilityRegistrationCollector = field(
        repr=False,
        compare=False,
    )
    dependencies: tuple[CapabilityDependencyBinding, ...] = ()
    binding_inputs: Mapping[str, object] = field(
        default_factory=dict,
        repr=False,
        compare=False,
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "product_id",
            _require_nonempty(self.product_id, name="Provider Product id"),
        )
        object.__setattr__(
            self,
            "runtime_id",
            _require_nonempty(self.runtime_id, name="Provider runtime id"),
        )
        if isinstance(self.generation, bool) or not isinstance(self.generation, int):
            raise TypeError("Provider generation must be an integer")
        if self.generation < 1:
            raise ValueError("Provider generation must be at least 1")
        if not isinstance(self.registrations, CapabilityRegistrationCollector):
            raise TypeError(
                "Provider registrations must be a CapabilityRegistrationCollector"
            )
        dependencies = tuple(self.dependencies)
        if any(
            not isinstance(item, CapabilityDependencyBinding) for item in dependencies
        ):
            raise TypeError(
                "Provider dependencies must be CapabilityDependencyBinding values"
            )
        capability_ids = tuple(item.capability_id for item in dependencies)
        if len(set(capability_ids)) != len(capability_ids):
            raise ValueError("Provider dependencies must not repeat a Capability")
        object.__setattr__(self, "dependencies", dependencies)
        if not isinstance(self.binding_inputs, Mapping):
            raise TypeError("Provider binding inputs must be a mapping")

    def dependency(self, capability_id: str) -> CapabilityDependencyBinding:
        for dependency in self.dependencies:
            if dependency.capability_id == capability_id:
                return dependency
        raise KeyError(f"Provider has no declared dependency: {capability_id}")


CapabilityProviderFactory: TypeAlias = Callable[
    [CapabilityProviderContext],
    CapabilityBundleValue | Awaitable[CapabilityBundleValue],
]
CapabilityProviderDisposer: TypeAlias = Callable[
    [CapabilityBundleValue],
    None | Awaitable[None],
]
