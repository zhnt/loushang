"""Compatibility exports for existing callers."""

from loushang.plugin.protocol.engine import (
    MANAGED_SKILL_ACTION_CONFIGURATION_KEY,
    PLUGIN_ENGINE_API_VERSION,
    PLUGIN_ENGINE_FEATURES,
    PLUGIN_MANIFEST_VERSION,
    STABLE_PLUGIN_MANIFEST_FIELDS,
    PluginEngineContract,
    PluginEngineDiagnostic,
    inspect_plugin_engine_contract,
    required_plugin_engine_features,
)

__all__ = [
    "PLUGIN_ENGINE_API_VERSION",
    "PLUGIN_ENGINE_FEATURES",
    "PLUGIN_MANIFEST_VERSION",
    "MANAGED_SKILL_ACTION_CONFIGURATION_KEY",
    "STABLE_PLUGIN_MANIFEST_FIELDS",
    "PluginEngineContract",
    "PluginEngineDiagnostic",
    "inspect_plugin_engine_contract",
    "required_plugin_engine_features",
]
