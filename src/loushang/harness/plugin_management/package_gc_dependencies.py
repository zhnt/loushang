"""Compatibility exports for gc.dependencies."""

from .gc import dependencies as _owner

Literal = _owner.Literal
PackageDependencyGcInspectionV1 = _owner.PackageDependencyGcInspectionV1
PackageDependencyGcTargetError = _owner.PackageDependencyGcTargetError
PackageDependencyGcTargetV1 = _owner.PackageDependencyGcTargetV1
PackageDependencyRetentionV1 = _owner.PackageDependencyRetentionV1
PackageStoreSettlementRecordV1 = _owner.PackageStoreSettlementRecordV1
VerifiedArtifactRefV1 = _owner.VerifiedArtifactRefV1
project_package_dependency_retention = _owner.project_package_dependency_retention
resolve_package_dependency_gc_target = _owner.resolve_package_dependency_gc_target
__all__ = _owner.__all__
