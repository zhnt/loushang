"""Shared AppHost preparation for foreground and continuity applications."""

from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field
from functools import partial
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from secrets import token_hex
from typing import TYPE_CHECKING, Any, Generic, Protocol, Self, TypeVar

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
from ._foreground_launch import (
    _ScopedForegroundLaunch,
    prepare_scoped_foreground_session_roots,
    validate_foreground_goal_roots,
)
from .session_control import (
    _bind_hosted_execution_profile as _bind_hosted_execution_profile,
)
from .session_control import (
    _ForegroundExecutionPublication,
    _HostedGoalSetup,
    _HostedScopedGoalConfig,
)

if TYPE_CHECKING:
    from loushang.agent.types import StreamFn
    from loushang.ai.model import Model, ModelSelection
    from loushang.harness.package_product.product_runtime import (
        PackageProductRuntimeFactoryPort,
    )
    from loushang.harness.policy import PolicyEvaluator
    from loushang.harness.tools.core import ToolDefinition
    from loushang.harness.workspace.exec.capture_lease import ExecCaptureFactory
    from loushang.harnesswork.integrations.planning import RepositoryGoalProfile
    from loushang.harnesswork.integrations.session_goal import (
        SessionGoalExecutionProfile,
    )

    from ..local_application import _ManagedApplicationLaunch
    from ._canonical_transcript_identity import CanonicalTranscriptScope


class _ForegroundCatalogScopes(Protocol):
    @property
    def scopes(self) -> Sequence[CanonicalTranscriptScope]: ...


