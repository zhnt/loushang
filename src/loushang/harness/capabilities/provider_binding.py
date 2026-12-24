"""Narrow construction seam paired with a planned Bundle Provider."""

from __future__ import annotations

import inspect
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from threading import Lock
from typing import Literal, Protocol, TypeVar, cast

from loushang.harness.capabilities.contracts import CapabilityRequirement
from loushang.harness.capabilities.providers import CapabilityBundleProvider
from loushang.harness.runtime.registration import (
    RegistrationOwner,
    RegistrationScope,
)
from loushang.plugin.runtime.bundle import CapabilityBundleValue, CapabilityFacetBinding
from loushang.plugin.runtime.provider import (
    CapabilityDependencyBinding,
    CapabilityProviderContext,
    CapabilityProviderDisposer,
    CapabilityProviderFactory,
)
from loushang.plugin.runtime.registration import (
    CapabilityRegistrationCollector as CollectorPort,
)
from loushang.plugin.runtime.registration import (
    LeaseT,
)


class CapabilityRegistrationCollector(CollectorPort):
    """Least-authority Provider view of one Binder-owned registration scope."""

    def __init__(self, scope: RegistrationScope) -> None:
        if not isinstance(scope, RegistrationScope):
            raise TypeError("registration collector requires a RegistrationScope")
        self._scope = scope

    @property
    def owner(self) -> RegistrationOwner:
        return self._scope.owner

    def add(self, lease: LeaseT) -> LeaseT:
        return self._scope.add(lease)


_OwnerT = TypeVar("_OwnerT")
_OwnerCo = TypeVar("_OwnerCo", covariant=True)


class _OwnedFacetView(Protocol[_OwnerCo]):
    @property
    def _owner(self) -> _OwnerCo: ...


def bind_owned_bundle_facets(
    owner: _OwnerT,
    views: tuple[tuple[str, Callable[[_OwnerT], _OwnedFacetView[_OwnerT]]], ...],
) -> CapabilityBundleValue:
    return CapabilityBundleValue(
        tuple(CapabilityFacetBinding(facet_id, view(owner)) for facet_id, view in views)
    )


def require_owned_bundle_runtime(
    value: CapabilityBundleValue,
    views: tuple[tuple[str, type[_OwnedFacetView[_OwnerT]]], ...],
    *,
    label: str,
) -> _OwnerT:
    """Verify the ordered facet types before authorizing runtime disposal."""
    if not isinstance(value, CapabilityBundleValue):
        raise TypeError(f"{label} disposer requires a Bundle value")
    facets = tuple(value.require(facet_id) for facet_id, _ in views)
    if any(
        not isinstance(facet, view)
        for facet, (_, view) in zip(facets, views, strict=True)
    ):
        raise TypeError(f"{label} Bundle contains a foreign access view")
    first, *others = cast(tuple[_OwnedFacetView[_OwnerT], ...], facets)
    owner = first._owner
    if any(facet._owner is not owner for facet in others):
        raise ValueError(f"{label} Bundle facets do not share one runtime")
    return owner


def require_provider_configuration(
    value: object, *, fields: frozenset[str], name: str, error: type[ValueError]
) -> Mapping[str, object]:
    if not isinstance(value, Mapping) or any(not isinstance(key, str) for key in value):
        raise error(f"{name} must be an object with exact fields")
    if frozenset(value) != fields:
        raise error(f"{name} fields do not match the v1 contract")
    return cast(Mapping[str, object], value)


def require_product_provider_context(
    context: object, *, product_id: str, product_label: str, label: str,
) -> CapabilityProviderContext:
    """Validate the declared Product before reading inputs or capabilities."""
    if not isinstance(context, CapabilityProviderContext):
        raise TypeError(f"{label} requires a Provider context")
    if context.product_id != product_id:
        raise ValueError(f"{label} is restricted to the {product_label} Product")
    return context


def require_provider_facet_members(
    value: object, members: tuple[str, ...], *, label: str
) -> None:
    """Validate callable operations on a projected capability facet."""
    for member in members:
        if not callable(getattr(value, member, None)):
            raise TypeError(f"{label} is invalid")


VisibilityState = Literal["staged", "visible", "retired"]


