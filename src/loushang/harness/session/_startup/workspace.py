"""Admit one workspace and select its package and tool authority."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import partial
from typing import (
    TYPE_CHECKING,
    Any,
    Generic,
    Protocol,
    TypedDict,
    TypeVar,
    cast,
)

from loushang.ai.model import Model
from loushang.ai.model.selection import ModelSelection
from loushang.foundation.host_environment import LocalHostEnvironmentProbe
from loushang.harness.approval.ports import approval_actor_id
from loushang.harness.capabilities.tools import ToolSelection
from loushang.harness.package_product._application_runtime import (
    ProductWorkspaceWitness,
    is_explicit_worker_plugin_id,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    _WorkerProductRuntimeFactorySelection,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeFactoryPort,
)
from loushang.harness.resources.packages.materializer import (
    GitPackageMaterializerBackend,
    resolve_session_package_install_root,
)
from loushang.harness.resume_effects import ResumeEffectParentContextV1
from loushang.harness.session._startup.inputs import (
    AgentT,
    InteractiveAdmission,
    RootMultiagentStartup,
    _CatalogPolicyT,
    _CatalogStartupSession,
    _CatalogTranscriptT,
    _ManagedStartupSession,
    _MaterializerT,
    _RuntimeResultT,
    _StartupCompositionT,
    _StartupInvocationProfile,
    _StartupSessionT,
    _WorkerStartupTranscript,
    _WorkspaceConfigurationCo,
)
from loushang.harness.session._startup.tools import RootSessionStartupTools
from loushang.harness.session.bootstrap_configuration import ExtensionFlagValues
from loushang.harness.session.bootstrap_services import (
    BootstrapServices,
    _AcquireDirectSessionFactory,
    _OrdinaryManagerT,
    construct_ordinary_agent_session,
)
from loushang.harness.session.bootstrap_utils import NoToolsMode, normalize_no_tools
from loushang.harness.session.composition_evidence import (
    CompositionStartupEvidence,
    ResumeCapabilityStartup,
    WorkspaceCapabilityMounts,
    WorkspaceCapabilityStartup,
)
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry

if TYPE_CHECKING:
    from loushang.foundation.host_environment import HostEnvironment
    from loushang.harness.approval import InteractiveApprovalResolver
    from loushang.harness.config.agent import CapabilityMountMode, SettingsManager
    from loushang.harness.extensions.context import SessionStartEvent
    from loushang.harness.multiagent import DelegatedExecutionProfile
    from loushang.harness.policy import PolicyEvaluator
    from loushang.harness.session._product_composition._constants import (
        _BasePluginStartupOptions,
    )
    from loushang.harness.session._product_composition.contributions import (
        ProductCompositionAssemblyRequest,
    )
    from loushang.harness.session._resume_continuation import ResumeBootstrapAdmission
    from loushang.harness.workspace.exec import ExecCaptureFactory
    from loushang.harness.workspace.process._lsp_model import LspServerDefinition


def require_delegated_startup_authority(
    profile: DelegatedExecutionProfile | None,
    allowed_tool_names: Sequence[str] | ToolSelection | None,
    approval_resolver: InteractiveApprovalResolver | None,
) -> None:
    """Keep child startup inside its delegated tool and approval authority."""
    if profile is None:
        return
    if (
        allowed_tool_names is ToolSelection.ALL
        or tuple(allowed_tool_names or ()) != profile.allowed_tools
    ):
        raise ValueError("child allowed tools must match its delegated execution profile")
    if approval_actor_id(approval_resolver) != profile.approval_actor_id:
        raise ValueError("child approval actor must match its delegated execution profile")


@dataclass(frozen=True, slots=True)
class _OrdinaryWorkerStartup:
    """Keep the admitted native factory through staging of the selected Worker."""

    plugin_id: str
    factory: _WorkerProductRuntimeFactorySelection
    query_tool: bool
    failure: Callable[[str], Exception]

    @classmethod
    def admit(
        cls, *,
        plugin_id: str | None,
        query_tool: bool,
        platform: str,
        architecture: str,
        standard_composition: bool,
        no_tools: NoToolsMode | None,
        product_base_requested: bool,
        factory: PackageProductRuntimeFactoryPort | None,
        allowed_factory_types: tuple[type[_WorkerProductRuntimeFactorySelection], ...],
        transcript: _WorkerStartupTranscript,
        failure: Callable[[str], Exception],
    ) -> _OrdinaryWorkerStartup | None:
        supported_platform = platform in {"linux", "win32"}
        if plugin_id is not None and (
            not supported_platform
            or not is_explicit_worker_plugin_id(plugin_id)
            or not product_base_requested
            or not isinstance(factory, allowed_factory_types)
            or not transcript.is_persisted()
        ):
            raise failure("ordinary_explicit_selection_unavailable")
        if query_tool and (
            plugin_id is None or not supported_platform
            or architecture.lower() not in {"x86_64", "amd64"}
            or not standard_composition or no_tools is not None or not transcript.persist
        ):
            raise failure("query_turn_scope_unsupported")
        if plugin_id is None:
            return None
        return cls(plugin_id, cast(_WorkerProductRuntimeFactorySelection, factory), query_tool, failure)


class CatalogSessionAgentInputs(TypedDict, Generic[AgentT]):
    extension_flag_values: ExtensionFlagValues | None
    explicit_system_prompt: str | None
    model: Model | ModelSelection | None
    use_default_model: bool
    thinking_level: object | None
    allowed_tool_names: list[str] | ToolSelection | None
    active_tool_names: list[str] | None
    no_tools: NoToolsMode | bool | None
    stream_fn: Callable[..., object] | None
    agent_factory: Callable[..., AgentT]


@dataclass(frozen=True, slots=True, kw_only=True)
class StartupWorkspaceAuthority:
    """Use the same authority for Package admission and the prepared session."""

    writable_workspace: bool
    delegated_execution_profile: DelegatedExecutionProfile | None
    approval_resolver: InteractiveApprovalResolver | None
    policy_evaluator: PolicyEvaluator | None


@dataclass(frozen=True, slots=True)
class CatalogWorkspaceStartup(
    Generic[_CatalogPolicyT, _MaterializerT, _WorkspaceConfigurationCo, _CatalogTranscriptT, _StartupCompositionT, AgentT],
):
    """Inputs selected from one workspace and transcript observation."""

    composition: _StartupCompositionT
    packages: PackageStartupSelection[_CatalogPolicyT, _MaterializerT]
    capabilities: WorkspaceCapabilityStartup
    mounts: WorkspaceCapabilityMounts
    restore_history: bool
    configuration_plugin_id: str
    configure_initial: Callable[[], _WorkspaceConfigurationCo]
    configure_deferred: Callable[[], _WorkspaceConfigurationCo]
    base_contributions: _BasePluginStartupOptions = field(repr=False)
    configured_resource_override: bool | None
    tools: RootSessionStartupTools
    materializer: _MaterializerT | None
    session_id: str
    start_event: SessionStartEvent | None
    output_capture_factory: ExecCaptureFactory | None
    host: HostEnvironment
    kernel_prompt: str
    resume: _ResumeStartupParticipation | None = field(repr=False)
    session_manager: _CatalogTranscriptT = field(repr=False)
    services: BootstrapServices = field(repr=False)
    workspace_witness: ProductWorkspaceWitness | None = field(repr=False)
    authority: StartupWorkspaceAuthority = field(repr=False)
    agent_inputs: CatalogSessionAgentInputs[AgentT] = field(repr=False)
    multiagent: RootMultiagentStartup[Any] | None = field(repr=False)

    @property
    def plugin_resume_parents(self) -> object | None:
        return None if self.resume is None else self.resume.plugin_parents

    @property
    def worker_resume_parent(self) -> ResumeEffectParentContextV1 | None:
        return None if self.resume is None else self.resume.worker_parent


class _ResumeStartupParticipation(Protocol):
    @property
    def plugin_parents(self) -> object | None: ...

    @property
    def worker_parent(self) -> ResumeEffectParentContextV1 | None: ...

    def require_startup_participation(
        self, *, plugins_selected: bool, worker_selected: bool,
        changed: Callable[[tuple[str, ...]], Exception],
    ) -> None: ...


@dataclass(frozen=True, slots=True)
class PackageStartupSelection(Generic[_CatalogPolicyT, _MaterializerT]):
    source_policy: _CatalogPolicyT
    standard_source_policy: _CatalogPolicyT
    empty_product_source_policy: _CatalogPolicyT
    requested_plugins: frozenset[str]
    base_plugin_id: str | None
    worker: _OrdinaryWorkerStartup | None
    legacy_disabled: frozenset[str]
    factory: PackageProductRuntimeFactoryPort | None
    supplied_materializer: _MaterializerT | None
    supplied_catalog: ProductCompositionAssemblyRequest | None
    admission_pending: bool = False
    optional_providers: frozenset[str] = frozenset()

    def resolve_materializer(
        self, session: _CatalogStartupSession, *, materializer_type: type[_MaterializerT],
    ) -> _MaterializerT | None:
        """Construct a legacy materializer only after admitting the legacy route."""
        if self.factory is not None:
            return None
        return self.supplied_materializer or materializer_type(
            install_root=resolve_session_package_install_root(
                session_dir=session.get_session_dir(), cwd=session.get_cwd(),
            ),
            backend=GitPackageMaterializerBackend(),
        )


_StartupInvocationT = TypeVar("_StartupInvocationT", bound=_StartupInvocationProfile)


@dataclass(frozen=True, slots=True)
class AdmittedWorkspaceStartup(
    Generic[_CatalogPolicyT, _MaterializerT, _StartupCompositionT, _StartupInvocationT, _CatalogTranscriptT, AgentT],
):
    packages: PackageStartupSelection[_CatalogPolicyT, _MaterializerT]
    composition: _StartupCompositionT
    invocation: _StartupInvocationT | None
    services: BootstrapServices
    host: HostEnvironment
    no_tools: NoToolsMode | None
    kernel_prompt: str
    mounts: WorkspaceCapabilityMounts
    configuration_plugin_id: str
    session_manager: _CatalogTranscriptT = field(repr=False)
    resume: _ResumeStartupParticipation | None = field(repr=False)
    composition_evidence: CompositionStartupEvidence
    authority: StartupWorkspaceAuthority = field(repr=False)
    agent_inputs: CatalogSessionAgentInputs[AgentT] = field(repr=False)


@dataclass(frozen=True, slots=True)
class PackageStartupProfile(Generic[_CatalogPolicyT, _StartupCompositionT]):
    """Admit the Package route and its authority before reading Plugin inputs."""

    base_plugin_id: str
    standard_catalog: _CatalogPolicyT
    empty_product_catalog: _CatalogPolicyT
    worker_factories: tuple[type[_WorkerProductRuntimeFactorySelection], ...]
    worker_failure: Callable[[str], Exception]
    legacy_conflict: Callable[[], Exception]
    composition_evidence: CompositionStartupEvidence
    settings_changed: str
    product_label: str
    empty_set_id: str
    standard_set_id: str
    composition_type: type[_StartupCompositionT]
    resolve_composition: Callable[[str], _StartupCompositionT]
    infer_current: Callable[[object], str]
    resolve_kernel_prompt: Callable[[_StartupCompositionT], str]
    capability_bindings: tuple[tuple[str, str], ...]
    read_mount: Callable[[object | None, str], CapabilityMountMode]
    configuration_plugin_id: str
    resume_admission: type[ResumeBootstrapAdmission[_StartupCompositionT, Any, Any]]
    interactive_admission: Callable[[_ManagedStartupSession], InteractiveAdmission]

    def resume_capability_startup(self, *, unsupported_composition: str) -> ResumeCapabilityStartup:
        """Use the installed startup declaration for historical mount selection."""
        plugin_id = self.configuration_plugin_id
        return ResumeCapabilityStartup(
            historical_plugins={plugin_id: dict(self.capability_bindings)[plugin_id]},
            resolve_composition=self.resolve_composition,
            minimal_set_id=self.empty_set_id,
            read_mode=self.read_mount,
            unsupported_composition=unsupported_composition,
        )

    def select_composition_plan(
        self, explicit: str | None, configured_capabilities: object,
    ) -> _StartupCompositionT:
        """Resolve the Product's explicit or inferred choice to its canonical plan."""
        selected = self.infer_current(configured_capabilities) if explicit is None else explicit
        return self.resolve_composition(selected)

    def _public_startup_options(self, options: Mapping[str, Any]) -> dict[str, Any]:
        """Normalize the public Session and runtime forms with the same Product defaults."""
        composition_id: str | None = options.get("composition_set")
        composition_explicit: bool | None = options.get("composition_set_explicit")
        return {
            **options,
            "composition_set": self.resolve_composition(
                self.standard_set_id if composition_id is None else composition_id
            ),
            "composition_set_explicit": (
                composition_id is not None if composition_explicit is None else composition_explicit
            ),
            "sandbox_workspace_writable": True,
        }

    def construct_direct(
        self,
        options: Mapping[str, Any],
        *,
        read_factory_acquirer: Callable[[], _AcquireDirectSessionFactory[_OrdinaryManagerT, SettingsManager]],
        windows_candidate: Callable[[], bool],
        read_builder: Callable[[], Callable[..., _StartupSessionT]],
    ) -> _StartupSessionT:
        """Hold the Package lease while admitting, resolving and delivering a public Session."""
        manager: _OrdinaryManagerT = options["session_manager"]
        services: BootstrapServices | None = options["services"]
        worker_plugin_id: str | None = options["worker_candidate_plugin_id"]
        return construct_ordinary_agent_session(
            manager,
            require_writer=manager.require_no_unsettled_resume_activation,
            supplied_factory=options["package_product_runtime_factory"],
            worker=(
                (worker_plugin_id, partial(self.worker_failure, "ordinary_transcript_not_materialized"))
                if worker_plugin_id is not None else None
            ),
            acquire_factory=lambda: read_factory_acquirer()(
                manager, read_settings=lambda: None if services is None else services.settings_manager,
                worker_candidates=worker_plugin_id is not None,
                windows_candidate=windows_candidate(),
            ),
            read_builder=read_builder,
            read_options=partial(self._public_startup_options, options),
        )

    def construct_public_runtime(
        self, options: Mapping[str, Any], *, build: Callable[..., _RuntimeResultT],
    ) -> _RuntimeResultT:
        return build(**self._public_startup_options(options))

    def canonical_plan(self, plan: _StartupCompositionT | None) -> _StartupCompositionT:
        if plan is None:
            return self.resolve_composition(self.standard_set_id)
        return self.composition_evidence.require_canonical_plan(
            plan, plan_type=self.composition_type, resolve=self.resolve_composition,
        )

    @staticmethod
    def _require_catalog_request_shape(request: object) -> None:
        """Refuse peer assembly objects before reading any startup inputs."""
        if request is None:
            return
        from loushang.harness.session._product_composition.contributions import (
            ProductCompositionAssemblyRequest,
        )

        if not isinstance(request, ProductCompositionAssemblyRequest):
            raise TypeError("initial Resource Catalog Product composition assembly is invalid")

    def _require_catalog_request_policy(
        self,
        request: ProductCompositionAssemblyRequest | None,
        *,
        source_policy: _CatalogPolicyT,
        composition_set_id: str,
        workspace_writable: bool,
        invocation: _StartupInvocationProfile | None,
        product_label: str,
    ) -> None:
        """Compare live startup inputs with the Product's admitted invocation."""
        if invocation is not None:
            label = f"{product_label} agent invocation profile"
            if composition_set_id != invocation.composition_set_id:
                raise ValueError(f"{label} composition set is inconsistent")
            if source_policy != invocation.resource_catalog_source_policy:
                raise ValueError(f"{label} Resource policy is inconsistent")
            if workspace_writable != invocation.sandbox_workspace_writable:
                raise ValueError(f"{label} sandbox policy is inconsistent")
        if source_policy != self.standard_catalog and request is not None:
            raise ValueError("Custom Product composition requires the standard Resource policy")

    def construct_session(
        self,
        *,
        load_services: Callable[[], BootstrapServices],
        require_source_policy: Callable[[_CatalogPolicyT], _CatalogPolicyT],
        require_invocation_profile: Callable[[_StartupInvocationT], _StartupInvocationT],
        read_platform: Callable[[], str],
        read_materializer_type: Callable[[], type[_MaterializerT]],
        load_root_multiagent: Callable[[], RootMultiagentStartup[Any]],
        construct_admitted: Callable[..., _StartupSessionT],
        session_manager: _CatalogTranscriptT,
        agent_factory: Callable[..., AgentT],
        resource_catalog_source_policy: _CatalogPolicyT,
        model: Model | ModelSelection | None = None,
        stream_fn: Callable[..., object] | None = None,
        system_prompt: str | None = None,
        thinking_level: object | None = None,
        tools: list[ToolDefinition] | None = None,
        tool_registry: WorkspaceToolRegistry | None = None,
        allowed_tool_names: list[str] | ToolSelection | None = ToolSelection.ALL,
        active_tool_names: list[str] | None = None,
        no_tools: NoToolsMode | bool | None = None,
        services: BootstrapServices | None = None,
        output_capture_factory: ExecCaptureFactory | None = None,
        session_start_event: SessionStartEvent | None = None,
        package_materializer: _MaterializerT | None = None,
        package_product_runtime_factory: PackageProductRuntimeFactoryPort | None = None,
        worker_candidate_plugin_id: str | None = None,
        worker_query_turn_tool: bool = False,
        append_system_prompt: Sequence[str] | None = None,
        extension_flag_values: ExtensionFlagValues | None = None,
        approval_resolver: InteractiveApprovalResolver | None = None,
        tool_policy_evaluator: PolicyEvaluator | None = None,
        enable_multiagent: bool = False,
        sandbox_workspace_writable: bool = True,
        delegated_execution_profile: DelegatedExecutionProfile | None = None,
        lsp_definitions: Iterable[LspServerDefinition] = (),
        lsp_baseline_environment: Mapping[str, str] | None = None,
        lsp_read_text: object | None = None,
        initial_resource_catalog_product_composition_assembly: ProductCompositionAssemblyRequest | None = None,
        composition_set: _StartupCompositionT | None = None,
        composition_set_explicit: bool = False,
        composition_choice_from_cli: bool = False,
        invocation_product_profile: _StartupInvocationT | None = None,
        use_default_model: bool = True,
        _resume_bootstrap_admission: ResumeBootstrapAdmission[_StartupCompositionT, Any, Any] | None = None,
    ) -> _StartupSessionT:
        """Admit a new or resumed transcript and hand it to its Catalog construction owner."""
        admission = self.select(
            session_manager,
            resume=_resume_bootstrap_admission,
            composition_plan=composition_set,
            composition_explicit=composition_set_explicit,
            services=services,
            load_services=load_services,
            composition_choice_from_cli=composition_choice_from_cli,
            source_policy=partial(require_source_policy, resource_catalog_source_policy),
            invocation_profile=(
                lambda: require_invocation_profile(invocation_product_profile)
                if invocation_product_profile is not None else None
            ),
            authority=StartupWorkspaceAuthority(
                writable_workspace=sandbox_workspace_writable,
                delegated_execution_profile=delegated_execution_profile,
                approval_resolver=approval_resolver,
                policy_evaluator=tool_policy_evaluator,
            ),
            factory=package_product_runtime_factory,
            worker_plugin_id=worker_candidate_plugin_id,
            worker_query_tool=worker_query_turn_tool,
            platform=read_platform(),
            legacy_materializer=package_materializer,
            custom_composition=initial_resource_catalog_product_composition_assembly,
            agent_inputs=CatalogSessionAgentInputs(
                extension_flag_values=extension_flag_values,
                explicit_system_prompt=system_prompt,
                model=model,
                use_default_model=use_default_model,
                thinking_level=thinking_level,
                allowed_tool_names=allowed_tool_names,
                active_tool_names=active_tool_names,
                no_tools=no_tools,
                stream_fn=stream_fn,
                agent_factory=agent_factory,
            ),
        )
        return construct_admitted(
            admission,
            lsp_definitions=lsp_definitions,
            lsp_baseline_environment=lsp_baseline_environment,
            lsp_reader_override=lsp_read_text,
            registry=tool_registry,
            tools=tools,
            append_system_prompt=append_system_prompt,
            session_start_event=session_start_event,
            output_capture_factory=output_capture_factory,
            load_multiagent=load_root_multiagent if enable_multiagent and not admission.packages.admission_pending else None,
            materializer_type=read_materializer_type(),
        )

    def select(
        self,
        transcript: _CatalogTranscriptT,
        *,
        resume: ResumeBootstrapAdmission[_StartupCompositionT, Any, Any] | None,
        composition_plan: _StartupCompositionT | None,
        composition_explicit: bool,
        services: BootstrapServices | None,
        load_services: Callable[[], BootstrapServices],
        composition_choice_from_cli: bool,
        source_policy: Callable[[], _CatalogPolicyT],
        invocation_profile: Callable[[], _StartupInvocationT | None],
        authority: StartupWorkspaceAuthority,
        factory: PackageProductRuntimeFactoryPort | None,
        worker_plugin_id: str | None,
        worker_query_tool: bool,
        platform: str,
        agent_inputs: CatalogSessionAgentInputs[AgentT],
        legacy_materializer: _MaterializerT | None,
        custom_composition: ProductCompositionAssemblyRequest | None,
    ) -> AdmittedWorkspaceStartup[
        _CatalogPolicyT, _MaterializerT, _StartupCompositionT, _StartupInvocationT, _CatalogTranscriptT, AgentT,
    ]:
        """Resolve the workspace and admit the Package route before Plugin preparation."""
        self.resume_admission.require_startup_inputs(
            transcript, resume, worker_selected=worker_plugin_id is not None,
        )
        self._require_catalog_request_shape(custom_composition)
        policy = source_policy()
        tools_mode = normalize_no_tools(agent_inputs["no_tools"])
        composition, workspace_services = self.composition_evidence.prepare_workspace_startup_choice(
            transcript, partial(self.canonical_plan, composition_plan), explicit=composition_explicit,
            resolve=self.resolve_composition,
            services=services, load_services=load_services,
            infer_current=self.infer_current if composition_choice_from_cli else None,
            settings_changed=self.settings_changed, bind=transcript.bind_new_composition_plan,
            require_resume=None if resume is None else partial(resume.require, transcript),
        )
        invocation = invocation_profile()
        self._require_catalog_request_policy(
            custom_composition, source_policy=policy, composition_set_id=composition.set_id,
            workspace_writable=authority.writable_workspace, invocation=invocation, product_label=self.product_label,
        )
        kernel_prompt = self.resolve_kernel_prompt(composition)
        host = LocalHostEnvironmentProbe().detect()
        requested_plugins = frozenset(request.plugin_id for request in composition.plugin_requests)
        if factory is not None and composition.set_id == self.empty_set_id and policy == self.standard_catalog:
            policy = self.empty_product_catalog
        with_base = factory is not None and self.base_plugin_id in requested_plugins
        worker = _OrdinaryWorkerStartup.admit(
            plugin_id=worker_plugin_id, query_tool=worker_query_tool,
            platform=platform, architecture=host.architecture,
            standard_composition=composition.set_id == self.standard_set_id, no_tools=tools_mode, product_base_requested=with_base, factory=factory,
            allowed_factory_types=self.worker_factories, transcript=transcript,
            failure=self.worker_failure,
        )
        use_standard_catalog = policy == self.standard_catalog
        include_package_resources = policy.include_package_resources
        if factory is not None and (
            custom_composition is not None
            or legacy_materializer is not None
            or (with_base and not use_standard_catalog)
            or (not with_base and (requested_plugins or include_package_resources))
        ):
            raise self.legacy_conflict()
        require_delegated_startup_authority(
            authority.delegated_execution_profile, agent_inputs["allowed_tool_names"], authority.approval_resolver,
        )
        settings = workspace_services.settings_manager.get_settings()
        legacy_disabled: frozenset[str] = frozenset()
        if factory is None:
            legacy_disabled = frozenset(getattr(settings, "disabled_plugins", ()))
        elif settings.package_roots or settings.plugin_sources:
            raise self.legacy_conflict()
        admission_pending = False
        optional_providers: frozenset[str] = frozenset()
        if (
            requested_plugins and composition_choice_from_cli and not composition_explicit
            and factory is None and resume is None and invocation is None
            and custom_composition is None and legacy_materializer is None
            and worker is None and transcript.persist
        ):
            from loushang.harness.session.plugin_lifecycle._admission import (
                interactive_session_start,
            )

            if interactive_session_start():
                admission = self.interactive_admission(transcript)
                if admission == "pending":
                    # Keep the original choice in the transcript. Only this
                    # runtime lacks a verified package and Tool selection.
                    admission_pending = True
                    policy = self.empty_product_catalog
                    requested_plugins = frozenset()
                    tools_mode = "all"
                    agent_inputs = agent_inputs.copy()
                    agent_inputs["no_tools"] = "all"
                    agent_inputs["allowed_tool_names"] = []
                    agent_inputs["active_tool_names"] = []
                elif admission == "optional":
                    optional_providers = frozenset(
                        item.plugin_id for item in composition.plugin_requests
                        if item.plugin_kind == "capability_provider" and not item.required
                    )
        packages = PackageStartupSelection(
            policy, self.standard_catalog, self.empty_product_catalog,
            requested_plugins, self.base_plugin_id if with_base else None,
            worker, legacy_disabled, factory, legacy_materializer, custom_composition, admission_pending,
            optional_providers,
        )
        mounts = WorkspaceCapabilityMounts.read(
            self.capability_bindings, partial(self.read_mount, workspace_services.settings_manager),
        )
        return AdmittedWorkspaceStartup(
            packages, composition, invocation, workspace_services, host, tools_mode, kernel_prompt, mounts,
            self.configuration_plugin_id, transcript, resume, self.composition_evidence, authority, agent_inputs,
        )