class _InstalledForegroundCatalog(
    _ForegroundCatalogScopes, SessionIdentityCatalogPortV1, HostedSessionDiscoveryPortV1,
    HostedApplicationProductOwnerV1, Protocol,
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


class _LoadableForegroundWorkspaceCatalog(HostedWorkspacePort, Protocol):
    def runtime_workspace(self, scope: Any) -> object: ...

    async def load(self) -> None: ...

    @classmethod
    def _for_managed_application(
        cls, application_root: Path, session_root: Path, store_state_root: Path | None,
        *, model: Model | ModelSelection | None = None,
    ) -> Self: ...


_WorkspaceCatalogT = TypeVar("_WorkspaceCatalogT", bound=_LoadableForegroundWorkspaceCatalog)


@dataclass(frozen=True, slots=True)
class _ManagedForegroundCatalogPolicy(Generic[_WorkspaceCatalogT]):
    product_id: str
    profile_id: str
    canonical_type: Callable[[], type[_ForegroundCatalogScopes]]
    workspace_type: Callable[[], type[_WorkspaceCatalogT]]

    def prepare_launch_catalog(
        self, launch: _ManagedApplicationLaunch, *, launch_type: type[_ManagedApplicationLaunch],
        session_discovery: bool, managed_mux: ManagedMuxServiceBindingV1 | None,
        model: Model | ModelSelection | None,
    ) -> _WorkspaceCatalogT:
        """Validate the launch before preparing its original workspace catalog."""
        if type(launch) is not launch_type or type(session_discovery) is not bool:
            raise TypeError("invalid managed application launch")
        if managed_mux is not None and (
            type(managed_mux) is not ManagedMuxServiceBindingV1
            or managed_mux.application_id != launch.application_id
        ):
            raise ValueError("managed Mux binding does not match application")
        return self.workspace_type()._for_managed_application(
            launch.application_root, launch.session_root, launch.store_state_root, model=model,
        )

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


_CatalogScopeContra = TypeVar("_CatalogScopeContra", contravariant=True)
_LaunchScopeT = TypeVar("_LaunchScopeT", bound="CanonicalTranscriptScope")
_ForegroundCatalogCo = TypeVar("_ForegroundCatalogCo", covariant=True)


_GoalConfigurationT = TypeVar("_GoalConfigurationT", bound=_HostedScopedGoalConfig)
_GoalConfigurationContra = TypeVar(
    "_GoalConfigurationContra", bound=_HostedScopedGoalConfig, contravariant=True,
)


class _HostedGoalSetupFactory(Protocol[_GoalConfigurationContra]):
    def __call__(
        self, config: _GoalConfigurationContra, /, *, repository: RepositoryGoalProfile | None,
    ) -> _HostedGoalSetup: ...


class _ForegroundTranscriptCatalogFactory(Protocol[_CatalogScopeContra, _ForegroundCatalogCo]):
    def __call__(
        self, scopes: tuple[_CatalogScopeContra, ...], /, *, owned_transcripts: bool,
    ) -> _ForegroundCatalogCo: ...


@dataclass(frozen=True, slots=True)
class _InstalledForegroundPreparation(Generic[_WorkspaceCatalogT, _InstalledRequestT, _LaunchScopeT]):
    """Bind installed Product inputs to the original application and scope owners."""

    product_id: str
    compatibility_id: str
    workspace_catalog: Callable[[object], _WorkspaceCatalogT | None]
    distribution_name: str
    make_candidate_validator: Callable[[], ProductCandidateValidatorV1]
    load_session_factory: Callable[[], Callable[..., object]]
    load_services_factory: Callable[[], Callable[..., object]]
    load_default_execution: Callable[[], _ExecutionFactory]
    make_shutdown_budget: Callable[[], AppHostShutdownBudgetV1]
    make_request: Callable[..., _InstalledRequestT]
    scoped_profile_id: str
    catalog: _ForegroundTranscriptCatalogFactory[_LaunchScopeT, _InstalledForegroundCatalog]
    open_foreground: Callable[[_InstalledRequestT], Awaitable[HostedApplicationRuntimeV1]]
    scoped_launch_type: type[_ScopedForegroundLaunch[_LaunchScopeT]]

    def request(
        self,
        catalog: _InstalledForegroundCatalog,
        owned_transcripts: bool,
        generation: str,
        application_id: str,
        *,
        model: Model | ModelSelection | None,
        stream_fn: StreamFn | None,
        tools: list[ToolDefinition] | None,
        session_discovery: bool,
        profile_id: str,
        managed_selection: bool = False,
        managed_mux: ManagedMuxServiceBindingV1 | None = None,
        execution_factory: _ExecutionFactory | None = None,
        method: object | None = None,
        goal: object | None = None,
        session_tool_policy: PolicyEvaluator | None = None,
        session_active_tools: list[str] | None = None,
        session_allowed_tools: list[str] | None = None,
        session_system_prompt: str | None = None,
        output_capture_factory: ExecCaptureFactory | None = None,
        package_product_runtime_factory_for_session: Callable[..., PackageProductRuntimeFactoryPort] | None = None,
    ) -> _InstalledRequestT:
        """Bind installed Product identities and explicit capabilities before activation."""
        workspaces = self.workspace_catalog(catalog)

        def current_scopes() -> tuple[HostedSessionDiscoveryScopeV1, ...]:
            return _foreground_discovery_scopes(self.product_id, catalog)

        admitted_scopes = current_scopes()
        discovery = None if not session_discovery else HostedSessionDiscoveryBindingV1(
            generation, admitted_scopes, catalog,
            scope_provider=current_scopes if workspaces is not None else None,
            product_id=self.product_id,
        )
        product_version = sha256(version(self.distribution_name).encode()).hexdigest()
        default_execution = self.load_default_execution()
        execution = default_execution(application_id) if execution_factory is None else None
        return self.make_request(
            activation=HostedApplicationActivationV1(),
            generation_id=generation,
            product_version=product_version,
            compatibility_id=self.compatibility_id,
            product_admission_source=_InstalledAdmissionSource(
                AdmissionIdentityV1(generation, AppHostAdmissionSubjectKind.PRODUCT, self.product_id)
            ),
            profile_admission_source=_InstalledAdmissionSource(
                AdmissionIdentityV1(generation, AppHostAdmissionSubjectKind.PROFILE, profile_id)
            ),
            candidate_validator=self.make_candidate_validator(),
            sessions=catalog,
            workspaces=workspaces,
            discovery=discovery,
            admitted_scopes=admitted_scopes,
            session_factory=self.load_session_factory()(
                services_factory=self.load_services_factory(),
                workspace_environment=workspaces.runtime_workspace if workspaces is not None else None,
                model=model,
                stream_fn=stream_fn,
                tools=tools,
                session_tool_policy=session_tool_policy,
                session_active_tools=session_active_tools,
                session_allowed_tools=session_allowed_tools,
                session_system_prompt=session_system_prompt,
                output_capture_factory=output_capture_factory,
                package_product_runtime_factory_for_session=package_product_runtime_factory_for_session,
            ),
            execution=execution if execution_factory is None else execution_factory(application_id),
            shutdown_budget=self.make_shutdown_budget(),
            session_owner=catalog if owned_transcripts else None,
            profile_id=profile_id,
            method=method,
            goal=goal,
            managed_selection=managed_selection,
            managed_mux=managed_mux,
        )

    async def open_scoped_method(
        self,
        launch: _ScopedForegroundLaunch[_LaunchScopeT],
        method: object,
        *,
        method_type: type[object],
        execution: _ExecutionFactory,
        model: Model | ModelSelection | None = None,
        stream_fn: StreamFn | None = None,
        tools: list[ToolDefinition] | None = None,
    ) -> HostedApplicationRuntimeV1:
        """Admit the fixed Method and publish its application on the original owner."""
        if type(launch) is not self.scoped_launch_type or type(method) is not method_type:
            raise TypeError("explicit launch and fixed Method are required")
        return await self.open_scoped(
            launch, method=method, execution=execution,
            model=model, stream_fn=stream_fn, tools=tools,
        )

    async def open_scoped_goal(
        self,
        launch: _ScopedForegroundLaunch[_LaunchScopeT],
        *,
        config: _GoalConfigurationT,
        config_type: type[_GoalConfigurationT],
        prepare_repository: Callable[[_GoalConfigurationT, _ScopedForegroundLaunch[_LaunchScopeT]], RepositoryGoalProfile] | None = None,
        invalid_request: str,
        prepare: _HostedGoalSetupFactory[_GoalConfigurationT],
        execution: _ExecutionFactory,
        model: Model | ModelSelection | None,
        execution_profile: SessionGoalExecutionProfile,
        default_system_prompt: str,
    ) -> HostedApplicationRuntimeV1:
        """Admit the Goal's roots before preparing it or opening the application."""
        if type(launch) is not self.scoped_launch_type or type(config) is not config_type:
            raise TypeError(invalid_request)
        validate_foreground_goal_roots(config.workspace, config.data_root, launch)
        repository = prepare_repository(config, launch) if prepare_repository is not None else None
        setup = prepare(config, repository=repository)
        return await self.open_scoped(
            launch, goal=setup, execution=execution, model=model,
            stream_fn=setup.allowance.stream, tool_policy=setup.policy,
            active_tools=list(execution_profile.file_tools),
            allowed_tools=[*execution_profile.file_tools, execution_profile.command_tool],
            system_prompt=(
                setup.repository.system_prompt if setup.repository is not None else default_system_prompt
            ),
        )

    async def open_scoped(
        self,
        launch: _ScopedForegroundLaunch[_LaunchScopeT],
        *,
        execution: _ExecutionFactory,
        model: Model | ModelSelection | None,
        stream_fn: StreamFn | None,
        tools: list[ToolDefinition] | None = None,
        method: object | None = None,
        goal: object | None = None,
        tool_policy: PolicyEvaluator | None = None,
        active_tools: list[str] | None = None,
        allowed_tools: list[str] | None = None,
        system_prompt: str | None = None,
    ) -> HostedApplicationRuntimeV1:
        """Publish the original application only after its scoped clients are ready."""
        request = self.request(
            catalog=self.catalog(launch.scopes, owned_transcripts=False),
            owned_transcripts=False,
            generation=token_hex(16),
            application_id=launch.application_id,
            model=model,
            stream_fn=stream_fn,
            tools=tools,
            session_discovery=False,
            profile_id=self.scoped_profile_id,
            session_tool_policy=tool_policy,
            session_active_tools=active_tools,
            session_allowed_tools=allowed_tools,
            session_system_prompt=system_prompt,
            execution_factory=execution,
            method=method,
            goal=goal,
        )
        application = await self.open_foreground(request)
        await application._publish_client_scopes(partial(self._prepare_session_roots, launch))
        return application

    def _prepare_session_roots(self, launch: _ScopedForegroundLaunch[_LaunchScopeT]) -> None:
        if type(launch) is not self.scoped_launch_type:
            raise TypeError("invalid hosted launch")
        prepare_scoped_foreground_session_roots(launch)


@dataclass(frozen=True)
class _ForegroundApplicationInput:
    """AppHost input shared by Product-specific foreground requests."""

    __slots__ = ()

    activation: HostedApplicationActivationV1
    generation_id: str
    product_version: str
    compatibility_id: str
    product_admission_source: AdmissionGenerationSourceV1 = field(repr=False)
    profile_admission_source: AdmissionGenerationSourceV1 = field(repr=False)
    candidate_validator: ProductCandidateValidatorV1 = field(repr=False)
    sessions: SessionIdentityCatalogPortV1 = field(repr=False)
    session_factory: object = field(repr=False)
    shutdown_budget: AppHostShutdownBudgetV1
    profile_id: str
    profile_version: str
    operation_id_factory: Callable[[], str] = field(repr=False)
    service_id_factory: Callable[[], str] | None = field(default=None, repr=False)
    phase_timeout_seconds: float = 10.0
    service_close_timeout_seconds: float = 10.0
    discovery: HostedSessionDiscoveryBindingV1 | None = field(default=None, repr=False)
    admitted_scopes: tuple[HostedSessionDiscoveryScopeV1, ...] | None = None
    execution: HostedExecutionServiceBindingV1 | None = field(default=None, repr=False)
    workspaces: HostedWorkspacePort | None = field(default=None, repr=False)

    if TYPE_CHECKING:
        @property
        def session_owner(self) -> HostedApplicationProductOwnerV1 | None: ...

        @property
        def managed_mux(self) -> ManagedMuxServiceBindingV1 | None: ...

        @property
        def method(self) -> object: ...

        @property
        def goal(self) -> object: ...

        @property
        def managed_selection(self) -> bool: ...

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

    def _admit_foreground_configuration(
        self, *, product_id: str, product_label: str,
        method: object, method_type: type[object], goal: object, goal_type: type[object],
        managed_selection: bool,
        require_managed_selection: Callable[
            [bool, object, str, tuple[HostedSessionDiscoveryScopeV1, ...] | None], None
        ],
        load_execution: Callable[[], _ForegroundExecutionPublication[Any, Any]],
    ) -> None:
        self._require_scoped_work_configuration(
            method=method, method_type=method_type, goal=goal, goal_type=goal_type,
        )
        require_managed_selection(
            managed_selection, self.sessions, self.profile_id, self.admitted_scopes,
        )
        if managed_selection and self.session_owner is not self.sessions:
            raise ValueError("managed Session catalog must retain its shutdown owner")
        execution = self.execution
        if managed_selection and execution is not None:
            select_execution = load_execution().select_execution
            if (
                type(execution) is not HostedExecutionServiceBindingV1
                or execution.select_port is not select_execution
                or method is not None or goal is not None
            ):
                raise ValueError(f"managed selection requires the {product_label} execution adapter")
        if self.managed_mux is not None and (
            type(self.managed_mux) is not ManagedMuxServiceBindingV1 or not managed_selection
        ):
            raise ValueError(f"managed Mux requires managed {product_label} selection")
        self._require_foreground_application_input(product_id=product_id, product_label=product_label)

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
    request_type: type[_InstalledRequestT]
    load_sessions: Callable[[SessionIdentityCatalogPortV1], Awaitable[None]]
    product_factory_type: Callable[..., _ForegroundProductOwner]
    make_profile: Callable[[str], ProfileFactoryV1]
    resolver_type: Callable[..., HostedSessionResolverV1]
    cleanup_failure: str

    def make_product_factory(self, request: _InstalledRequestT) -> _ForegroundProductOwner:
        return self.product_factory_type(request.session_factory, session_owner=request.session_owner)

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
            resolver=self.resolver_type(
                runtime=runtime, sessions=request.sessions, profile_id=request.profile_id,
                operation_id_factory=request.operation_id_factory, admitted_scopes=request.admitted_scopes,
                execution=request.execution is not None, managed_selection=request.managed_selection,
                method=request.method if foreground_work else None,
                goal=request.goal if foreground_work else None,
            ),
            product_owner=product_factory,
        )

    async def open(self, request: _InstalledRequestT) -> HostedApplicationRuntimeV1:
        if type(request) is not self.request_type:
            raise TypeError(f"{self.product_label} foreground hosted application request is invalid")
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
