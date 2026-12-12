"""Public Coding Product capability identities."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.coding import _CODING_ARCH_CAPABILITY as CODING_ARCH_CAPABILITY
from loushang.coding import _CODING_LSP_CAPABILITY as CODING_LSP_CAPABILITY

if TYPE_CHECKING:
    from loushang.harness.config.agent import CapabilityMountMode


def coding_capability_mount_mode(
    settings_manager: object | None, capability: str,
) -> CapabilityMountMode:
    from loushang.coding.composition.sets import resolve_coding_composition_set

    return resolve_coding_composition_set("coding-architecture").read_mount_mode(settings_manager, capability)


__all__ = ["CODING_ARCH_CAPABILITY", "CODING_LSP_CAPABILITY", "coding_capability_mount_mode"]
