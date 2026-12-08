"""Coding-owned admission adapter for externally variable runtime capabilities."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from loushang.coding.composition.plan import CODING_CAPABILITY_PLAN
from loushang.harness.extensions.types import LoadedExtension
from loushang.harness.runtime import SIDE_QUESTION_PROVIDER_SLOT
from loushang.harness.session.extension_profiles import (
    SessionExtensionDeclarationPreflight,
    SessionExtensionProfileResolution,
)

SIDE_QUESTION_RUNTIME_PERMISSION = SIDE_QUESTION_PROVIDER_SLOT.key
_EXTENSION_SLOT_PERMISSIONS = {
    SIDE_QUESTION_PROVIDER_SLOT.key: frozenset({SIDE_QUESTION_RUNTIME_PERMISSION}),
}


@dataclass(frozen=True)
class CodingCapabilityProfileResolution(SessionExtensionProfileResolution):
    """Pure resolved profile plus the Product-approved executable factories."""


def resolve_coding_capability_profile(
    extensions: Iterable[LoadedExtension],
) -> CodingCapabilityProfileResolution:
    """Admit active Coding Extension replacements and resolve one final profile."""

    return CodingExtensionDeclarationPreflight.resolve(extensions, CodingCapabilityProfileResolution)


@dataclass(frozen=True)
class CodingExtensionDeclarationPreflight(SessionExtensionDeclarationPreflight):
    """Product policy shared by Session startup and Extension refresh."""

    _plan = CODING_CAPABILITY_PLAN
    _slot_permissions = _EXTENSION_SLOT_PERMISSIONS
    _product_label = "Coding"
    _factory_error = "Extension side-question replacement must create a Provider factory"


__all__ = [
    "CodingExtensionDeclarationPreflight",
    "CodingCapabilityProfileResolution",
    "SIDE_QUESTION_RUNTIME_PERMISSION",
    "resolve_coding_capability_profile",
]
