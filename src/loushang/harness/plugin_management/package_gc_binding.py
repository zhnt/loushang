"""Compatibility exports for gc.binding."""

from .gc import binding as _owner

PackageDesiredStateCommitRequestV1 = _owner.PackageDesiredStateCommitRequestV1
PluginPackageGcBindingError = _owner.PluginPackageGcBindingError
PluginPackageGcBindingJournal = _owner.PluginPackageGcBindingJournal
PluginPackageGcBindingV1 = _owner.PluginPackageGcBindingV1
PluginPackageGcClaimV1 = _owner.PluginPackageGcClaimV1
PluginPackageRevisionRefV1 = _owner.PluginPackageRevisionRefV1
PluginPackageUpdateAnchorV1 = _owner.PluginPackageUpdateAnchorV1
__all__ = _owner.__all__
_binding_id = _owner._binding_id
