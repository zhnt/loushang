"""Compatibility exports for existing callers."""

from loushang.plugin.artifacts.packages.validation import (
    PLUGIN_ENGINE_API_VERSION,
    PLUGIN_ENGINE_FEATURES,
    PLUGIN_MANIFEST_VERSION,
    PluginValidationDiagnostic,
    PluginValidationResult,
    validate_package,
)

__all__ = [
    "PLUGIN_ENGINE_API_VERSION",
    "PLUGIN_ENGINE_FEATURES",
    "PLUGIN_MANIFEST_VERSION",
    "PluginValidationDiagnostic",
    "PluginValidationResult",
    "validate_package",
]
