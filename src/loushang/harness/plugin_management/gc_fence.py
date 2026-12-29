"""Compatibility exports for fencing.gate."""

from .fencing import gate as _owner

PluginPackageGcReferenceGatePort = _owner.PluginPackageGcReferenceGatePort
gc_reference_guard = _owner.gc_reference_guard
gc_session_guard = _owner.gc_session_guard
_ReservationGate = _owner._ReservationGate
__all__ = _owner.__all__
