"""Select Coding owners for Session registration."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from loushang.coding.arch._plugin_tool_owner import CodingArchToolRegistrationSlot
from loushang.coding.composition.base_owners import CodingBaseToolRegistrationSlot
from loushang.coding.composition.base_plugin import build_coding_base_plugin_owners
from loushang.coding.lsp._plugin_tool_owner import CodingLspToolRegistrationSlot
from loushang.harness.session.tool_owner_binding import (
    PreparedOwnerBindings,
    prepare_catalog_owner_bindings,
)
from loushang.harness.session.tool_owner_binding import (
    prepare_session_owner_bindings as prepare_session_owner_bindings,
)
from loushang.harness.tools.workspace.factory import ToolsOptions as ToolsOptions

if TYPE_CHECKING:
    from loushang.coding.arch._plugin_tool_owner import CodingArchToolOwner
    from loushang.coding.composition.base_plugin import (
        CodingBasePluginAssembly,
        CodingBasePluginSessionAssembly,
    )
    from loushang.coding.composition.base_product import CodingBaseProductCompilation
    from loushang.coding.composition.capability_plugins import (
        CodingCapabilityPluginCompositionAssembly,
    )
    from loushang.coding.lsp._plugin_tool_owner import CodingLspToolOwner
    from loushang.harness.config.agent import SettingsManager
    from loushang.harness.diagnostics.service import DiagnosticsService


def prepare_owner_bindings(
    *,
    has_catalog_bootstrap: bool,
    base_assembly: CodingBasePluginAssembly | None,
    base_session_assembly: CodingBasePluginSessionAssembly | None,
    product_base: CodingBaseProductCompilation | None,
    capability_assembly: CodingCapabilityPluginCompositionAssembly | None,
    lsp_tool_owner: CodingLspToolOwner | None,
    arch_tool_owner: CodingArchToolOwner | None,
    settings_manager: SettingsManager | None,
    diagnostics_service: DiagnosticsService | None,
    clock: Callable[[], int] | None,
    product_label: str,
) -> PreparedOwnerBindings:
    """Select Coding owners and hand their registration to Harness Session."""
    return prepare_catalog_owner_bindings(
        has_catalog_bootstrap=has_catalog_bootstrap,
        legacy_base=base_assembly,
        legacy_session=base_session_assembly,
        capabilities=capability_assembly,
        product_base=product_base,
        build_legacy_base=lambda base, assembly, *, clock, tool_options: build_coding_base_plugin_owners(
            base, assembly, clock=clock, tool_options=tool_options,
        ),
        base_slot=CodingBaseToolRegistrationSlot,
        capability_packs=(
            (lsp_tool_owner, CodingLspToolRegistrationSlot),
            (arch_tool_owner, CodingArchToolRegistrationSlot),
        ),
        settings=settings_manager,
        diagnostics=diagnostics_service,
        clock=clock,
        product_label=product_label,
    )
