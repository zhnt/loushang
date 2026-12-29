"""Compatibility exports for gc.results."""

from .gc import results as _owner

GcAttemptDisposition = _owner.GcAttemptDisposition
PackageStoreGcResultV1 = _owner.PackageStoreGcResultV1
PluginPackageGcAttemptV1 = _owner.PluginPackageGcAttemptV1
PluginPackageGcResultError = _owner.PluginPackageGcResultError
PluginPackageGcResultJournal = _owner.PluginPackageGcResultJournal
__all__ = _owner.__all__
