"""Prepare the selected Coding plugin owners over the existing Session custody."""

from __future__ import annotations

from functools import partial

from loushang.coding.composition.base_plugin import (
    CodingBasePluginAssembly,
    CodingBasePluginAssemblyError,
)
from loushang.coding.composition.capability_plugins import (
    _MANAGED_CAPABILITY_COMPILER,
    CodingCapabilityPluginCompositionPreparation,
    CodingCapabilityPluginCompositionRequest,
    create_coding_capability_plugin_composition_request,
)
from loushang.coding.composition.capability_specs import CodingCapabilityPluginConfig
from loushang.coding.resources.runtime import CodingPackageMaterializer
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout,
    resolve_ephemeral_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.session.bootstrap_construction import (
    ManagedPluginStartup,
    prepare_managed_plugin_startup,
    resolve_session_plugin_lifecycle_layout,
)
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    CodingPluginLifecycle,
    build_coding_plugin_lifecycle,
)

_MANAGED_PACKAGE_AUTHORITY_MISMATCH = (
    "Durable Coding base package storage must use the canonical workspace authority",
    "coding_base_package_authority_mismatch",
)
_MANAGED_PACKAGE_REPLAY_CHECK = "coding_base_exact_replay"

_SESSION_MANAGER_PLUGIN_OWNER_ATTRIBUTE = "_loushang_coding_plugin_owner_id"

ManagedPluginPreparation = ManagedPluginStartup[
    CodingPluginLifecycle, CodingPackageMaterializer, CodingBasePluginAssembly,
    CodingCapabilityPluginCompositionRequest, CodingCapabilityPluginConfig,
    CodingCapabilityPluginCompositionPreparation,
]


session_plugin_lifecycle_layout = partial(
    resolve_session_plugin_lifecycle_layout,
    resolve=resolve_coding_plugin_lifecycle_state_layout,
)


prepare_managed_plugins = partial(
    prepare_managed_plugin_startup,
    resolve_persistent_layout=resolve_coding_plugin_lifecycle_state_layout,
    resolve_ephemeral_layout=resolve_ephemeral_coding_plugin_lifecycle_state_layout,
    build_lifecycle=build_coding_plugin_lifecycle,
    read_materializer_type=lambda: CodingPackageMaterializer,
    ephemeral_prefix="loushang-coding-plugin-",
    primary_plugin_id="coding.base",
    session_owner_attribute=_SESSION_MANAGER_PLUGIN_OWNER_ATTRIBUTE,
    invalid_session_owner="Coding SessionManager Plugin owner id is invalid",
    authority_mismatch=partial(
        CodingBasePluginAssemblyError,
        _MANAGED_PACKAGE_AUTHORITY_MISMATCH[0],
        code=_MANAGED_PACKAGE_AUTHORITY_MISMATCH[1],
    ),
    read_failure_code=lambda error: error.code if isinstance(error, CodingBasePluginAssemblyError) else None,
    failure_check=_MANAGED_PACKAGE_REPLAY_CHECK,
    compile_capability=lambda request, **inputs: _MANAGED_CAPABILITY_COMPILER(request, **inputs),
    make_deferred_request=create_coding_capability_plugin_composition_request,
)
