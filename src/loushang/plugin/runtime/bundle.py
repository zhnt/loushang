"""Provider bundle values and exact facet lookup."""

from __future__ import annotations

from dataclasses import dataclass, field

from loushang.plugin.runtime._validation import _require_nonempty


@dataclass(frozen=True)
class CapabilityFacetBinding:
    """One named live facet; its value is intentionally absent from repr/equality."""

    facet_id: str
    value: object = field(repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "facet_id",
            _require_nonempty(self.facet_id, name="Capability facet id"),
        )


@dataclass(frozen=True)
class CapabilityBundleValue:
    """The exact live facets constructed by one selected Provider."""

    facets: tuple[CapabilityFacetBinding, ...]

    def __post_init__(self) -> None:
        facets = tuple(self.facets)
        if any(not isinstance(item, CapabilityFacetBinding) for item in facets):
            raise TypeError("Bundle value facets must be CapabilityFacetBinding values")
        facet_ids = tuple(item.facet_id for item in facets)
        if len(set(facet_ids)) != len(facet_ids):
            raise ValueError("Bundle value facets must not repeat a facet identity")
        object.__setattr__(self, "facets", facets)

    @property
    def facet_ids(self) -> tuple[str, ...]:
        return tuple(item.facet_id for item in self.facets)

    def require(self, facet_id: str) -> object:
        for facet in self.facets:
            if facet.facet_id == facet_id:
                return facet.value
        raise KeyError(f"Capability Bundle does not provide facet: {facet_id}")
