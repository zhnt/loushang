"""Immutable facet requirements and version ranges."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, cast

from loushang.plugin.runtime._validation import (
    _normalized_names,
    _require_choice,
    _require_nonempty,
    _require_positive_integer,
)

CapabilityRequirementBinding = Literal["direct", "stable_reference"]
_REQUIREMENT_BINDINGS = frozenset({"direct", "stable_reference"})


@dataclass(frozen=True)
class CapabilityContractRange:
    """Inclusive compatible contract-version range."""

    minimum: int
    maximum: int

    def __post_init__(self) -> None:
        _require_positive_integer(self.minimum, name="minimum contract version")
        _require_positive_integer(self.maximum, name="maximum contract version")
        if self.maximum < self.minimum:
            raise ValueError(
                "maximum contract version must not be less than the minimum"
            )

    @classmethod
    def exact(cls, version: int) -> CapabilityContractRange:
        return cls(minimum=version, maximum=version)

    def accepts(self, version: int) -> bool:
        _require_positive_integer(version, name="contract version")
        return self.minimum <= version <= self.maximum


@dataclass(frozen=True)
class CapabilityRequirement:
    """Narrow facet view declared by a Provider or external Consumer."""

    capability: str
    facets: tuple[str, ...]
    compatible_contract: CapabilityContractRange
    optional: bool = False
    binding: CapabilityRequirementBinding = "direct"

    def __post_init__(self) -> None:
        capability = _require_nonempty(
            self.capability,
            name="required capability id",
        )
        facets = _normalized_names(self.facets, name="required capability facets")
        if not facets:
            raise ValueError("required capability facets must not be empty")
        if not isinstance(self.compatible_contract, CapabilityContractRange):
            raise TypeError(
                "required capability compatible_contract must be a "
                "CapabilityContractRange"
            )
        if type(self.optional) is not bool:
            raise TypeError("required capability optional must be a bool")
        binding = _require_choice(
            self.binding,
            name="required capability binding",
            choices=_REQUIREMENT_BINDINGS,
        )
        object.__setattr__(self, "capability", capability)
        object.__setattr__(self, "facets", facets)
        object.__setattr__(
            self,
            "binding",
            cast(CapabilityRequirementBinding, binding),
        )
