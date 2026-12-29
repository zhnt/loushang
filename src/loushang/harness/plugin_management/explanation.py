"""Compatibility exports for queries.explanation."""

from .queries import explanation as _owner

Literal = _owner.Literal
PLUGIN_MANAGEMENT_EXPLANATION_VERSION = _owner.PLUGIN_MANAGEMENT_EXPLANATION_VERSION
PluginInstallationKeyV1 = _owner.PluginInstallationKeyV1
PluginManagementConvergence = _owner.PluginManagementConvergence
PluginManagementExplanationProjector = _owner.PluginManagementExplanationProjector
PluginManagementInstallationExplanationV1 = _owner.PluginManagementInstallationExplanationV1
PluginManagementOwnerRevisionsV1 = _owner.PluginManagementOwnerRevisionsV1
__all__ = _owner.__all__
