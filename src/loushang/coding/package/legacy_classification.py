"""Classify verified pre-B Coding evidence without authorizing migration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from loushang.harness.package_product._legacy_runtime import (
    LegacyWorkspaceFacts,
    LegacyWorkspaceKind,
    classify_legacy_workspace_members,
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

    if not isinstance(lifecycle, CodingLifecyclePreBMembersV1) or not isinstance(
        package, CodingPackagePreBStoreMembersV1
    ):
        raise TypeError("Coding pre-B member mappings are required")
    return _bind_legacy_workspace_classification(
        classify_legacy_workspace_members(
            _source_projection.classify(source_projection),
            lifecycle.domain_members(),
            package.domain_members(),
        )
    )


def _bind_legacy_workspace_classification(
    facts: LegacyWorkspaceFacts,
) -> CodingLegacyWorkspaceClassificationV1:
    return CodingLegacyWorkspaceClassificationV1(
        facts.kind, _scoped_disables(facts.disables), facts.source_keys,
        facts.lifecycle_names, facts.store_names,
    )


def _scoped_disables(
    disabled: tuple[tuple[CodingSourceScopeV1, str], ...],
) -> tuple[CodingScopedLegacyDisableV1, ...]:
    return tuple(CodingScopedLegacyDisableV1(scope, plugin_id) for scope, plugin_id in disabled)


def classify_coding_legacy_source_configuration(
    source_projection: object,
) -> CodingLegacySourceConfigurationV1:
    """Validate the frozen settings projection without reading mutable state."""

    disabled, sources = _source_projection.classify(source_projection)
    return CodingLegacySourceConfigurationV1(
        disabled_plugins=_scoped_disables(disabled),
        configured_source_keys=sources,
    )


__all__ = [
    "CodingLegacySourceConfigurationV1",
    "CodingLegacyWorkspaceClassificationV1",
    "CodingLegacyWorkspaceKindV1",
    "CodingScopedLegacyDisableV1",
    "classify_coding_legacy_source_configuration",
    "classify_coding_legacy_workspace",
]
