"""Compatibility imports for the local Plugin terminal commands."""

from loushang.harness.cli._coding_plugin_management import (
    CodingPluginUiCommandClient as CodingPluginUiCommandClient,
)
from loushang.harness.cli._coding_plugin_management import (
    execute_coding_plugin_management_ui_command as execute_coding_plugin_management_ui_command,
)

__all__ = ["execute_coding_plugin_management_ui_command"]
