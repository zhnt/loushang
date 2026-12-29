"""Compatibility exports for gc.target."""

from .gc import target as _owner

PackageCommittedSetRecordV1 = _owner.PackageCommittedSetRecordV1
PackageStoreSettlementRecordV1 = _owner.PackageStoreSettlementRecordV1
PluginPackageGcBindingV1 = _owner.PluginPackageGcBindingV1
PluginPackageGcClaimV1 = _owner.PluginPackageGcClaimV1
PluginPackageGcRootTargetV1 = _owner.PluginPackageGcRootTargetV1
PluginPackageGcTargetError = _owner.PluginPackageGcTargetError
resolve_plugin_package_gc_root_target = _owner.resolve_plugin_package_gc_root_target
__all__ = _owner.__all__
