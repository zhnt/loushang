"""Prepare the managed plugin lease, materializer and eager or deferred owners."""

from __future__ import annotations

import secrets
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, Generic, Protocol, TypeVar, Unpack

from loushang.harness.resources.packages.catalog_diagnostics import (
    record_package_lockfile_diagnostics,
)
from loushang.harness.session._cleanup import ExplicitTemporaryDirectory
from loushang.harness.session._startup.inputs import (
    _CatalogPolicyT,
    _CatalogTranscriptT,
    _Cleanup,
    _LayoutT,
    _ManagedRequestFactory,
    _MaterializerContra,
    _MaterializerT,
    _ResolvePersistentPluginLayout,
    _StartupCompositionT,
    resolve_session_plugin_lifecycle_layout,
)
from loushang.harness.session.composition_evidence import _CompositionSetPlanRecord
from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
    share_startup_cleanup,
)

if TYPE_CHECKING:
    from loushang.foundation.host_environment import HostEnvironment
    from loushang.harness.session._product_composition._constants import (
        _BasePluginStartupOptions,
    )
    from loushang.harness.session._product_composition.plan_seed import (
        ProductPluginPlanSeed,
    )
    from loushang.harness.session._startup.workspace import CatalogWorkspaceStartup


class _ManagedStartupLifecycle(Protocol):
    def release_owned_process_startup_lease(self) -> None: ...


_LifecycleT = TypeVar("_LifecycleT", bound=_ManagedStartupLifecycle)
_StartupCompositionContra = TypeVar(
    "_StartupCompositionContra", bound=_CompositionSetPlanRecord[Any, Any], contravariant=True,
)
_PrimaryT = TypeVar("_PrimaryT")
_PrimaryCo = TypeVar("_PrimaryCo", covariant=True)
_LifecycleContra = TypeVar("_LifecycleContra", bound=_ManagedStartupLifecycle, contravariant=True)
_SESSION_MANAGER_PLUGIN_OWNER_LOCK = threading.Lock()
_ManagedRequestT = TypeVar("_ManagedRequestT")
_ManagedConfigT = TypeVar("_ManagedConfigT")
_ManagedPreparationT = TypeVar("_ManagedPreparationT")


@dataclass(frozen=True, slots=True)
class ManagedPluginStartup(
    Generic[_LifecycleT, _MaterializerT, _PrimaryT, _ManagedRequestT,
            _ManagedConfigT, _ManagedPreparationT],
):
    """Retain the admitted Plugin owners for eager and deferred preparation."""

    lifecycle: _LifecycleT
    materializer: _MaterializerT
    primary: _PrimaryT | None
    eager_cleanup: _Cleanup | None
    deferred_cleanup: _Cleanup | None
    _compile: Callable[..., _ManagedPreparationT]
    _deferred_request: Callable[[frozenset[str]], _ManagedRequestT]
    _read_session_owner_id: Callable[[], str]

    def _prepare(
        self,
        request: _ManagedRequestT,
        configurations: Mapping[str, _ManagedConfigT],
        state_root: Path,
        state_cleanup: _Cleanup | None,
        management_cleanup: _Cleanup | None,
        *,
        base: _PrimaryT | None = None,
        plan_seed: ProductPluginPlanSeed | None = None,
        private_cleanup: _Cleanup | None = None,
    ) -> _ManagedPreparationT:
        return self._compile(
            request, configurations=configurations,
            materializer=self.materializer, lifecycle=self.lifecycle,
            session_owner_id=self._read_session_owner_id(),
            management_state_cleanup=management_cleanup, state_root=state_root,
            base=base, plan_seed=plan_seed, state_cleanup=state_cleanup,
            private_state_cleanup=private_cleanup,
        )

    def prepare_eager(
        self,
        request: _ManagedRequestT,
        configurations: Mapping[str, _ManagedConfigT],
        state_root: Path,
        plan_seed: ProductPluginPlanSeed | None,
        state_cleanup: _Cleanup | None,
        private_cleanup: _Cleanup | None,
    ) -> _ManagedPreparationT:
        return self._prepare(
            request, configurations, state_root, state_cleanup, self.eager_cleanup,
            base=self.primary, plan_seed=plan_seed, private_cleanup=private_cleanup,
        )

    def prepare_deferred(
        self,
        configurations: Mapping[str, _ManagedConfigT],
        state_root: Path,
        state_cleanup: _Cleanup | None,
    ) -> _ManagedPreparationT:
        request = self._deferred_request(frozenset(configurations))
        return self._prepare(
            request, configurations, state_root, state_cleanup, self.deferred_cleanup,
        )


