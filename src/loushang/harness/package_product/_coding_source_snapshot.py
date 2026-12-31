"""Compatibility exports for migration.coding.source_snapshot."""

from .migration.coding import source_snapshot as _impl

_BUILTINS = _impl._BUILTINS
_CONSUMPTION_BLOCKING_SOURCE_KEYS = _impl._CONSUMPTION_BLOCKING_SOURCE_KEYS
_LEGACY_DISABLE_SETTING = _impl._LEGACY_DISABLE_SETTING
_MAX_SETTINGS_BYTES = _impl._MAX_SETTINGS_BYTES
_PROJECTION_NAME = _impl._PROJECTION_NAME
_SOURCE_KEYS = _impl._SOURCE_KEYS
_SOURCE_KEY_MARKERS = _impl._SOURCE_KEY_MARKERS
_source_projection = _impl._source_projection
