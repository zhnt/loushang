"""Shared AppHost preparation for foreground and continuity applications."""

from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from typing import TYPE_CHECKING, Generic, Protocol, TypeVar

from loushang.appservice import HostedSessionResolverV1
from loushang.appservice.discovery_ports import (
    HostedSessionDiscoveryBindingV1,
    HostedSessionDiscoveryPortV1,
    HostedSessionDiscoveryScopeV1,
    require_admitted_scopes,
    require_discovery_context,
)
from loushang.appservice.execution_service import HostedExecutionServiceBindingV1
from loushang.appservice.managed_mux import ManagedMuxServiceBindingV1
from loushang.appservice.ports import HostedWorkspacePort
from loushang.foundation._owned_tasks import _join_failure_first

from .._ownership import (
    _construct_product_apphost,
    _require_async_method,
    _require_product_admission_ports,
    _require_session_catalog_methods,
)
from ..application import (
    HostedApplicationActivationV1,
    HostedApplicationProductOwnerV1,
    HostedApplicationRequestV1,
    HostedApplicationRuntimeV1,
    create_hosted_application_runtime,
)
from ..catalog import _InstalledAdmissionSource
from ..contracts import (
    _OPAQUE_TOKEN,
    _STABLE_ID,
    AdmissionGenerationSourceV1,
    AdmissionIdentityV1,
    AppHostAdmissionSubjectKind,
    AppHostCatalogInputV1,
    AppHostShutdownBudgetV1,
    ProductCandidateValidatorV1,
    ProductFactoryV1,
    ProductRegistrationV1,
    ProfileFactoryV1,
    ProfileRegistrationV1,
    SessionIdentityCatalogPortV1,
)
from ..runtime import AppHostRuntimeV1

if TYPE_CHECKING:
    from ._canonical_transcript_catalog import CanonicalTranscriptScope


class _ForegroundCatalogScopes(Protocol):
    @property
    def scopes(self) -> Sequence[CanonicalTranscriptScope]: ...


class _InstalledForegroundCatalog(
    _ForegroundCatalogScopes, SessionIdentityCatalogPortV1, HostedSessionDiscoveryPortV1, Protocol
):
    pass


_InstalledRequestT = TypeVar("_InstalledRequestT", bound="_ForegroundApplicationInput")
_ExecutionFactory = Callable[[str], HostedExecutionServiceBindingV1]


def _foreground_discovery_scopes(
    product_id: str, catalog: _ForegroundCatalogScopes,
) -> tuple[HostedSessionDiscoveryScopeV1, ...]:
    return tuple(
        HostedSessionDiscoveryScopeV1(product_id, item.scope, item.fingerprint)
        for item in catalog.scopes
    )


class _LoadableForegroundWorkspaceCatalog(Protocol):
    async def load(self) -> None: ...


_WorkspaceCatalogT = TypeVar("_WorkspaceCatalogT", bound=_LoadableForegroundWorkspaceCatalog)


@dataclass(frozen=True, slots=True)
class _ManagedForegroundCatalogPolicy(Generic[_WorkspaceCatalogT]):
    product_id: str
    profile_id: str
    canonical_type: Callable[[], type[_ForegroundCatalogScopes]]
    workspace_type: Callable[[], type[_WorkspaceCatalogT]]

    def require_selection(
        self, enabled: bool, sessions: object, profile_id: str,
        scopes: tuple[HostedSessionDiscoveryScopeV1, ...] | None,
    ) -> None:
        if type(enabled) is not bool or (profile_id == self.profile_id) != enabled:
            raise ValueError("invalid managed selection activation")
        if not enabled:
            return
        canonical_type = self.canonical_type()
        if self.workspace_catalog(sessions) is not None:
            if scopes is None:
                raise ValueError("workspace selection requires explicit scopes")
            return
        if type(sessions) is not canonical_type or scopes != _foreground_discovery_scopes(
            self.product_id, sessions,
        ):
            raise ValueError("managed selection requires the exact owned canonical catalog and scopes")

    def workspace_catalog(self, sessions: object) -> _WorkspaceCatalogT | None:
        workspace_type = self.workspace_type()
        return sessions if type(sessions) is workspace_type else None

    async def load(self, sessions: object) -> None:
        catalog = self.workspace_catalog(sessions)
        if catalog is not None:
            await catalog.load()


