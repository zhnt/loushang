"""Compatibility exports for gc.reservation."""

from .gc import reservation as _owner

GcJournalEvent = _owner.GcJournalEvent
GcReservationEventKind = _owner.GcReservationEventKind
JournalIndex = _owner.JournalIndex
Literal = _owner.Literal
PLUGIN_PACKAGE_GC_RESERVATION_EVENT_VERSION = _owner.PLUGIN_PACKAGE_GC_RESERVATION_EVENT_VERSION
PluginPackageGcCandidateV1 = _owner.PluginPackageGcCandidateV1
PluginPackageGcDeletionStartV2 = _owner.PluginPackageGcDeletionStartV2
PluginPackageGcReservationError = _owner.PluginPackageGcReservationError
PluginPackageGcReservationEventV1 = _owner.PluginPackageGcReservationEventV1
PluginPackageGcReservationJournal = _owner.PluginPackageGcReservationJournal
PluginPackageGcReservationSnapshotV1 = _owner.PluginPackageGcReservationSnapshotV1
threading = _owner.threading
_GateLockState = _owner._GateLockState
_ReservationCodecError = _owner._ReservationCodecError
_ReservedPackages = _owner._ReservedPackages
_SESSION_SCHEMA = _owner._SESSION_SCHEMA
__all__ = _owner.__all__
