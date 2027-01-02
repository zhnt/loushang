"""Compatibility imports for the public author facade."""

from loushang.plugin.sdk.declaration import (
    PluginDefinitionBuilder,
    PluginDefinitionFunction,
    plugin_definition,
)
from loushang.plugin.sdk.providers import (
    CapabilityProviderSpec,
    Contract,
    capability_provider,
    capability_requirement,
)
from loushang.plugin.sdk.resources import (
    ResourceItemSpec,
    resource,
    skill_action,
    skill_action_effect,
)

__all__ = [
    "CapabilityProviderSpec",
    "Contract",
    "PluginDefinitionBuilder",
    "PluginDefinitionFunction",
    "ResourceItemSpec",
    "capability_provider",
    "capability_requirement",
    "plugin_definition",
    "resource",
    "skill_action",
    "skill_action_effect",
]
