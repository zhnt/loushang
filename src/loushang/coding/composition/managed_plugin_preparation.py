"""Prepare the selected Coding plugin owners over the existing Session custody."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from functools import partial

from loushang.coding.composition.base_plugin import (
    CodingBasePluginAssembly,
    CodingBasePluginAssemblyError,
)
from loushang.coding.composition.capability_plugins import (
    CodingCapabilityPluginCompositionPreparation,
    CodingCapabilityPluginCompositionRequest,
    create_coding_capability_plugin_composition_request,
    prepare_coding_capability_plugin_composition,
)
from loushang.coding.composition.capability_specs import CodingCapabilityPluginConfig
from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycle,
    CodingPluginLifecycleStateLayout,
    build_coding_plugin_lifecycle,
    resolve_coding_plugin_lifecycle_state_layout,
    resolve_ephemeral_coding_plugin_lifecycle_state_layout,
)
from loushang.coding.resources.runtime import CodingPackageMaterializer
from loushang.coding.session.manager import SessionManager
from loushang.harness.session.bootstrap_construction import (
    _SESSION_MANAGER_PLUGIN_OWNER_LOCK as _SESSION_MANAGER_PLUGIN_OWNER_LOCK,
)
from loushang.harness.session.bootstrap_construction import (
    ManagedCapabilityStartupState,
    ManagedPluginStartup,
    prepare_managed_plugin_startup,
    session_plugin_owner_id,
)
from loushang.harness.session.bootstrap_services import BootstrapServices

_MANAGED_PACKAGE_AUTHORITY_MISMATCH = (
    "Durable Coding base package storage must use the canonical workspace authority",
    "coding_base_package_authority_mismatch",
)
_MANAGED_PACKAGE_REPLAY_CHECK = "coding_base_exact_replay"

_SESSION_MANAGER_PLUGIN_OWNER_ATTRIBUTE = "_loushang_coding_plugin_owner_id"

_Cleanup = Callable[[], None]
_PreparePrimary = Callable[
    ["CodingPluginLifecycle", "CodingPackageMaterializer", _Cleanup | None],
    "CodingBasePluginAssembly | None",
]


ManagedPluginPreparation = ManagedPluginStartup[
    CodingPluginLifecycle, CodingPackageMaterializer, CodingBasePluginAssembly,
    CodingCapabilityPluginCompositionRequest, CodingCapabilityPluginConfig,
    CodingCapabilityPluginCompositionPreparation,
]


def session_plugin_lifecycle_layout(session_manager: SessionManager) -> CodingPluginLifecycleStateLayout:
    return resolve_coding_plugin_lifecycle_state_layout(
        session_manager.package_product_workspace(),
        historical_origin=session_manager.legacy_plugin_workspace(),
    )


def prepare_managed_plugins(
    *,
    session_manager: SessionManager,
    services: BootstrapServices,
    session_id: str,
    package_materializer: CodingPackageMaterializer | None,
    resolved_package_materializer: CodingPackageMaterializer | None,
    ephemeral_prefix: str,
    prepare_primary: _PreparePrimary | None,
    needs_eager: bool,
    needs_deferred: bool,
    clock: Callable[[], int],
    legacy_disabled_plugin_ids: frozenset[str],
) -> ManagedPluginPreparation:
    def resolve_layout(ephemeral: str | None) -> CodingPluginLifecycleStateLayout:
        cwd = session_manager.get_cwd()
        if ephemeral is None:
            return session_plugin_lifecycle_layout(session_manager)
        return resolve_ephemeral_coding_plugin_lifecycle_state_layout(ephemeral, cwd=cwd)

    def record_failure(error: BaseException) -> None:
        if isinstance(error, CodingBasePluginAssemblyError):
            services.diagnostics_service.capture_failure(
                code=error.code,
                error=str(error),
                phase="startup",
                source="bootstrap",
                session_id=session_id,
                details={"check": _MANAGED_PACKAGE_REPLAY_CHECK, "ok": False},
            )

    def prepare_capability(
        lifecycle: CodingPluginLifecycle,
        materializer: CodingPackageMaterializer,
        request: CodingCapabilityPluginCompositionRequest,
        configurations: Mapping[str, CodingCapabilityPluginConfig],
        state: ManagedCapabilityStartupState[CodingBasePluginAssembly],
    ) -> CodingCapabilityPluginCompositionPreparation:
        return prepare_coding_capability_plugin_composition(
            request,
            session_id=session_id,
            configurations=configurations,
            package_materializer=materializer,
            lifecycle=lifecycle,
            legacy_disabled_plugin_ids=legacy_disabled_plugin_ids,
            session_owner_id=_session_manager_plugin_owner_id(session_manager),
            management_state_cleanup=state.management_cleanup,
            state_root=state.state_root,
            clock=clock,
            coding_base_plugin_assembly=state.primary,
            coding_product_plan_seed=state.plan_seed,
            state_cleanup=state.state_cleanup,
            private_state_cleanup=state.private_cleanup,
        )

    message, code = _MANAGED_PACKAGE_AUTHORITY_MISMATCH
    return prepare_managed_plugin_startup(
        resolve_layout=resolve_layout,
        build_lifecycle=build_coding_plugin_lifecycle,
        materializer_type=CodingPackageMaterializer,
        package_materializer=package_materializer,
        resolved_package_materializer=resolved_package_materializer,
        ephemeral_prefix=ephemeral_prefix,
        session_persistent=session_manager.persist,
        has_configured_settings=lambda: services.settings_manager.global_base_dir is not None,
        prepare_primary=prepare_primary,
        needs_eager=needs_eager,
        needs_deferred=needs_deferred,
        diagnostics_service=services.diagnostics_service,
        session_id=session_id,
        authority_mismatch=partial(CodingBasePluginAssemblyError, message, code=code),
        record_failure=record_failure,
        prepare_capability=prepare_capability,
        make_deferred_request=lambda plugin_ids: create_coding_capability_plugin_composition_request(
            clock=clock, plugin_ids=plugin_ids,
        ),
    )


_session_manager_plugin_owner_id = partial(
    session_plugin_owner_id,
    attribute=_SESSION_MANAGER_PLUGIN_OWNER_ATTRIBUTE,
    invalid="Coding SessionManager Plugin owner id is invalid",
)