class CapabilityBundleVisibilityError(RuntimeError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class CapabilityBundleVisibilityGate:
    """Synchronous graph-owned visibility for an already constructed facet."""

    def __init__(
        self, *, graph_generation: int, validate_current: Callable[[], None]
    ) -> None:
        if type(graph_generation) is not int or graph_generation < 1:
            raise ValueError("Capability visibility graph generation is invalid")
        if not callable(validate_current):
            raise TypeError("Capability visibility requires a current validator")
        self._graph_generation = graph_generation
        self._validate_current = validate_current
        self._state: VisibilityState = "staged"
        self._lock = Lock()

    @property
    def state(self) -> VisibilityState:
        with self._lock:
            return self._state

    def publish(self, *, graph_generation: int) -> None:
        if graph_generation != self._graph_generation:
            raise CapabilityBundleVisibilityError(
                "capability_visibility_generation_mismatch"
            )
        with self._lock:
            if self._state != "staged":
                raise CapabilityBundleVisibilityError(
                    "capability_visibility_publish_stale"
                )
        self._validate_current()
        with self._lock:
            if self._state != "staged":
                raise CapabilityBundleVisibilityError(
                    "capability_visibility_publish_stale"
                )
            self._state = "visible"

    def retire(self) -> None:
        """Hide the facet without invoking external code or awaiting cleanup."""

        with self._lock:
            self._state = "retired"


def require_provider_dependency_facets(
    context: CapabilityProviderContext,
    requirement: CapabilityRequirement,
    facets: tuple[tuple[str, str, tuple[str, ...]], ...],
    *, label: str,
) -> tuple[object, ...]:
    """Resolve every declared facet before checking its operations, in order."""
    dependency = context.dependency(requirement.capability)
    values = tuple(dependency.require(facet_id) for facet_id, _, _ in facets)
    for value, (_, name, members) in zip(values, facets, strict=True):
        require_provider_facet_members(value, members, label=f"{label} {name} facet")
    return values


@dataclass(frozen=True)
class CapabilityBundleProviderBinding:
    """Live factory/disposer paired exactly with selected Provider metadata.

    ``scope_instance_id`` is a pre-redacted diagnostic identity projected
    verbatim; it must not embed secrets or raw environment values.
    """

    provider: CapabilityBundleProvider
    scope_instance_id: str
    binding_input_fingerprint: str
    create: CapabilityProviderFactory = field(repr=False, compare=False)
    dispose: CapabilityProviderDisposer | None = field(
        default=None,
        repr=False,
        compare=False,
    )
    visibility_gates: tuple[CapabilityBundleVisibilityGate, ...] = field(
        default=(),
        repr=False,
        compare=False,
    )

    def __post_init__(self) -> None:
        if not isinstance(self.provider, CapabilityBundleProvider):
            raise TypeError(
                "Provider binding requires CapabilityBundleProvider metadata"
            )
        object.__setattr__(
            self,
            "scope_instance_id",
            _require_nonempty(
                self.scope_instance_id,
                name="Provider scope-instance id",
            ),
        )
        fingerprint = _require_nonempty(
            self.binding_input_fingerprint,
            name="Provider binding-input fingerprint",
        )
        if len(fingerprint) != 64 or any(
            character not in "0123456789abcdef" for character in fingerprint
        ):
            raise ValueError(
                "Provider binding-input fingerprint must be lowercase SHA-256 hex"
            )
        if not callable(self.create):
            raise TypeError("Provider binding create must be callable")
        if self.dispose is not None and not callable(self.dispose):
            raise TypeError("Provider binding dispose must be callable")
        gates = tuple(self.visibility_gates)
        if any(not isinstance(gate, CapabilityBundleVisibilityGate) for gate in gates):
            raise TypeError("Provider visibility gates must be typed")
        if len({id(gate) for gate in gates}) != len(gates):
            raise ValueError("Provider visibility gates must be unique")
        object.__setattr__(self, "binding_input_fingerprint", fingerprint)
        object.__setattr__(self, "visibility_gates", gates)

    async def construct(
        self,
        context: CapabilityProviderContext,
    ) -> CapabilityBundleValue:
        value = self.create(context)
        if inspect.isawaitable(value):
            value = await value
        if not isinstance(value, CapabilityBundleValue):
            raise TypeError("Provider factory must return a CapabilityBundleValue")
        return value

    async def release(self, value: CapabilityBundleValue) -> None:
        disposer = self.dispose
        if disposer is None:
            return
        result = disposer(value)
        if inspect.isawaitable(result):
            await result


def _require_nonempty(value: object, *, name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{name} must not be empty")
    return normalized


__all__ = [
    "CapabilityBundleProviderBinding",
    "CapabilityBundleValue",
    "CapabilityBundleVisibilityError",
    "CapabilityBundleVisibilityGate",
    "CapabilityDependencyBinding",
    "CapabilityFacetBinding",
    "CapabilityProviderContext",
    "CapabilityProviderDisposer",
    "CapabilityProviderFactory",
    "CapabilityRegistrationCollector",
]
