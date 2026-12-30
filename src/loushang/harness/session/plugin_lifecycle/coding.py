"""Public Coding Plugin Session lifecycle and restart-policy contracts."""

from __future__ import annotations

from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    CodingCapabilityPluginCleanupCustodian,
    CodingPluginLifecycle,
    CodingPluginManagementChange,
    CodingPluginSessionLease,
    bind_coding_managed_plugin_startup,
    coding_capability_plugin_failure_custodian,
)
from loushang.harness.session.plugin_lifecycle._coding_startup import (
    coding_interactive_admission as coding_interactive_admission,
)
from loushang.harness.session.plugin_lifecycle._coding_startup import (
    coding_managed_private_root as coding_managed_private_root,
)
from loushang.harness.session.plugin_lifecycle._coding_startup import (
    coding_persistent_capability_root as coding_persistent_capability_root,
)
from loushang.harness.session.plugin_lifecycle._coding_startup import (
    reconcile_coding_startup_compatibility as reconcile_coding_startup_compatibility,
)
from loushang.harness.session.plugin_lifecycle._continuity_installed_plugins import (
    ConfiguredContinuityStartup,
    InstalledContinuityApprovalPolicy,
)
from loushang.harness.session.plugin_lifecycle._session_lease import (
    SessionPluginRestartPolicy,
)

__all__ = [
    "CodingCapabilityPluginCleanupCustodian",
    "CodingPluginLifecycle",
    "CodingPluginManagementChange",
    "CodingPluginSessionLease",
    "ConfiguredContinuityStartup",
    "InstalledContinuityApprovalPolicy",
    "SessionPluginRestartPolicy",
    "bind_coding_managed_plugin_startup",
    "coding_capability_plugin_failure_custodian",
]