def session_plugin_owner_id(
    session_manager: object, *, attribute: str, invalid: str
) -> str:
    """Keep one process-local managed-plugin owner across Session startup phases."""
    with _SESSION_MANAGER_PLUGIN_OWNER_LOCK:
        owner_id = getattr(session_manager, attribute, None)
        if owner_id is None:
            owner_id = f"session-manager:{secrets.token_hex(16)}"
            setattr(session_manager, attribute, owner_id)
        if not isinstance(owner_id, str) or not owner_id:
            raise RuntimeError(invalid)
        return owner_id


class ManagedPrimaryPreparation(
    Protocol[_StartupCompositionContra, _LifecycleContra, _MaterializerContra, _PrimaryCo],
):
    def __call__(
        self, composition: _StartupCompositionContra, /, *, lifecycle: _LifecycleContra, package_materializer: _MaterializerContra,
        session_id: str, host_environment: HostEnvironment,
        state_cleanup: _Cleanup | None, session_owner_id: str, legacy_disabled: bool,
        **contributions: Unpack[_BasePluginStartupOptions],
    ) -> _PrimaryCo | None: ...


def prepare_managed_plugin_startup(
    startup: CatalogWorkspaceStartup[_CatalogPolicyT, _MaterializerT, object, _CatalogTranscriptT, _StartupCompositionT, Any],
    clock: Callable[[], int],
    *,
    resolve_persistent_layout: _ResolvePersistentPluginLayout[_LayoutT],
    resolve_ephemeral_layout: Callable[..., _LayoutT],
    build_lifecycle: Callable[[_LayoutT], _LifecycleT],
    read_materializer_type: Callable[[], type[_MaterializerT]],
    ephemeral_prefix: str,
    primary_plugin_id: str,
    independent_providers: frozenset[str] = frozenset(),
    prepare_primary: ManagedPrimaryPreparation[_StartupCompositionT, _LifecycleT, _MaterializerT, _PrimaryT],
    session_owner_attribute: str,
    invalid_session_owner: str,
    authority_mismatch: Callable[[], Exception],
    read_failure_code: Callable[[BaseException], str | None],
    failure_check: str,
    compile_capability: Callable[..., _ManagedPreparationT],
    make_deferred_request: _ManagedRequestFactory[_ManagedRequestT],
) -> ManagedPluginStartup[
    _LifecycleT, _MaterializerT, _PrimaryT, _ManagedRequestT,
    _ManagedConfigT, _ManagedPreparationT,
] | None:
    """Hand off the original startup lease and temporary root, or recover both."""
    session_manager, services = startup.session_manager, startup.services
    package_startup = startup.packages
    capability_startup = startup.capabilities
    primary_selected = primary_plugin_id in package_startup.requested_plugins
    if (
        package_startup.factory is not None
        or package_startup.supplied_catalog is not None
        or (not primary_selected and not capability_startup.enabled)
    ):
        return None
    read_session_owner_id = partial(
        session_plugin_owner_id, session_manager,
        attribute=session_owner_attribute, invalid=invalid_session_owner,
    )
    package_materializer = package_startup.supplied_materializer
    resolved_package_materializer = startup.materializer
    session_id = startup.session_id
    session_persistent = session_manager.persist
    diagnostics_service = services.diagnostics_service
    # Configured settings retain durable Desired State even with a temporary transcript.
    use_ephemeral = not session_persistent and services.settings_manager.global_base_dir is None
    record_diagnostics = partial(
        record_package_lockfile_diagnostics,
        diagnostics_service=diagnostics_service,
        session_id=session_id,
    )
    # Recovery can reject a corrupt binding lock before standard configuration.
    recorded_diagnostics = (
        resolved_package_materializer.get_lockfile_diagnostics()
        if resolved_package_materializer is not None else []
    )
    record_diagnostics(recorded_diagnostics)
    ephemeral = ExplicitTemporaryDirectory(prefix=ephemeral_prefix) if use_ephemeral else None
    lifecycle = None
    materializer = None
    primary_cleanup = eager_cleanup = deferred_cleanup = None
    try:
        cwd = session_manager.get_cwd()
        if ephemeral is None:
            layout = resolve_session_plugin_lifecycle_layout(
                session_manager, resolve=resolve_persistent_layout,
            )
        else:
            layout = resolve_ephemeral_layout(ephemeral.name, cwd=cwd)
        if (
            ephemeral is None
            and package_materializer is not None
            and not layout.matches_package_materializer(package_materializer)
        ):
            raise authority_mismatch()
        lifecycle = build_lifecycle(layout)
        materializer = package_materializer or layout.open_package_materializer(read_materializer_type())
        if materializer is not resolved_package_materializer:
            recorded_diagnostics = materializer.get_lockfile_diagnostics()
            record_diagnostics(recorded_diagnostics)
        if ephemeral is not None:
            primary_cleanup, eager_cleanup, deferred_cleanup = share_startup_cleanup(
                lifecycle.release_owned_process_startup_lease,
                ephemeral.cleanup,
                primary=primary_selected,
                eager=bool(capability_startup.eager),
                deferred=bool(capability_startup.deferred),
            )
        primary = (
            prepare_primary(
                startup.composition,
                lifecycle=lifecycle, package_materializer=materializer,
                session_id=session_id, host_environment=startup.host,
                state_cleanup=primary_cleanup, session_owner_id=read_session_owner_id(),
                legacy_disabled=primary_plugin_id in package_startup.legacy_disabled,
                **startup.base_contributions,
            )
            if primary_selected
            else None
        )
    except BaseException as error:
        code = read_failure_code(error)
        if code is not None:
            services.diagnostics_service.capture_failure(
                code=code, error=str(error), phase="startup", source="bootstrap",
                session_id=session_id, details={"check": failure_check, "ok": False},
            )
        if materializer is not None:
            record_diagnostics(
                [
                    diagnostic
                    for diagnostic in materializer.get_lockfile_diagnostics()
                    if diagnostic not in recorded_diagnostics
                ]
            )
        for cleanup in (primary_cleanup, eager_cleanup, deferred_cleanup):
            if cleanup is not None:
                cleanup()
        if lifecycle is not None:
            lifecycle.release_owned_process_startup_lease()
        if eager_cleanup is None and primary_cleanup is None and ephemeral is not None:
            ephemeral.cleanup()
        raise
    eligible = (
        package_startup.optional_providers & independent_providers
        & frozenset(capability_startup.eager) - frozenset(capability_startup.deferred)
    )
    if primary is not None and eligible:
        from loushang.harness.plugin_management.assembly import _OptionalRevisions

        def warn_missing(plugin_id: str) -> None:
            diagnostics_service.capture_failure(
                code="plugin_optional_revision_missing",
                error="Optional plugin revision directory missing",
                phase="startup", source="bootstrap", level="warning",
                session_id=session_id, details={"plugin_id": plugin_id},
            )

        compile_capability = partial(
            compile_capability, optional_revisions=_OptionalRevisions(eligible, warn_missing)
        )
    return ManagedPluginStartup(
        lifecycle, materializer, primary, eager_cleanup, deferred_cleanup,
        partial(
            compile_capability, session_id=session_id, clock=clock,
            legacy_disabled_plugin_ids=package_startup.legacy_disabled,
        ),
        lambda plugin_ids: make_deferred_request(clock=clock, plugin_ids=plugin_ids),
        read_session_owner_id,
    )
