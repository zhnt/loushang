"""Shared service preparation and bootstrap result contracts."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass, field
from functools import partial, wraps
from inspect import signature
from pathlib import Path
from typing import TYPE_CHECKING, Generic, ParamSpec, Protocol, TypeVar, cast

from loushang.agent.types import ThinkingLevel
from loushang.ai.model.registry import ModelRegistry as AiModelRegistry
from loushang.ai.model.selection import ModelSelection
from loushang.foundation.json import JSONValue
from loushang.harness.bootstrap import ResourceBootstrapRuntime
from loushang.harness.config.agent import ControlConfig, SettingsManager
from loushang.harness.diagnostics.service import DiagnosticsService
from loushang.harness.diagnostics.types import DiagnosticRecord
from loushang.harness.model_catalog import ModelCatalog
from loushang.harness.resources.types import ResourceBundle
from loushang.harness.session._cleanup import (
    SessionConstructionCleanup,
    _ConstructedSession,
    get_session_construction_cleanup,
    guard_session_construction_handoff,
)
from loushang.harness.session.bootstrap_configuration import ExtensionFlagValues
from loushang.harness.session.bootstrap_utils import _BasePluginStartupProfile
from loushang.harness.session.resource_refresh_gate import (
    ResourceCatalogRefreshGate,
)
from loushang.harness.workspace.exec import ExecService

if TYPE_CHECKING:
    from loushang.harness.package_product.product_runtime import (
        PackageProductRuntimeFactoryPort,
    )
    from loushang.harness.resources.loader import ResourceLoader
    from loushang.harness.session.agent_product import AgentProductSession
    from loushang.harness.session.cwd_audit import CwdBoundServicesAudit


SettingsT = TypeVar("SettingsT")
ModelRegistryT = TypeVar("ModelRegistryT")
ResourceLoaderT = TypeVar("ResourceLoaderT")
DiagnosticsT = TypeVar("DiagnosticsT")
ExecServiceT = TypeVar("ExecServiceT")
ServicesT = TypeVar("ServicesT")
BundleT = TypeVar("BundleT")
ExtensionT = TypeVar("ExtensionT")
DiagnosticRecordT = TypeVar("DiagnosticRecordT")
DiagnosticDraftT = TypeVar("DiagnosticDraftT")
SessionT = TypeVar("SessionT")
AuditT = TypeVar("AuditT")
SessionManagerT = TypeVar("SessionManagerT")
RuntimeT = TypeVar("RuntimeT")
_CompositionT = TypeVar("_CompositionT")


@dataclass(frozen=True)
class BootstrapServices(
    Generic[SettingsT, ModelRegistryT, ResourceLoaderT, DiagnosticsT, ExecServiceT]
):
    """Product service handles shared by a session bootstrap."""

    settings_manager: SettingsT
    model_registry: ModelRegistryT
    resource_loader: ResourceLoaderT
    diagnostics_service: DiagnosticsT
    exec_service: ExecServiceT | None = None
    resource_catalog_refresh_lock: ResourceCatalogRefreshGate = field(
        default_factory=ResourceCatalogRefreshGate,
        repr=False,
        compare=False,
    )


def retain_session_disposal(session: _ConstructedSession) -> Callable[[], Awaitable[None]]:
    """Keep one failed handoff alive for the caller to settle and retry."""
    return SessionConstructionCleanup(session).retry_cleanup


def construction_cleanup_for_manager(
    error: BaseException, manager: object,
) -> Callable[[], Awaitable[None]] | None:
    """Expose only the cleanup operation belonging to this exact manager."""
    cleanup = get_session_construction_cleanup(error)
    if cleanup is None or getattr(cleanup.candidate, "session_manager", None) is not manager:
        return None
    return cleanup.retry_cleanup


class _AttachedWorkspaceExecutionRoots(Protocol):
    @property
    def roots(self) -> tuple[Path, ...]: ...

    @property
    def private_roots(self) -> tuple[Path, ...]: ...

    @property
    def current_roots(self) -> Callable[[], tuple[Path, ...]]: ...


def _apply_service_skill_discovery_depth(services: BootstrapServices) -> ResourceLoader:
    loader: ResourceLoader = services.resource_loader
    loader.configure_skill_discovery(services.settings_manager.get_skill_discovery_max_depth())
    return loader


def configure_session_skill_discovery(
    services: BootstrapServices,
    get_cwd: Callable[[], str],
    hosted_workspace: _AttachedWorkspaceExecutionRoots | None,
) -> None:
    """Apply Skill discovery settings within the current Host workspace roots."""
    loader = _apply_service_skill_discovery_depth(services)
    if hosted_workspace is None:
        loader.set_skill_workspace_boundary(None)
        return

    cwd = Path(get_cwd()).resolve()
    denied = tuple(root.resolve() for root in hosted_workspace.private_roots)
    allowed = [
        root.resolve()
        for root in hosted_workspace.current_roots()
        if cwd.is_relative_to(root.resolve())
    ]
    private = any(cwd.is_relative_to(root) for root in denied)
    if not allowed and not private:
        raise ValueError("Skill cwd is outside the Host-authorized workspace roots")
    loader.set_skill_workspace_boundary(
        max(allowed, key=lambda root: len(root.parts)) if allowed and not private else None,
        project_enabled=bool(allowed) and not private,
        denied_roots=denied,
    )


def create_standard_agent_bootstrap_services(
    *,
    resource_loader_factory: Callable[[], ResourceLoaderT],
    ai_model_registry: AiModelRegistry | None = None,
    resource_loader: ResourceLoaderT | None = None,
    settings_manager: SettingsManager | None = None,
    open_settings: Callable[[], SettingsManager] | None = None,
    diagnostics_service: DiagnosticsService | None = None,
    exec_service: ExecService | None = None,
    default_model: ModelSelection | None = None,
    thinking_level: ThinkingLevel | None = None,
    system_prompt: str = "",
) -> BootstrapServices[
    SettingsManager,
    ModelCatalog,
    ResourceLoaderT,
    DiagnosticsService,
    ExecService,
]:
    """Construct standard Agent services with Product resource loading injected."""

    if settings_manager is None and open_settings is not None:
        settings_manager = open_settings()
    resolved_settings_manager = settings_manager or SettingsManager(
        ControlConfig(
            default_model=default_model,
            thinking_level=thinking_level,
            system_prompt=system_prompt,
        )
    )
    return BootstrapServices(
        settings_manager=resolved_settings_manager,
        model_registry=ModelCatalog(ai_registry=ai_model_registry),
        resource_loader=resource_loader or resource_loader_factory(),
        diagnostics_service=diagnostics_service or DiagnosticsService(),
        exec_service=exec_service or ExecService(),
    )


@dataclass(frozen=True)
class AgentSessionServices(Generic[ServicesT, BundleT, ExtensionT, DiagnosticRecordT]):
    """Cwd-bound services and results of the shared resource bootstrap."""

    cwd: str
    services: ServicesT
    resource_bundle: BundleT | None = None
    extension_runner: ExtensionT | None = None
    diagnostics: tuple[DiagnosticRecordT, ...] = ()

    @property
    def settings_manager(self) -> object:
        return getattr(self.services, "settings_manager")

    @property
    def model_registry(self) -> object:
        return getattr(self.services, "model_registry")

    @property
    def resource_loader(self) -> object:
        return getattr(self.services, "resource_loader")

    @property
    def diagnostics_service(self) -> object:
        return getattr(self.services, "diagnostics_service")

    @property
    def exec_service(self) -> object:
        return getattr(self.services, "exec_service")


def prepare_agent_session_services(
    *,
    cwd: str | Path,
    create_services: Callable[[Path], ServicesT],
    build_resource_bootstrap: Callable[
        [ServicesT],
        ResourceBootstrapRuntime[
            ResourceLoaderT,
            BundleT,
            ExtensionT,
            DiagnosticDraftT,
            DiagnosticRecordT,
        ],
    ],
    get_resource_loader: Callable[[ServicesT], ResourceLoaderT],
    services: ServicesT | None = None,
    service_overrides: Mapping[str, object | None] | None = None,
    resource_loader_options: Mapping[str, object] | None = None,
    configure_resource_loader: (
        Callable[[ResourceLoaderT, Mapping[str, object]], None] | None
    ) = None,
    prepare_catalog_projection: (
        Callable[[ResourceLoaderT, Path], BundleT] | None
    ) = None,
    extension_flag_values: ExtensionFlagValues | None = None,
) -> AgentSessionServices[ServicesT, BundleT, ExtensionT, DiagnosticRecordT]:
    """Prepare cwd-bound session services with the existing resource runtime."""

    resolved_cwd = Path(cwd).expanduser().resolve(strict=False)
    if services is None:
        resolved_services = create_services(resolved_cwd)
    else:
        overrides = service_overrides or {}
        if any(value is not None for value in overrides.values()):
            raise ValueError(
                "service components cannot be overridden when services is provided"
            )
        resolved_services = services

    loader = get_resource_loader(resolved_services)
    if resource_loader_options:
        if configure_resource_loader is None:
            raise ValueError(
                "resource loader options require a configure_resource_loader port"
            )
        configure_resource_loader(loader, resource_loader_options)

    prepared = build_resource_bootstrap(resolved_services).prepare(
        loader=loader,
        cwd=resolved_cwd,
        extension_flags=extension_flag_values,
        discover_resources=prepare_catalog_projection,
    )
    return AgentSessionServices(
        cwd=str(resolved_cwd),
        services=resolved_services,
        resource_bundle=prepared.resource_bundle,
        extension_runner=prepared.extension_runtime,
        diagnostics=prepared.diagnostics,
    )


def build_agent_product_session_runtime(
    *,
    session_dir: str | Path,
    runtime_factory: Callable[..., RuntimeT],
    fixed_services: ServicesT,
    build_session: Callable[
        [SessionManagerT, ServicesT, object | None],
        SessionT,
    ],
    session_cwd: Callable[[SessionManagerT], str],
    services_factory: Callable[[str], ServicesT] | None = None,
    persist: bool = True,
    diagnostics_service: object | None = None,
    on_non_persistent_session: Callable[[SessionT], None] | None = None,
) -> RuntimeT:
    """Bind cwd-aware services and a Product session builder to one runtime."""

    def session_factory(
        session_manager: SessionManagerT,
        *,
        session_start_event: object | None = None,
    ) -> SessionT:
        session_services = (
            services_factory(session_cwd(session_manager))
            if services_factory is not None
            else fixed_services
        )
        session = build_session(
            session_manager,
            session_services,
            session_start_event,
        )
        if not persist and on_non_persistent_session is not None:
            on_non_persistent_session(session)
        return session

    return runtime_factory(
        session_dir=Path(session_dir),
        session_factory=session_factory,
        persist=persist,
        diagnostics_service=diagnostics_service,
    )


_OrdinarySessionT = TypeVar("_OrdinarySessionT", bound="AgentProductSession")
_BorrowingManagerT = TypeVar("_BorrowingManagerT", contravariant=True)
_BorrowingSettingsT = TypeVar("_BorrowingSettingsT", contravariant=True)


class _SessionPersistence(Protocol):
    def is_persisted(self) -> bool: ...


class _OrdinarySessionWriter(_SessionPersistence, Protocol):
    def get_cwd(self) -> str: ...
    def require_no_unsettled_resume_activation(self) -> None: ...


_OrdinaryManagerT = TypeVar("_OrdinaryManagerT", bound=_OrdinarySessionWriter)


class _OrdinaryProductSelection(Protocol[_BorrowingManagerT, _BorrowingSettingsT]):
    def borrow_factory_for_session(
        self, manager: _BorrowingManagerT, /, *,
        settings_manager: _BorrowingSettingsT, include_worker: bool,
    ) -> PackageProductRuntimeFactoryPort | None: ...


def build_session_with_factory(
    build: Callable[..., SessionT],
    manager: object,
    factory: PackageProductRuntimeFactoryPort | None,
    options: Mapping[str, object],
) -> SessionT:
    return build(**{
        **options,
        "session_manager": manager,
        "package_product_runtime_factory": factory,
    })


def construct_ordinary_agent_session(
    manager: _SessionPersistence,
    *,
    require_writer: Callable[[], None],
    acquire_factory: Callable[[], PackageProductRuntimeFactoryPort | None],
    read_builder: Callable[[], Callable[..., _OrdinarySessionT]],
    read_options: Callable[[], Mapping[str, object]],
    supplied_factory: PackageProductRuntimeFactoryPort | None = None,
    worker: tuple[str, Callable[[], Exception]] | None = None,
) -> _OrdinarySessionT:
    """Admit the Writer and protect its Package factory through construction."""
    from loushang.harness.package_product._application_runtime import (
        is_explicit_worker_plugin_id,
    )
    from loushang.harness.package_product.product_runtime import guard_unbound_factory

    def admit() -> None:
        require_writer()
        if worker is not None:
            plugin_id, failure = worker
            if not is_explicit_worker_plugin_id(plugin_id) or not manager.is_persisted():
                raise failure()

    with guard_unbound_factory(supplied_factory, admit=admit, acquire=acquire_factory) as factory:
        return build_session_with_factory(read_builder(), manager, factory, read_options())


class _AcquireDirectSessionFactory(Protocol[_BorrowingManagerT, _BorrowingSettingsT]):
    def __call__(
        self, manager: _BorrowingManagerT, /, *,
        read_settings: Callable[[], _BorrowingSettingsT | None],
        worker_candidates: bool, windows_candidate: bool,
    ) -> PackageProductRuntimeFactoryPort | None: ...


def _require_ordinary_worker_runtime_selection(
    plugin_id: str | None, *, persistent: bool, failure: Callable[[], Exception],
) -> None:
    """Reject an explicit Worker before creating a nonpersistent Session runtime."""
    from loushang.harness.package_product._application_runtime import (
        is_explicit_worker_plugin_id,
    )

    if plugin_id is not None and (not is_explicit_worker_plugin_id(plugin_id) or not persistent):
        raise failure()


class _InvocationRuntimeProfile(Protocol):
    @property
    def profile_id(self) -> str: ...

    @property
    def composition_set_id(self) -> str: ...

    @property
    def resource_catalog_source_policy(self) -> object: ...

    @property
    def sandbox_workspace_writable(self) -> bool: ...


class _InvocationProfileAdmission(_InvocationRuntimeProfile, _BasePluginStartupProfile, Protocol):
    @property
    def include_configured_resource_plugins(self) -> bool: ...

    @property
    def include_lsp_provider(self) -> bool: ...


def validate_session_invocation_profile(
    profile: _InvocationProfileAdmission,
    *,
    product_label: str,
    require_catalog_policy: Callable[[], object],
) -> None:
    """Validate delegated Session options before a Product profile is usable."""
    profile_id = profile.profile_id
    if not isinstance(profile_id, str) or not profile_id.strip() or profile_id != profile_id.strip():
        raise ValueError(f"{product_label} agent invocation profile id is invalid")
    require_catalog_policy()
    for value in (
        profile.include_base_tool_contribution,
        profile.include_base_tool_claim_prompt,
        profile.include_base_skill_contribution,
        profile.include_base_command_contribution,
        profile.include_configured_resource_plugins,
        profile.include_lsp_provider,
        profile.sandbox_workspace_writable,
    ):
        if not isinstance(value, bool):
            raise TypeError(f"{product_label} agent invocation profile flags must be bools")


_InvocationRuntimeProfileT = TypeVar("_InvocationRuntimeProfileT", bound=_InvocationRuntimeProfile)


@dataclass(frozen=True, slots=True)
class SessionInvocationProfiles(Generic[_InvocationRuntimeProfileT]):
    """Admit exact Product profiles before constructing a delegated runtime."""

    profiles: Mapping[str, _InvocationRuntimeProfileT]
    profile_type: type[_InvocationRuntimeProfileT]
    product_label: str

    def resolve(self, profile_id: str) -> _InvocationRuntimeProfileT:
        if not isinstance(profile_id, str) or profile_id != profile_id.strip():
            raise ValueError(f"{self.product_label} agent invocation profile id is invalid")
        try:
            return self.profiles[profile_id]
        except KeyError as error:
            raise ValueError(
                f"Unsupported {self.product_label} agent invocation profile: {profile_id!r}"
            ) from error

    def require(self, profile: _InvocationRuntimeProfileT) -> _InvocationRuntimeProfileT:
        if not isinstance(profile, self.profile_type):
            raise TypeError(f"{self.product_label} agent invocation Product profile is invalid")
        canonical = self.profiles.get(profile.profile_id)
        if canonical is None or profile != canonical:
            raise ValueError(f"{self.product_label} agent invocation Product profile must be canonical")
        return canonical


_DEFAULT_RUNTIME_CATALOG = object()


@dataclass(frozen=True, slots=True)
class OrdinaryAgentProductRuntimeBinding(Generic[
    RuntimeT, _OrdinaryManagerT, _OrdinarySessionT,
    _InvocationRuntimeProfileT, _CompositionT,
]):
    """Product inputs for shared Session runtime construction."""

    runtime_factory: Callable[..., RuntimeT]
    worker_selection_failure: Callable[[], Exception]
    make_product_selection: Callable[[bool], _OrdinaryProductSelection[_OrdinaryManagerT, SettingsManager]]
    create_services: Callable[[], BootstrapServices]
    read_session_builder: Callable[[], Callable[..., _OrdinarySessionT]]
    require_invocation_profile: Callable[[_InvocationRuntimeProfileT], _InvocationRuntimeProfileT]
    resolve_invocation_composition: Callable[[str], _CompositionT]
    use_owned_transcripts: Callable[[], bool]
    platform_home: Callable[[], Path]
    new_session_metadata: Callable[[_CompositionT], dict[str, JSONValue]]
    resolve_composition: Callable[[_CompositionT | None], _CompositionT]
    default_catalog_policy: object

    def build(
        self, *, session_dir: Path, composition_set: _CompositionT | None = None,
        services: BootstrapServices | None = None,
        services_factory: Callable[[str], BootstrapServices] | None = None,
        persist: bool = True, worker_candidate_plugin_id: str | None = None,
        sandbox_workspace_writable: bool = True, lsp_definitions: Iterable[object] = (),
        lsp_baseline_environment: Mapping[str, str] | None = None,
        resource_catalog_source_policy: object = _DEFAULT_RUNTIME_CATALOG,
        invocation_product_profile: _InvocationRuntimeProfileT | None = None,
        **session_options: object,
    ) -> RuntimeT:
        """Build one runtime with the standard store and guarded construction of each Session."""
        worker_plugin_id = worker_candidate_plugin_id
        invocation_profile = invocation_product_profile
        if resource_catalog_source_policy is _DEFAULT_RUNTIME_CATALOG:
            resource_catalog_source_policy = self.default_catalog_policy
        _require_ordinary_worker_runtime_selection(
            worker_plugin_id, persistent=persist, failure=self.worker_selection_failure,
        )
        if invocation_profile is not None:
            invocation_profile = self.require_invocation_profile(invocation_profile)
            resource_catalog_source_policy = invocation_profile.resource_catalog_source_policy
            sandbox_workspace_writable = invocation_profile.sandbox_workspace_writable
        fixed_services = services if services is not None else self.create_services()
        definitions = tuple(lsp_definitions)
        environment = dict(lsp_baseline_environment) if lsp_baseline_environment is not None else None
        include_worker = worker_plugin_id is not None
        product_selection = self.make_product_selection(include_worker)
        composition = (
            self.resolve_composition(composition_set) if invocation_profile is None
            else self.resolve_invocation_composition(invocation_profile.composition_set_id)
        )
        session_dir = Path(session_dir)
        owned_transcripts = self.use_owned_transcripts()
        build_session = partial(
            self.read_session_builder(),
            **{
                **session_options,
                "invocation_product_profile": invocation_profile,
                "worker_candidate_plugin_id": worker_plugin_id,
                "resource_catalog_source_policy": resource_catalog_source_policy,
                "sandbox_workspace_writable": sandbox_workspace_writable,
                "composition_set": composition,
                "lsp_definitions": definitions,
                "lsp_baseline_environment": environment,
            },
        )

        def construct(
            manager: _OrdinaryManagerT, services: BootstrapServices, start_event: object | None,
        ) -> _OrdinarySessionT:
            return construct_ordinary_agent_session(
                manager,
                require_writer=manager.require_no_unsettled_resume_activation,
                acquire_factory=lambda: product_selection.borrow_factory_for_session(
                    manager, settings_manager=services.settings_manager, include_worker=include_worker,
                ),
                read_builder=lambda: build_session,
                read_options=lambda: {"services": services, "session_start_event": start_event},
            )

        return build_agent_product_session_runtime(
            session_dir=session_dir,
            runtime_factory=partial(
                self.runtime_factory,
                product_owner_selection=product_selection,
                owned_transcripts=owned_transcripts,
                store_state_root=self.platform_home() / "state/session-stores" if owned_transcripts else None,
                enroll_legacy_shared_store=(
                    owned_transcripts
                    and session_dir.expanduser().resolve(strict=False)
                    == (self.platform_home() / "data/sessions").resolve(strict=False)
                ),
                materialize_new_transcript=include_worker,
                new_session_header_metadata=self.new_session_metadata(composition),
            ),
            fixed_services=fixed_services,
            build_session=construct,
            session_cwd=lambda manager: manager.get_cwd(),
            services_factory=services_factory,
            persist=persist,
            diagnostics_service=fixed_services.diagnostics_service,
            on_non_persistent_session=lambda session: setattr(session.agent, "session_id", None),
        )


@dataclass(frozen=True)
class CreateAgentSessionResult(Generic[SessionT, BundleT, DiagnosticRecordT, AuditT]):
    """Product session plus the shared bootstrap outputs."""

    session: SessionT
    resource_bundle: BundleT | None
    diagnostics: tuple[DiagnosticRecordT, ...]
    cwd_bound_services_audit: AuditT | None = None


def build_standard_agent_session_result(
    session: SessionT,
    *,
    resource_bundle: BundleT | None,
    diagnostics_service: DiagnosticsService,
    session_id: str,
    cwd_bound_services_audit: AuditT | None = None,
) -> CreateAgentSessionResult[SessionT, BundleT, DiagnosticRecord, AuditT]:
    """Collect standard bootstrap outputs for a Product-created session."""

    return CreateAgentSessionResult(
        session=session,
        resource_bundle=resource_bundle,
        diagnostics=tuple(diagnostics_service.get_diagnostics(session_id=session_id)),
        cwd_bound_services_audit=cwd_bound_services_audit,
    )


def construct_standard_agent_session_result(
    *,
    create_services: Callable[[], BootstrapServices],
    construct: Callable[..., _OrdinarySessionT],
    session_options: Mapping[str, object],
) -> CreateAgentSessionResult[_OrdinarySessionT, ResourceBundle, DiagnosticRecord, CwdBoundServicesAudit]:
    """Collect prepared inputs and hold custody until the SDK result is published."""
    from loushang.harness.package_product.product_runtime import guard_unbound_factory

    factory = cast(
        "PackageProductRuntimeFactoryPort | None",
        session_options.get("package_product_runtime_factory"),
    )
    with guard_unbound_factory(factory):
        options = dict(session_options)
        if "agent_services" in options:
            prepared = cast(AgentSessionServices, options.pop("agent_services"))
            runner = prepared.extension_runner
            options["extension_flag_values"] = runner.get_flag_values() if runner is not None else None
            services = prepared.services
        else:
            services = cast("BootstrapServices | None", options.get("services"))
        services = services or create_services()
    options["services"] = services
    session = construct(**options)
    with guard_session_construction_handoff(session):
        return build_standard_agent_session_result(
            session,
            resource_bundle=session.resource_bundle,
            diagnostics_service=services.diagnostics_service,
            session_id=session.session_id,
            cwd_bound_services_audit=session.cwd_bound_services_audit,
        )


_SessionArguments = ParamSpec("_SessionArguments")


def bind_standard_agent_session_result(
    construct: Callable[_SessionArguments, _OrdinarySessionT],
    *,
    create_services: Callable[[], BootstrapServices],
) -> Callable[
    _SessionArguments,
    CreateAgentSessionResult[_OrdinarySessionT, ResourceBundle, DiagnosticRecord, CwdBoundServicesAudit],
]:
    """Publish the original Session through its result owner with the same inputs."""
    result_signature = signature(construct).replace(return_annotation="CreateAgentSessionResult")

    @wraps(construct)
    def create_result(*args: _SessionArguments.args, **kwargs: _SessionArguments.kwargs):
        options = result_signature.bind(*args, **kwargs)
        options.apply_defaults()
        return construct_standard_agent_session_result(
            create_services=create_services, construct=construct, session_options=options.arguments,
        )

    create_result.__name__ = f"{construct.__name__}_result"
    create_result.__qualname__ = f"{construct.__qualname__}_result"
    create_result.__annotations__ = {**construct.__annotations__, "return": "CreateAgentSessionResult"}
    setattr(create_result, "__signature__", result_signature)
    return create_result


__all__ = [
    "AgentSessionServices",
    "BootstrapServices",
    "CreateAgentSessionResult",
    "build_agent_product_session_runtime",
    "build_standard_agent_session_result",
    "construction_cleanup_for_manager",
    "create_standard_agent_bootstrap_services",
    "retain_session_disposal",
    "prepare_agent_session_services",
]
