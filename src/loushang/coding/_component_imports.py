"""Frozen Coding module routes for the SDK compatibility importer."""

from __future__ import annotations

from loushang.harness.sdk_surface import (
    SdkModuleFacade,
    SdkModuleImports,
    install_sdk_module_imports,
)

from ._compat.root_names import ALIASES as _SOURCE_ALIASES
from ._compat.root_names import NAMES as _ROOT_NAMES
from ._compat.root_names import OWNERS as _CURRENT_OWNERS
from .package._legacy_names import NAMES as _PACKAGE_NAMES
from .plugin_manager._legacy_names import NAMES as _MANAGER_NAMES

_ROUTES = {
    **_ROOT_NAMES,
    **{
        f"loushang.coding.package_{name}": f"loushang.coding.package.{name}"
        for name in _PACKAGE_NAMES
    },
    **{
        f"loushang.coding.{old}": f"loushang.coding.plugin_manager.{new}"
        for old, new in _MANAGER_NAMES.items()
    },
    **_CURRENT_OWNERS,
}


def install() -> SdkModuleImports:
    return install_sdk_module_imports(
        "loushang.coding",
        aliases=_ROUTES,
        source_aliases=_SOURCE_ALIASES,
        bootstrap_marker="_coding_import_bootstrap",
        facades={
            "loushang.coding.plugin_manager.binding": SdkModuleFacade.with_compatibility_imports(
                "Compatibility exports for Coding Plugin management bindings.",
                (
                    ("loushang.harness.cli._coding_plugin_management", (), ("CODING_WORKSPACE_PLUGIN_MANAGEMENT",)),
                    ("loushang.harness.plugin_management.configured_sources",
                     ("CodingConfiguredPluginSourceProjection", "CodingConfiguredPluginSourceSettingsPort",
                      "CodingPluginManagementCliError"), ()),
                ),
            ),
            "loushang.coding.plugin_manager.ui": SdkModuleFacade.from_owner(
                "Compatibility imports for the local Plugin terminal commands.",
                "loushang.harness.cli._coding_plugin_management",
                ("execute_coding_plugin_management_ui_command",), compatibility_names=("CodingPluginUiCommandClient",),
            ),
            "loushang.coding.plugin_manager.command_sdk": SdkModuleFacade.from_owner(
                "Coding SDK names for the fenced Plugin command client.",
                "loushang.harness.cli._coding_plugin_management",
                ("CodingPluginManagementCommandClientV1", "CodingPluginManagementCommandSdkError",
                 "open_coding_plugin_management_command_client", "open_coding_plugin_management_tui_command_client"),
                compatibility_names=("CODING_WORKSPACE_PLUGIN_MANAGEMENT", "CodingPluginLifecycleStateLayout",
                                     "resolve_coding_plugin_lifecycle_state_layout"),
            ),
        },
    )