def _prepare_installed_foreground_request(
    *, product_id: str, profile_id: str, generation_id: str, application_id: str,
    compatibility_id: str, catalog: _InstalledForegroundCatalog,
    session_discovery: bool, workspaces: HostedWorkspacePort | None,
    session_owner: HostedApplicationProductOwnerV1 | None,
    installed_version: Callable[[], str],
    make_candidate_validator: Callable[[], ProductCandidateValidatorV1],
    make_session_factory: Callable[[], object],
    load_default_execution: Callable[[], _ExecutionFactory],
    execution_factory: _ExecutionFactory | None,
    make_shutdown_budget: Callable[[], AppHostShutdownBudgetV1],
    make_request: Callable[..., _InstalledRequestT],
) -> _InstalledRequestT:
    """Bind installed Product identities and optional capabilities before activation."""
    def current_scopes() -> tuple[HostedSessionDiscoveryScopeV1, ...]:
        return _foreground_discovery_scopes(product_id, catalog)

    admitted_scopes = current_scopes()
    discovery = None if not session_discovery else HostedSessionDiscoveryBindingV1(
        generation_id, admitted_scopes, catalog,
        scope_provider=current_scopes if workspaces is not None else None,
        product_id=product_id,
    )
    product_version = sha256(installed_version().encode()).hexdigest()
    default_execution = load_default_execution()
    execution = default_execution(application_id) if execution_factory is None else None
    return make_request(
        activation=HostedApplicationActivationV1(),
        generation_id=generation_id,
        product_version=product_version,
        compatibility_id=compatibility_id,
        product_admission_source=_InstalledAdmissionSource(
            AdmissionIdentityV1(generation_id, AppHostAdmissionSubjectKind.PRODUCT, product_id)
        ),
        profile_admission_source=_InstalledAdmissionSource(
            AdmissionIdentityV1(generation_id, AppHostAdmissionSubjectKind.PROFILE, profile_id)
        ),
        candidate_validator=make_candidate_validator(),
        sessions=catalog,
        workspaces=workspaces,
        discovery=discovery,
        admitted_scopes=admitted_scopes,
        session_factory=make_session_factory(),
        execution=execution if execution_factory is None else execution_factory(application_id),
        shutdown_budget=make_shutdown_budget(),
        session_owner=session_owner,
        profile_id=profile_id,
    )


class _ForegroundApplicationInput:
    """AppHost input shared by Product-specific foreground requests."""

    __slots__ = ()

    activation: HostedApplicationActivationV1
    generation_id: str
    product_version: str
    compatibility_id: str
    profile_id: str
    profile_version: str
    product_admission_source: AdmissionGenerationSourceV1
    profile_admission_source: AdmissionGenerationSourceV1
    candidate_validator: ProductCandidateValidatorV1
    sessions: SessionIdentityCatalogPortV1
    session_factory: object
    session_owner: HostedApplicationProductOwnerV1 | None
    shutdown_budget: AppHostShutdownBudgetV1
    phase_timeout_seconds: float
    service_close_timeout_seconds: float
    operation_id_factory: Callable[[], str]
    service_id_factory: Callable[[], str] | None
    admitted_scopes: tuple[HostedSessionDiscoveryScopeV1, ...] | None
    discovery: HostedSessionDiscoveryBindingV1 | None
    execution: HostedExecutionServiceBindingV1 | None
    managed_mux: ManagedMuxServiceBindingV1 | None
    workspaces: HostedWorkspacePort | None

    def _require_scoped_work_configuration(
        self, *, method: object, method_type: type[object],
        goal: object, goal_type: type[object],
    ) -> None:
        execution = self.execution
        if method is not None and (
            type(method) is not method_type or execution is None or execution.select_work_port is None
        ):
            raise ValueError("hosted Method requires its explicit execution capability")
        if method is None and execution is not None and execution.select_work_port is not None:
            raise ValueError("Work capability requires a fixed hosted Method")
        if goal is not None and (
            type(goal) is not goal_type or method is not None
            or execution is None or execution.select_goal_port is None
        ):
            raise ValueError("hosted Goal requires its exclusive execution capability")
        if goal is None and execution is not None and execution.select_goal_port is not None:
            raise ValueError("Goal capability requires fixed hosted Goal configuration")

    def _require_foreground_application_input(
        self,
        *,
        product_id: str,
        product_label: str,
    ) -> None:
        label = f"{product_label} hosted application"
        if self.session_owner is not None:
            _require_async_method(self.session_owner, "close", label=label)
            fence = inspect.getattr_static(type(self.session_owner), "fence", None)
            if not callable(fence) or inspect.iscoroutinefunction(fence):
                raise TypeError(f"invalid {product_label} Session owner fence")
        require_discovery_context(self.discovery, product_id, self.generation_id)
        if (
            self.execution is not None
            and type(self.execution) is not HostedExecutionServiceBindingV1
        ):
            raise TypeError(f"invalid {product_label} execution activation")
        require_admitted_scopes(self.admitted_scopes, product_id)
        if self.discovery is not None and self.discovery.scopes != self.admitted_scopes:
            raise ValueError("discovery and resolver scopes must agree")
        if type(self.activation) is not HostedApplicationActivationV1:
            raise TypeError(f"{label} requires explicit activation")
        for name, value in (
            ("generation_id", self.generation_id),
            ("product_version", self.product_version),
            ("compatibility_id", self.compatibility_id),
            ("profile_version", self.profile_version),
        ):
            if not isinstance(value, str) or _OPAQUE_TOKEN.fullmatch(value) is None:
                raise ValueError(f"{label} {name} is invalid")
        if _STABLE_ID.fullmatch(self.profile_id) is None:
            raise ValueError(f"{label} profile_id is invalid")
        _require_product_admission_ports(
            (self.product_admission_source, self.profile_admission_source),
            self.candidate_validator,
            label=label,
        )
        _require_session_catalog_methods(self.sessions, label=label)
        _require_async_method(self.session_factory, "create_session", label=label)
        if type(self.shutdown_budget) is not AppHostShutdownBudgetV1:
            raise TypeError(f"{label} shutdown budget is invalid")
        if not callable(self.operation_id_factory) or (
            self.service_id_factory is not None
            and not callable(self.service_id_factory)
        ):
            raise TypeError(f"{label} ID factory is invalid")

    def _foreground_application_catalog(
        self,
        *,
        product_id: str,
        product_factory: ProductFactoryV1,
        make_profile: Callable[[str], ProfileFactoryV1],
    ) -> AppHostCatalogInputV1:
        product = ProductRegistrationV1.for_generation(
            generation_id=self.generation_id,
            product_id=product_id,
            product_version=self.product_version,
            compatibility_id=self.compatibility_id,
            supported_profile_ids=(self.profile_id,),
            factory=product_factory,
            candidate_validator=self.candidate_validator,
            admission_source=self.product_admission_source,
        )
        profile = ProfileRegistrationV1.for_generation(
            generation_id=self.generation_id,
            profile_id=self.profile_id,
            profile_version=self.profile_version,
            factory=make_profile(self.profile_id),
            admission_source=self.profile_admission_source,
        )
        return AppHostCatalogInputV1(
            generation_id=self.generation_id,
            products=(product,),
            profiles=(profile,),
        )

    def _foreground_application_request(
        self,
        *,
        product_id: str,
        runtime: AppHostRuntimeV1,
        resolver: HostedSessionResolverV1,
        product_owner: HostedApplicationProductOwnerV1,
    ) -> HostedApplicationRequestV1:
        return HostedApplicationRequestV1(
            activation=self.activation,
            product_id=product_id,
            generation_id=self.generation_id,
            apphost=runtime,
            resolver=resolver,
            product_owner=product_owner,
            shutdown_budget=self.shutdown_budget,
            phase_timeout_seconds=self.phase_timeout_seconds,
            service_close_timeout_seconds=self.service_close_timeout_seconds,
            service_id_factory=self.service_id_factory,
            discovery=self.discovery,
            execution=self.execution,
            managed_mux=self.managed_mux,
            workspaces=self.workspaces,
        )


