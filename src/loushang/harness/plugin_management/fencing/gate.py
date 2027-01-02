"""Neutral reference-writer fence for a future executable Package GC owner."""

from __future__ import annotations

from collections.abc import Container
from contextlib import AbstractContextManager, nullcontext
from typing import Protocol

from loushang.harness.plugin_management.model.records import PluginPackageRevisionRefV1
from loushang.harness.sdk_surface import _restore_module_identities


class PluginPackageGcReferenceGatePort(Protocol):
    def guard(
        self,
    ) -> AbstractContextManager[frozenset[PluginPackageRevisionRefV1]]: ...


class _ReservationGate:
    """Nominal opt-in. A foreign guard may have unrelated keyword semantics."""

    def guard(
        self, *, require_write: bool = False
    ) -> AbstractContextManager[frozenset[PluginPackageRevisionRefV1]]:
        raise NotImplementedError

    def _session_reference_guard(
        self,
    ) -> AbstractContextManager[Container[PluginPackageRevisionRefV1]]:
        raise NotImplementedError


def gc_reference_guard(
    gate: PluginPackageGcReferenceGatePort | None,
) -> AbstractContextManager[frozenset[PluginPackageRevisionRefV1]]:
    if gate is None:
        return nullcontext(frozenset())
    if isinstance(gate, _ReservationGate):
        return gate.guard(require_write=True)
    return gate.guard()


def gc_session_guard(
    gate: PluginPackageGcReferenceGatePort | None,
) -> AbstractContextManager[Container[PluginPackageRevisionRefV1]]:
    """Keep the reference fence held while checking individual Session packages."""
    if isinstance(gate, _ReservationGate):
        return gate._session_reference_guard()
    return gc_reference_guard(gate)


__all__ = ["PluginPackageGcReferenceGatePort", "gc_reference_guard"]


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.gc_fence"
)
