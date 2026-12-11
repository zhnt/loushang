"""Frozen Coding module routes for the SDK compatibility importer."""

from __future__ import annotations

from loushang.harness.sdk_surface import (
    SdkModuleFacade,
    SdkModuleImports,
    install_sdk_module_imports,
)

from ._compat.root_names import ALIASES as _SOURCE_ALIASES
from ._compat.root_names import NAMES as _ROOT_NAMES
from .package._legacy_names import NAMES as _PACKAGE_NAMES

_ROUTES = {
    **_ROOT_NAMES,
    **{
        f"loushang.coding.package_{name}": f"loushang.coding.package.{name}"
        for name in _PACKAGE_NAMES
    },
}


def install() -> SdkModuleImports:
    return install_sdk_module_imports(
        "loushang.coding",
        aliases=_ROUTES,
        source_aliases=_SOURCE_ALIASES,
        bootstrap_marker="_coding_import_bootstrap",
        facades={
            "loushang.coding.domain.work": SdkModuleFacade.from_owner(
                "Compatibility forwarding module for the Coding HarnessWork adapter.",
                "loushang.coding.adapters.harnesswork",
                ("CODING_WORK_CHANNEL_PROFILE", "CODING_WORK_PROFILE",
                 "create_coding_work_runtime", "project_coding_runtime_event", "run_coding_work_channel"),
            ),
            "loushang.coding.interaction.reasoning": SdkModuleFacade.from_owner(
                "Compatibility imports for the shared Session reasoning operations.",
                "loushang.harness.session.model_selection",
                ("effective_reasoning_label", "reasoning_choices", "reasoning_description",
                 "select_reasoning_level"),
            ),
            "loushang.coding.presentation.tui.model_selection": SdkModuleFacade(
                "Compatibility entry point for terminal model selection.",
                (
                    ("loushang.harnesstui.selection.interaction",
                     (("ModelInteractionChooser", "ModelPaletteChooser"),)),
                    ("loushang.harnesstui.selection.binding",
                     (("select_session_model_preference", "select_available_model"),)),
                ),
            ),
            "loushang.coding.presentation.tui.reasoning": SdkModuleFacade.from_owner(
                "Compatibility imports for the shared terminal reasoning selector.",
                "loushang.harnesstui.selection.binding",
                ("bind_reasoning_selection", "build_reasoning_selector"),
            ),
            "loushang.coding.plugin_management_cli": SdkModuleFacade.with_compatibility_imports(
                "Compatibility exports for Coding Plugin management bindings.",
                (
                    ("loushang.harness.cli._coding_plugin_management", (), ("CODING_WORKSPACE_PLUGIN_MANAGEMENT",)),
                    ("loushang.harness.plugin_management.configured_sources",
                     ("CodingConfiguredPluginSourceProjection", "CodingConfiguredPluginSourceSettingsPort",
                      "CodingPluginManagementCliError"), ()),
                ),
            ),
            "loushang.coding.plugin_management_command_sdk": SdkModuleFacade.from_owner(
                "Coding SDK names for the fenced Plugin command client.",
                "loushang.harness.cli._coding_plugin_management",
                ("CodingPluginManagementCommandClientV1", "CodingPluginManagementCommandSdkError",
                 "open_coding_plugin_management_command_client", "open_coding_plugin_management_tui_command_client"),
                compatibility_names=("CODING_WORKSPACE_PLUGIN_MANAGEMENT", "CodingPluginLifecycleStateLayout",
                                     "resolve_coding_plugin_lifecycle_state_layout"),
            ),
        },
    )
