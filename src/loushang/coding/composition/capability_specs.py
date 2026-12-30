"""Closed first-party specifications consumed by Coding's neutral composer."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, TypeAlias

from loushang.coding.composition.capability_metadata import (
    CODING_ARCH_CAPABILITY_DEFINITION,
    CODING_LSP_CAPABILITY_DEFINITION,
)
from loushang.coding.composition.dependency_grants import (
    coding_arch_default_plugin_root,
    coding_lsp_default_plugin_root,
)
from loushang.harness.capabilities.contracts import CapabilityDefinition
from loushang.harness.session.tool_owner_binding import SessionCapabilityToolPack

if TYPE_CHECKING:
    from loushang.coding.arch._plugin_tool_owner import CodingArchToolOwner
    from loushang.coding.arch._provider_api import CodingArchPluginConfigV1
    from loushang.coding.lsp._plugin_tool_owner import CodingLspToolOwner
    from loushang.coding.lsp._provider_api import CodingLspPluginConfigV1

    CodingCapabilityPluginConfig: TypeAlias = CodingLspPluginConfigV1 | CodingArchPluginConfigV1
    CodingCapabilityToolOwner: TypeAlias = CodingLspToolOwner | CodingArchToolOwner


def __getattr__(name: str) -> object:
    if name == "CodingCapabilityPluginConfig":
        return _lsp_config() | _arch_config()
    if name == "CodingCapabilityToolOwner":
        return _lsp_pack().owner_type | _arch_pack().owner_type
    raise AttributeError(name)


def _lsp_config() -> type[CodingLspPluginConfigV1]:
    from loushang.coding.lsp._provider_api import CodingLspPluginConfigV1

    return CodingLspPluginConfigV1


def _arch_config() -> type[CodingArchPluginConfigV1]:
    from loushang.coding.arch._provider_api import CodingArchPluginConfigV1

    return CodingArchPluginConfigV1


def _lsp_pack() -> SessionCapabilityToolPack[CodingLspToolOwner]:
    from loushang.coding.lsp._plugin_tool_owner import (
        CodingLspToolOwner,
        CodingLspToolRegistrationSlot,
    )

    return SessionCapabilityToolPack(CodingLspToolOwner, CodingLspToolRegistrationSlot, "Coding LSP")


def _arch_pack() -> SessionCapabilityToolPack[CodingArchToolOwner]:
    from loushang.coding.arch._plugin_tool_owner import (
        CodingArchToolOwner,
        CodingArchToolRegistrationSlot,
    )

    return SessionCapabilityToolPack(CodingArchToolOwner, CodingArchToolRegistrationSlot, "Coding Arch")


@dataclass(frozen=True, slots=True)
class CodingCapabilityPluginSpec:
    """All Product policy needed to compose one first-party Provider package."""

    plugin_id: str
    capability: CapabilityDefinition
    source_root: Callable[[], Path]
    resolve_config: Callable[[], type[object]]
    provider_id: str
    provider_contribution_id: str
    provider_owner_policy_revision: str
    requested_authorities: tuple[str, ...]
    resolve_pack: Callable[[], SessionCapabilityToolPack[CodingCapabilityToolOwner]]

    @property
    def configuration_type(self) -> type[object]:
        return self.resolve_config()

    @property
    def tool_pack(self) -> SessionCapabilityToolPack[CodingCapabilityToolOwner]:
        return self.resolve_pack()

    @property
    def tool_catalog_id(self) -> str:
        return self.tool_pack.owner_type.spec.catalog_id

    @property
    def tool_contribution_id(self) -> str:
        return self.tool_pack.owner_type.spec.contribution_id


CODING_CAPABILITY_PLUGIN_SPECS: tuple[CodingCapabilityPluginSpec, ...] = (
    CodingCapabilityPluginSpec(
        plugin_id="coding.lsp.default",
        capability=CODING_LSP_CAPABILITY_DEFINITION,
        source_root=coding_lsp_default_plugin_root,
        resolve_config=_lsp_config,
        provider_id="coding.lsp.default",
        provider_contribution_id="coding-lsp-default",
        provider_owner_policy_revision="coding-lsp-owner-1",
        requested_authorities=("filesystem", "process"),
        resolve_pack=_lsp_pack,
    ),
    CodingCapabilityPluginSpec(
        plugin_id="coding.arch.default",
        capability=CODING_ARCH_CAPABILITY_DEFINITION,
        source_root=coding_arch_default_plugin_root,
        resolve_config=_arch_config,
        provider_id="coding.arch.default",
        provider_contribution_id="coding-arch-default",
        provider_owner_policy_revision="coding-arch-owner-1",
        requested_authorities=("filesystem",),
        resolve_pack=_arch_pack,
    ),
)

CODING_CAPABILITY_PLUGIN_SPEC_BY_ID: dict[str, CodingCapabilityPluginSpec] = {
    spec.plugin_id: spec for spec in CODING_CAPABILITY_PLUGIN_SPECS
}
CODING_CAPABILITY_PLUGIN_IDS: frozenset[str] = frozenset(CODING_CAPABILITY_PLUGIN_SPEC_BY_ID)


__all__ = [
    "CODING_CAPABILITY_PLUGIN_IDS",
    "CODING_CAPABILITY_PLUGIN_SPECS",
    "CODING_CAPABILITY_PLUGIN_SPEC_BY_ID",
    "CodingCapabilityPluginConfig",
    "CodingCapabilityPluginSpec",
    "CodingCapabilityToolOwner",
]
