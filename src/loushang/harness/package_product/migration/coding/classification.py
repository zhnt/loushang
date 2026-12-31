"""Classify verified pre-B Coding evidence without authorizing migration."""

from __future__ import annotations

from loushang.harness.package_product._coding_package_layout import (
    CodingLifecyclePreBMembersV1,
    CodingPackagePreBStoreMembersV1,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacySourceConfigurationV1 as CodingLegacySourceConfigurationV1,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyWorkspaceClassificationV1 as CodingLegacyWorkspaceClassificationV1,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyWorkspaceKindV1 as CodingLegacyWorkspaceKindV1,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingScopedLegacyDisableV1 as CodingScopedLegacyDisableV1,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingSourceScopeV1 as CodingSourceScopeV1,
)
from loushang.harness.package_product.migration.coding.source_snapshot import (
    _source_projection,
)
from loushang.harness.package_product.migration.runtime import (
    LegacySourceClassifier,
)
from loushang.harness.sdk_surface import _restore_module_identities

_CLASSIFIER = LegacySourceClassifier(
    classify_projection=_source_projection.classify,
    lifecycle_type=CodingLifecyclePreBMembersV1,
    package_type=CodingPackagePreBStoreMembersV1,
    invalid_members="Coding pre-B member mappings are required",
    make_disable=CodingScopedLegacyDisableV1,
    make_configuration=CodingLegacySourceConfigurationV1,
    make_workspace=CodingLegacyWorkspaceClassificationV1,
)
_bind_legacy_workspace_classification = _CLASSIFIER.bind_workspace


def classify_coding_legacy_workspace(
    source_projection: object,
    *,
    lifecycle: CodingLifecyclePreBMembersV1,
    package: CodingPackagePreBStoreMembersV1,
) -> CodingLegacyWorkspaceClassificationV1:
    """Partition exact snapshot inputs while preserving settings scope.

    The caller must supply the verified Source projection while its settings
    locks are held. This function never reads old bytes or grants a B revision.
    """

    return _CLASSIFIER.workspace(
        source_projection, lifecycle=lifecycle, package=package,
    )


def classify_coding_legacy_source_configuration(
    source_projection: object,
) -> CodingLegacySourceConfigurationV1:
    """Validate the frozen settings projection without reading mutable state."""

    return _CLASSIFIER.configuration(source_projection)


__all__ = [
    "CodingLegacySourceConfigurationV1",
    "CodingLegacyWorkspaceClassificationV1",
    "CodingLegacyWorkspaceKindV1",
    "CodingScopedLegacyDisableV1",
    "classify_coding_legacy_source_configuration",
    "classify_coding_legacy_workspace",
]


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_legacy_classification"
)