class _ForegroundProductOwner(ProductFactoryV1, HostedApplicationProductOwnerV1, Protocol):
    """Admitted Product factory with its original construction cleanup port."""


@dataclass(frozen=True, slots=True)
class _ForegroundApplicationBinding(Generic[_InstalledRequestT]):
    """Bind the same Product admissions and resolver for both startup routes."""

    product_id: str
    product_label: str
    load_sessions: Callable[[SessionIdentityCatalogPortV1], Awaitable[None]]
    make_product_factory: Callable[[_InstalledRequestT], _ForegroundProductOwner]
    make_profile: Callable[[str], ProfileFactoryV1]
    make_resolver: Callable[
        [_InstalledRequestT, AppHostRuntimeV1, bool], HostedSessionResolverV1
    ]
    cleanup_failure: str

    def catalog_input(
        self, request: _InstalledRequestT, product_factory: _ForegroundProductOwner,
    ) -> AppHostCatalogInputV1:
        return request._foreground_application_catalog(
            product_id=self.product_id,
            product_factory=product_factory,
            make_profile=self.make_profile,
        )

    def application_request(
        self, request: _InstalledRequestT, product_factory: _ForegroundProductOwner,
        runtime: AppHostRuntimeV1, *, foreground_work: bool,
    ) -> HostedApplicationRequestV1:
        return request._foreground_application_request(
            product_id=self.product_id,
            runtime=runtime,
            resolver=self.make_resolver(request, runtime, foreground_work),
            product_owner=product_factory,
        )

    async def open(self, request: _InstalledRequestT) -> HostedApplicationRuntimeV1:
        if request.managed_mux is not None:
            raise ValueError(f"managed Mux requires {self.product_label} application continuity")
        await self.load_sessions(request.sessions)
        product_factory = self.make_product_factory(request)

        def bind(runtime: AppHostRuntimeV1) -> HostedApplicationRuntimeV1:
            return create_hosted_application_runtime(
                self.application_request(request, product_factory, runtime, foreground_work=True)
            )

        return await _construct_product_apphost(
            partial(self.catalog_input, request, product_factory),
            request.sessions,
            product_factory,
            bind,
            cleanup_failure=RuntimeError(self.cleanup_failure),
            join_owned=_join_failure_first,
        )


async def _open_scoped_foreground_application(
    open_foreground: Callable[[], Awaitable[HostedApplicationRuntimeV1]],
    prepare_session_roots: Callable[[], None],
) -> HostedApplicationRuntimeV1:
    """Publish the original application only after its scoped clients are ready."""
    application = await open_foreground()
    await application._publish_client_scopes(prepare_session_roots)
    return application
