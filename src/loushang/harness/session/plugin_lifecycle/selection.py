"""Read-only package pins held by an existing Session."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol, runtime_checkable

from loushang.harness.plugin_management import PluginPackageRevisionRefV1

if TYPE_CHECKING:
    from loushang.harness.package_product._selected_plugin_revisions import (
        ProductSessionSelection,
    )

    from ._composition_cleanup import _PublishedCapabilityComposition


@dataclass(frozen=True, slots=True)
class SessionPluginPins:
    revisions: tuple[PluginPackageRevisionRefV1, ...]
    complete: bool
    excluded_ids: frozenset[str] = frozenset()


@runtime_checkable
class SessionPluginSelection(Protocol):
    def observe_plugin_selection(self) -> SessionPluginPins | None: ...


def observe_pins(
    selected: ProductSessionSelection,
    *,
    base_id: str,
    base_lease: object | None,
    capabilities: _PublishedCapabilityComposition | None,
    deferred: bool,
    deferred_id: str | None,
    active_generation: object | None,
) -> SessionPluginPins:
    """Observe references only. Never call lease rechecks or activate a deferred slot."""
    pins: dict[str, PluginPackageRevisionRefV1] = {}
    complete = selected.runtime is not None
    excluded: set[str] = set()

    def add(key: str, ref: object) -> None:
        if not isinstance(ref, PluginPackageRevisionRefV1) or ref.plugin_id != key:
            raise ValueError("Inconsistent Session package")
        if pins.setdefault(key, ref) != ref:
            raise ValueError("Ambiguous Session package")

    for manifest in selected.manifests():
        add(manifest.manifest.name, manifest.snapshot.package_revision)
    if base_lease is not None:
        add(base_id, getattr(base_lease, "package_revision", None))
    if capabilities is not None:
        for key, lease in capabilities.management_leases.items():
            add(key, lease.package_revision)
    if deferred:
        if not deferred_id:
            complete = False
        else:
            excluded.add(deferred_id)
            assembly = getattr(active_generation, "assembly", None)
            leases = getattr(assembly, "management_leases", None)
            if leases is not None and deferred_id in leases:
                add(deferred_id, leases[deferred_id].package_revision)
    return SessionPluginPins(tuple(pins.values()), complete, frozenset(excluded))
