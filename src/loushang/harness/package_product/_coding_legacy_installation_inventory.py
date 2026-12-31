"""Compatibility exports for migration.coding.installation_inventory."""

from .migration.coding import installation_inventory as _impl

CodingLegacyBuiltinIntentV1 = _impl.CodingLegacyBuiltinIntentV1
CodingLegacyInstalledState = _impl.CodingLegacyInstalledState
CodingLegacyInventoryError = _impl.CodingLegacyInventoryError
_BUILTINS = _impl._BUILTINS
_MAX_REMOVAL_BINDINGS = _impl._MAX_REMOVAL_BINDINGS
_legacy_inventory_reader = _impl._legacy_inventory_reader
_read_legacy_inventory = _impl._read_legacy_inventory
