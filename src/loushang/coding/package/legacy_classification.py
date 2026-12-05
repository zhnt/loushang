"""Classify verified pre-B Coding evidence without authorizing migration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from loushang.harness.package_product._legacy_runtime import (
    LegacySourceClassifier,
    LegacyWorkspaceKind,
)

from .epoch_layout import CodingLifecyclePreBMembersV1, CodingPackagePreBStoreMembersV1
from .source_snapshot import _source_projection

CodingLegacyWorkspaceKindV1 = LegacyWorkspaceKind
CodingSourceScopeV1 = Literal["global", "project"]


@dataclass(frozen=True, slots=True)
class CodingScopedLegacyDisableV1:
    scope: CodingSourceScopeV1
    plugin_id: str


@dataclass(frozen=True, slots=True)
class CodingLegacyWorkspaceClassificationV1:
    """Inventory only; neither Source nor Product admission follows from it."""

    kind: CodingLegacyWorkspaceKindV1
    disabled_plugins: tuple[CodingScopedLegacyDisableV1, ...]
    configured_source_keys: tuple[str, ...]
    lifecycle_members: tuple[str, ...]
    package_members: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CodingLegacySourceConfigurationV1:
    """Scope-preserving settings classification without consulting old roots."""

    disabled_plugins: tuple[CodingScopedLegacyDisableV1, ...]
    configured_source_keys: tuple[str, ...]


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
