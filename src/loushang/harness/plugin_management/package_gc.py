"""Compatibility exports for gc.projection."""

from loushang.harness.sdk_surface import _restore_module_identities

from .gc import projection as _owner

PLUGIN_PACKAGE_GC_OPERATOR_PROJECTION_VERSION = _owner.PLUGIN_PACKAGE_GC_OPERATOR_PROJECTION_VERSION
PluginCleanupTaskSnapshotV1 = _owner.PluginCleanupTaskSnapshotV1
PluginPackageGcCandidateV1 = _owner.PluginPackageGcCandidateV1
PluginPackageGcOperatorProjectionV1 = _owner.PluginPackageGcOperatorProjectionV1
PluginPackageGcOperatorRowV1 = _owner.PluginPackageGcOperatorRowV1
PluginPackageGcReadModel = _owner.PluginPackageGcReadModel
PluginPackageGcSnapshotSourcePort = _owner.PluginPackageGcSnapshotSourcePort
PluginPackageRevisionRefV1 = _owner.PluginPackageRevisionRefV1
__all__ = _owner.__all__

_restore_module_identities(vars(_owner), _owner.__name__, __name__)
del _restore_module_identities
