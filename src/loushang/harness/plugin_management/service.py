"""Compatibility exports for service."""

from .execution import history as _history
from .execution import service as _service

PluginManagementError = _history.PluginManagementError
decode_plugin_management_operation_capture = _history.decode_plugin_management_operation_capture
inspect_settled_management_capture = _history.inspect_settled_management_capture
_ReplayedOperations = _history._ReplayedOperations

PLUGIN_MANAGEMENT_TERMINAL_ERROR_CODES = _service.PLUGIN_MANAGEMENT_TERMINAL_ERROR_CODES
PLUGIN_UPDATE_TERMINAL_ERROR_CODES = _service.PLUGIN_UPDATE_TERMINAL_ERROR_CODES
PluginDesiredStateLedgerPort = _service.PluginDesiredStateLedgerPort
PluginManagementCommand = _service.PluginManagementCommand
PluginManagementOperationEvent = _service.PluginManagementOperationEvent
PluginManagementService = _service.PluginManagementService
PluginRetirementIntentLedgerPort = _service.PluginRetirementIntentLedgerPort
PluginRetirementSetLedgerPort = _service.PluginRetirementSetLedgerPort
TYPE_CHECKING = _service.TYPE_CHECKING

del _history, _service

__all__ = [
    "PluginDesiredStateLedgerPort",
    "PluginManagementError",
    "PluginManagementService",
    "decode_plugin_management_operation_capture",
    "PluginRetirementIntentLedgerPort",
    "PluginRetirementSetLedgerPort",
]
