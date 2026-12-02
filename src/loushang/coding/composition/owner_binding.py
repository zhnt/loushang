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
        CodingBasePluginOwners,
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
    plugin_assembly = (
        capability_assembly.plugin_assembly if capability_assembly is not None
        else base_session_assembly.plugin_assembly if base_session_assembly is not None else None
    )

    def build_base(*, clock: Callable[[], int], tool_options: ToolsOptions) -> CodingBasePluginOwners:
        if product_base is not None:
            return product_base.build_owners(clock=clock, tool_options=tool_options)
        assert base_assembly is not None and plugin_assembly is not None
        return build_coding_base_plugin_owners(
            base_assembly, plugin_assembly, clock=clock, tool_options=tool_options,
        )

    return prepare_catalog_owner_bindings(
        has_catalog_bootstrap=has_catalog_bootstrap,
        base=product_base if product_base is not None else base_assembly,
        build_base=build_base if product_base is not None or plugin_assembly is not None else None,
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
