"""Compatibility exports for gc.dependency_journal."""

from .gc import dependency_journal as _owner

DependencyGcEvent = _owner.DependencyGcEvent
Literal = _owner.Literal
PackageDependencyGcAttemptV1 = _owner.PackageDependencyGcAttemptV1
PackageDependencyGcJournal = _owner.PackageDependencyGcJournal
PackageDependencyGcJournalError = _owner.PackageDependencyGcJournalError
PackageDependencyGcStartV1 = _owner.PackageDependencyGcStartV1
PackageStoreGcResultV1 = _owner.PackageStoreGcResultV1
__all__ = _owner.__all__
