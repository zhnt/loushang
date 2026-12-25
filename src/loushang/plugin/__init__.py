"""Stable public Plugin authoring and inert validation SDK."""

from importlib import import_module
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from loushang.plugin.artifacts.packages.spec import (
        PluginPackageArtifact,
        PluginPackageSpec,
    )
    from loushang.plugin.artifacts.packages.validation import (
        PLUGIN_ENGINE_API_VERSION,
        PLUGIN_ENGINE_FEATURES,
        PLUGIN_MANIFEST_VERSION,
        PluginValidationDiagnostic,
        PluginValidationResult,
        validate_package,
    )
    from loushang.plugin.artifacts.packages.writer import write_package_tree
    from loushang.plugin.authoring.coding.data import (
        build_coding_data_prompt_wheel,
        build_coding_data_skill_wheel,
        build_coding_data_theme_wheel,
        write_coding_data_prompt_wheel,
        write_coding_data_skill_wheel,
        write_coding_data_theme_wheel,
    )
    from loushang.plugin.authoring.coding.local_worker import (
        build_coding_local_worker_candidate_wheel,
        write_coding_local_worker_candidate_wheel,
    )
    from loushang.plugin.authoring.coding.scaffold import (
        CodingDataScaffold,
        create_coding_data_scaffold,
    )
    from loushang.plugin.authoring.compiler import package
    from loushang.plugin.protocol.skill_actions import (
        ManagedSkillActionDeclaration,
        SkillActionEffect,
    )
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
    "PLUGIN_ENGINE_API_VERSION",
    "PLUGIN_ENGINE_FEATURES",
    "PLUGIN_MANIFEST_VERSION",
    "CapabilityProviderSpec",
    "CodingDataScaffold",
    "Contract",
    "PluginDefinitionBuilder",
    "PluginDefinitionFunction",
    "PluginPackageArtifact",
    "PluginPackageSpec",
    "PluginValidationDiagnostic",
    "PluginValidationResult",
    "ResourceItemSpec",
    "ManagedSkillActionDeclaration",
    "SkillActionEffect",
    "capability_provider",
    "capability_requirement",
    "create_coding_data_scaffold",
    "build_coding_data_prompt_wheel",
    "build_coding_data_skill_wheel",
    "build_coding_data_theme_wheel",
    "build_coding_local_worker_candidate_wheel",
    "plugin_definition",
    "package",
    "resource",
    "skill_action",
    "skill_action_effect",
    "validate_package",
    "write_coding_data_prompt_wheel",
    "write_coding_data_skill_wheel",
    "write_coding_data_theme_wheel",
    "write_coding_local_worker_candidate_wheel",
    "write_package_tree",
]

# Resolve one authoring module at a time so importing a runtime leaf does
# not initialize the package compiler, CLI or host.
_EXPORTS = {
    "ManagedSkillActionDeclaration": "loushang.plugin.protocol.skill_actions",
    "SkillActionEffect": "loushang.plugin.protocol.skill_actions",
    "CapabilityProviderSpec": "loushang.plugin.sdk.providers",
    "Contract": "loushang.plugin.sdk.providers",
    "PluginDefinitionBuilder": "loushang.plugin.sdk.declaration",
    "PluginDefinitionFunction": "loushang.plugin.sdk.declaration",
    "ResourceItemSpec": "loushang.plugin.sdk.resources",
    "capability_provider": "loushang.plugin.sdk.providers",
    "capability_requirement": "loushang.plugin.sdk.providers",
    "plugin_definition": "loushang.plugin.sdk.declaration",
    "resource": "loushang.plugin.sdk.resources",
    "skill_action": "loushang.plugin.sdk.resources",
    "skill_action_effect": "loushang.plugin.sdk.resources",
    "CodingDataScaffold": "loushang.plugin.authoring.coding.scaffold",
    "create_coding_data_scaffold": "loushang.plugin.authoring.coding.scaffold",
    "build_coding_data_prompt_wheel": "loushang.plugin.authoring.coding.data",
    "build_coding_data_skill_wheel": "loushang.plugin.authoring.coding.data",
    "build_coding_data_theme_wheel": "loushang.plugin.authoring.coding.data",
    "write_coding_data_prompt_wheel": "loushang.plugin.authoring.coding.data",
    "write_coding_data_skill_wheel": "loushang.plugin.authoring.coding.data",
    "write_coding_data_theme_wheel": "loushang.plugin.authoring.coding.data",
    "build_coding_local_worker_candidate_wheel": "loushang.plugin.authoring.coding.local_worker",
    "write_coding_local_worker_candidate_wheel": "loushang.plugin.authoring.coding.local_worker",
    "PluginPackageArtifact": "loushang.plugin.artifacts.packages.spec",
    "PluginPackageSpec": "loushang.plugin.artifacts.packages.spec",
    "package": "loushang.plugin.authoring.compiler",
    "PLUGIN_ENGINE_API_VERSION": "loushang.plugin.artifacts.packages.validation",
    "PLUGIN_ENGINE_FEATURES": "loushang.plugin.artifacts.packages.validation",
    "PLUGIN_MANIFEST_VERSION": "loushang.plugin.artifacts.packages.validation",
    "PluginValidationDiagnostic": "loushang.plugin.artifacts.packages.validation",
    "PluginValidationResult": "loushang.plugin.artifacts.packages.validation",
    "validate_package": "loushang.plugin.artifacts.packages.validation",
    "write_package_tree": "loushang.plugin.artifacts.packages.writer",
}


def __getattr__(name: str) -> object:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()).union(__all__))
