"""Coding's private, settings-locked pre-B Source configuration projection."""

from __future__ import annotations

from loushang.harness.package_product._legacy_local_migration import (
    _LegacySourceProjection,
)

_LEGACY_DISABLE_SETTING = "disabled_plugins"
_CONSUMPTION_BLOCKING_SOURCE_KEYS = frozenset(
    {"package_roots", "package_sources", "packages", "resource_roots"}
)
_SOURCE_KEYS = _CONSUMPTION_BLOCKING_SOURCE_KEYS | {
    _LEGACY_DISABLE_SETTING,
    "plugin_sources",
}
_PROJECTION_NAME = "coding-source-configuration.json"
_MAX_SETTINGS_BYTES = 4 * 1024 * 1024
_SOURCE_KEY_MARKERS = ("plugin", "package", "resource", "source")
# Original builtin IDs shared by inventory, review and Source reservation.
_BUILTINS = frozenset({"coding.base", "coding.lsp.default", "coding.arch.default"})


_source_projection = _LegacySourceProjection(
    product_id="coding",
    label="Coding",
    source_keys=_SOURCE_KEYS,
    key_markers=_SOURCE_KEY_MARKERS,
    projection_name=_PROJECTION_NAME,
    prefix="coding-pre-b-sources-",
    maximum_bytes=_MAX_SETTINGS_BYTES,
    disabled_setting=_LEGACY_DISABLE_SETTING,
    configured_source_keys=("plugin_sources", "package_roots", "package_sources", "packages"),
    maximum_local_sources=16,
    local_builtin_ids=_BUILTINS,
    loaded_fields=(
        _LEGACY_DISABLE_SETTING,
        "plugin_sources",
        "resource_roots",
        "package_roots",
        "package_sources",
    ),
)
