"""Compatibility exports for gc.dependency_repair."""

from .gc import dependency_repair as _owner

Literal = _owner.Literal
PackageDependencyGcRepairJournal = _owner.PackageDependencyGcRepairJournal
PackageDependencyGcRepairJournalError = _owner.PackageDependencyGcRepairJournalError
PackageDependencyGcRepairResultV1 = _owner.PackageDependencyGcRepairResultV1
PackageDependencyGcRepairStartV1 = _owner.PackageDependencyGcRepairStartV1
PackageStoreGcResultV1 = _owner.PackageStoreGcResultV1
RepairEvent = _owner.RepairEvent
__all__ = _owner.__all__
