"""Compatibility imports for the shared Plugin protocol."""

from __future__ import annotations

from loushang.plugin.protocol.contribution_types import (
    PLUGIN_CONTRIBUTION_INDEX_VERSION,
    PLUGIN_CONTRIBUTION_KINDS,
    PLUGIN_CONTRIBUTION_SCHEMA_V2,
    PLUGIN_CONTRIBUTION_SCHEMA_V3,
    PLUGIN_CONTRIBUTION_SCHEMAS,
    PLUGIN_CONTRIBUTION_SCHEMAS_BY_IR_VERSION,
    PLUGIN_CONTRIBUTION_TYPE_SYSTEM_VERSION,
    PLUGIN_DECLARATION_DOCUMENT_VERSION,
    PLUGIN_DECLARATION_IR_VERSION,
    PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION,
    PLUGIN_LOCAL_WORKER_DECLARATION_DOCUMENT_VERSION,
    PLUGIN_LOCAL_WORKER_DECLARATION_IR_VERSION,
    PLUGIN_OWNER_CONTRIBUTION_KINDS,
    PluginContributionExecutionModel,
    PluginContributionKind,
    PluginContributionSchema,
    PluginContributionTypeRule,
    PluginOwnerContributionKind,
    plugin_contribution_schema_for_index,
    plugin_contribution_schema_for_ir,
)

__all__ = [
    "PLUGIN_CONTRIBUTION_INDEX_VERSION",
    "PLUGIN_CONTRIBUTION_KINDS",
    "PLUGIN_CONTRIBUTION_SCHEMA_V2",
    "PLUGIN_CONTRIBUTION_SCHEMA_V3",
    "PLUGIN_CONTRIBUTION_SCHEMAS",
    "PLUGIN_CONTRIBUTION_SCHEMAS_BY_IR_VERSION",
    "PLUGIN_CONTRIBUTION_TYPE_SYSTEM_VERSION",
    "PLUGIN_DECLARATION_DOCUMENT_VERSION",
    "PLUGIN_DECLARATION_IR_VERSION",
    "PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION",
    "PLUGIN_LOCAL_WORKER_DECLARATION_DOCUMENT_VERSION",
    "PLUGIN_LOCAL_WORKER_DECLARATION_IR_VERSION",
    "PLUGIN_OWNER_CONTRIBUTION_KINDS",
    "PluginContributionExecutionModel",
    "PluginContributionKind",
    "PluginContributionSchema",
    "PluginContributionTypeRule",
    "PluginOwnerContributionKind",
    "plugin_contribution_schema_for_index",
    "plugin_contribution_schema_for_ir",
]
