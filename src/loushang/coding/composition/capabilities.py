"""Coding-owned Product capability identities and mount policy."""

from __future__ import annotations

from collections.abc import Mapping

from loushang.coding import _CODING_LSP_CAPABILITY as CODING_LSP_CAPABILITY
from loushang.harness.config.agent import CapabilityMountMode
from loushang.harness.session.composition_evidence import (
    configured_mount_mode,
    parse_mount,
)

CODING_ARCH_CAPABILITY = "coding.arch"
_CODING_CAPABILITY_DEFAULTS: Mapping[str, CapabilityMountMode] = {
    CODING_ARCH_CAPABILITY: "on_demand",
    CODING_LSP_CAPABILITY: "on_demand",
}


def coding_capability_mount_mode(
    settings_manager: object | None,
    capability: str,
) -> CapabilityMountMode:
    """Resolve one Coding capability without leaking Product ids into Harness."""

    return configured_mount_mode(
        settings_manager,
        capability,
        _CODING_CAPABILITY_DEFAULTS.get(capability, "disabled"),
    )


def parse_capability_mount(value: str) -> tuple[str, CapabilityMountMode]:
    """Parse the generic ``CAPABILITY=MODE`` Coding CLI form."""

    return parse_mount(value)


__all__ = [
    "CODING_ARCH_CAPABILITY",
    "CODING_LSP_CAPABILITY",
    "coding_capability_mount_mode",
    "parse_capability_mount",
]
