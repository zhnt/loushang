"""Original Coding import surface for the Harness Plugin lifecycle binding."""

from __future__ import annotations

from importlib.metadata import version as version
from typing import Literal as Literal

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleError as CodingPluginLifecycleError,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout as CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._coding_package_layout import (
    _lifecycle_error as _lifecycle_error,
)
from loushang.harness.package_product._coding_package_layout import (
    _prepare_private_tree as _prepare_private_tree,
)
from loushang.harness.package_product._coding_package_layout import (
    _workspace_scope_id as _workspace_scope_id,
)
from loushang.harness.package_product._coding_package_layout import (
    matches_coding_workspace_layout as matches_coding_workspace_layout,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout as resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_ephemeral_coding_plugin_lifecycle_state_layout as resolve_ephemeral_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_plugin_enablement import (
    _capture_existing_plugin_enablement_state as _capture_existing_plugin_enablement_state,
)
from loushang.harness.package_product._coding_plugin_enablement import (
    _private_state_read_error as _private_state_read_error,
)
from loushang.harness.package_product._coding_plugin_enablement import (
    project_coding_plugin_enablement_compatibility as project_coding_plugin_enablement_compatibility,
)
from loushang.harness.plugin_management import (
    PluginInstallationKeyV1 as PluginInstallationKeyV1,
)
from loushang.harness.plugin_management import (
    PluginManagementApplicationPorts as PluginManagementApplicationPorts,
)
from loushang.harness.plugin_management import (
    PluginPackageRevisionRefV1 as PluginPackageRevisionRefV1,
)
from loushang.harness.plugin_management import (
    PluginSourceProjectionSourcePort as PluginSourceProjectionSourcePort,
)
from loushang.harness.plugin_management.security_acceptance import (
    PluginInstanceSecurityRetirementJournal as PluginInstanceSecurityRetirementJournal,
)
from loushang.harness.resources.plugins.selection import (
    PluginInstanceRevisionRef as PluginInstanceRevisionRef,
)
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    CodingPluginLifecycle as CodingPluginLifecycle,
)
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    CodingPluginManagementChange as CodingPluginManagementChange,
)
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    CodingPluginSessionLease as CodingPluginSessionLease,
)
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    build_coding_plugin_lifecycle as build_coding_plugin_lifecycle,
)
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    build_coding_plugin_management_application as build_coding_plugin_management_application,
)
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    package_revision_ref as package_revision_ref,
)
from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
    _CODING_PLUGIN_RUNTIME_BOOT_ID as _CODING_PLUGIN_RUNTIME_BOOT_ID,
)
from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
    _MANAGEMENT_STARTUP as _MANAGEMENT_STARTUP,
)
from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
    _MEMBERSHIP_POLICY as _MEMBERSHIP_POLICY,
)
from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
    _SETTLED_HOST_POLICY as _SETTLED_HOST_POLICY,
)
from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
    CodingOwnerGenerationEvidenceEventV1 as CodingOwnerGenerationEvidenceEventV1,
)
from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
    CodingOwnerGenerationEvidenceLedger as CodingOwnerGenerationEvidenceLedger,
)
from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
    CodingOwnerGenerationFamilyEvidence as CodingOwnerGenerationFamilyEvidence,
)
from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
    _ProcessSessionOwnerLease as _ProcessSessionOwnerLease,
)

__all__ = [
    "build_coding_plugin_management_application",
    "CodingPluginLifecycle",
    "CodingPluginLifecycleError",
    "CodingPluginLifecycleStateLayout",
    "CodingPluginManagementChange",
    "CodingPluginSessionLease",
    "build_coding_plugin_lifecycle",
    "package_revision_ref",
    "project_coding_plugin_enablement_compatibility",
    "resolve_coding_plugin_lifecycle_state_layout",
    "resolve_ephemeral_coding_plugin_lifecycle_state_layout",
]
