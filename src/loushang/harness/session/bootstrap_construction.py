"""Agent and Product session construction contracts."""

from __future__ import annotations

import hashlib
import secrets
import threading
import time
from collections.abc import (
    Callable,
    Collection,
    Iterable,
    Iterator,
    Mapping,
    Sequence,
)
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from functools import partial
from operator import methodcaller
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    Generic,
    Protocol,
    TypedDict,
    TypeVar,
    Unpack,
    cast,
)

from loushang.ai.model import (
    Model,
    available_thinking_levels,
    validate_reasoning_request,
)
from loushang.ai.model.selection import ModelSelection
from loushang.foundation.host_environment import (
    LocalHostEnvironmentProbe,
)
from loushang.harness.approval.ports import approval_actor_id
from loushang.harness.authorization import (
    EffectiveExecutionProfile,
    constrain_execution_profile,
)
from loushang.harness.authorization.execution_profile import WorkspaceExecutionSelection
from loushang.harness.bootstrap import (
    StandardExtensionRuntime,
    create_standard_resource_bootstrap_runtime,
    register_resource_extension_tools,
)
from loushang.harness.capabilities import StagedResourceCompositionCandidate
from loushang.harness.capabilities.consumer_requirements import (
    ProductCompositionCompilation,
)
from loushang.harness.capabilities.packs import CapabilityPackComposer
from loushang.harness.capabilities.prompt import PromptSectionComposer
from loushang.harness.capabilities.prompt_assembly import assemble_prompt
from loushang.harness.capabilities.tools import (
    ToolSelection,
    normalize_allowed_tool_names,
)
from loushang.harness.capabilities.workspace_provider import (
    workspace_capability_provider_binding,
    workspace_profile_binding_fingerprint,
)
from loushang.harness.diagnostics.service import DiagnosticsService
from loushang.harness.diagnostics.types import DiagnosticDraft
from loushang.harness.package_product._application_runtime import (
    ProductWorkspaceWitness,
    bind_product_workspace_witness,
    is_explicit_worker_plugin_id,
)
from loushang.harness.package_product._selected_plugin_revisions import (
    FencedResourceCompilers,
    FencedSelectedResourceInputs,
    ProductAdmissionFailure,
    ProductBaseSelectionEvidence,
    ProductCatalogSelection,
    capture_catalog_base_selection,
    capture_enabled_plugin_recheck,
    observe_requested_plugins,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PackageProductSelectedPluginManifestV1,
    _WorkerProductRuntimeFactorySelection,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductPluginDesiredSelectionV1,
    PackageProductRuntimeBindingV1,
    PackageProductRuntimeFactoryPort,
    PackageProductRuntimeRequestV1,
    activate_package_product_runtime,
)
from loushang.harness.resource_catalog.bootstrap_projection import (
    ResourceCatalogAdmissionError,
    _InstalledResourceCompilation,
)
from loushang.harness.resources._catalog_input_receipt import (
    ResourceCatalogInputReceipt,
)
from loushang.harness.resources.activation import (
    ResourceActivation,
    SkillActivationRuntime,
)
from loushang.harness.resources.loader import ResourceLoader
from loushang.harness.resources.packages.catalog_diagnostics import (
    record_package_lockfile_diagnostics,
)
from loushang.harness.resources.packages.materializer import (
    GitPackageMaterializerBackend,
    PackageMaterializer,
    resolve_session_package_install_root,
)
from loushang.harness.resources.packages.product_contract import (
    PackageProductLifecycleInventoryPort,
    PackageProductLifecycleMode,
    PackageProductLifecycleOperationPort,
)
from loushang.harness.resources.packages.roots import SelectedPluginPackageInput
from loushang.harness.resources.types import ResourceBundle
from loushang.harness.resume_effects import ResumeEffectParentContextV1
from loushang.harness.runtime import ResolvedRuntimeProfile
from loushang.harness.runtime.registration import RegistrationLease
from loushang.harness.sandbox.authorization import select_session_workspace_profiles
from loushang.harness.session._cleanup import (
    CleanupStep,
    ExplicitTemporaryDirectory,
    get_session_construction_cleanup,
    guard_session_construction_handoff,
    retain_session_construction_failure,
    run_cleanup_steps,
)
from loushang.harness.session._resume_continuation import _ResumeBootstrapWriter
from loushang.harness.session.bootstrap_configuration import (
    CatalogBootstrapProjectionPreparer,
    ExtensionFlagValues,
    SourceIdentityCheck,
    StandardAgentSessionConfigurationRequest,
    StandardAgentSessionConfigurationResult,
    StandardAgentSessionConfigurationRuntime,
)
from loushang.harness.session.bootstrap_services import (
    AgentSessionServices,
    BootstrapServices,
    _AcquireDirectSessionFactory,
    _apply_service_skill_discovery_depth,
    _AttachedWorkspaceExecutionRoots,
    _OrdinaryManagerT,
    construct_ordinary_agent_session,
    create_standard_agent_bootstrap_services,
    prepare_agent_session_services,
)
from loushang.harness.session.bootstrap_services import (
    configure_session_skill_discovery as configure_session_skill_discovery,
)
from loushang.harness.session.bootstrap_utils import (
    NoToolsMode,
    _BasePluginStartupProfile,
    _WorkspaceToolBase,
    initial_workspace_tool_names,
    normalize_no_tools,
    resolve_base_system_prompt,
    resolve_initial_active_tool_names,
    workspace_default_tool_profile,
)
from loushang.harness.session.composition_evidence import (
    CompositionStartupEvidence,
    ResumeCapabilityStartup,
    WorkspaceCapabilityMounts,
    WorkspaceCapabilityStartup,
    _CompositionSetPlanRecord,
    select_workspace_capability_startup,
)
from loushang.harness.session.cwd_audit import CwdBoundServicesAudit
from loushang.harness.session.extension_profiles import (
    SessionExtensionProfileResolution,
    prepare_session_resource_candidate,
)
from loushang.harness.session.footer import FooterDataProvider
from loushang.harness.session.legacy_side_question import (
    LegacySideQuestionBinding,
    bind_legacy_side_question,
)
from loushang.harness.session.model_resolution import (
    record_default_model_unavailable,
    resolve_session_model,
    scoped_models_from_patterns,
)
from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
    _PublishedCapabilityComposition,
    share_startup_cleanup,
)
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry
from loushang.harness.tools.workspace.selection import registered_tool_names
from loushang.harness.workspace.exec import ExecService
from loushang.harness.workspace.operations import LOCAL_TOOL_OPERATIONS

if TYPE_CHECKING:
    from loushang.agent.types import ThinkingLevel
    from loushang.ai.api_registry import APIRegistry
    from loushang.ai.model.registry import ModelRegistry
    from loushang.ai.prepared_request import PreparedRequestLimits
    from loushang.foundation.host_environment import (
        HostEnvironment,
    )
    from loushang.harness.approval import InteractiveApprovalResolver
    from loushang.harness.authorization import ExecutionProfileProvider
    from loushang.harness.capabilities.component_host import CapabilityComponentHost
    from loushang.harness.capabilities.provider_binding import (
        CapabilityBundleProviderBinding,
    )
    from loushang.harness.capabilities.tool_profiles import DefaultToolProfileSnapshot
    from loushang.harness.config.agent import CapabilityMountMode, SettingsManager
    from loushang.harness.conversation import ConversationHeader
    from loushang.harness.extensions.context import SessionStartEvent
    from loushang.harness.model_catalog import ModelCatalog
    from loushang.harness.multiagent import (
        AgentTypeRegistry,
        DelegatedExecutionProfile,
        WorkspaceLeasePort,
    )
    from loushang.harness.package_product._coding_package_layout import (
        CodingPluginLifecycleStateLayout,
    )
    from loushang.harness.package_product._selected_plugin_revisions import (
        ProductSessionSelection,
    )
    from loushang.harness.permissions import PermissionProfileSnapshot
    from loushang.harness.policy import PolicyEvaluator
    from loushang.harness.resource_catalog._loader_inputs import (
        _CatalogSourcePolicy as _ResourceCatalogSourcePolicy,
    )
    from loushang.harness.resource_catalog.bootstrap_projection import (
        ResourceCatalogBootstrapResult,
    )
    from loushang.harness.resource_catalog.product_inputs import (
        InitialResourceCatalogProductAdapter,
    )
    from loushang.harness.resource_catalog.session_bootstrap import (
        InitialSessionResourceCatalogBootstrap,
    )
    from loushang.harness.sandbox.runtime import SandboxExecutionRuntime
    from loushang.harness.session._product_composition._constants import (
        _BasePluginStartupOptions,
    )
    from loushang.harness.session._resume_continuation import ResumeBootstrapAdmission
    from loushang.harness.session.agent_product import (
        AgentProductSession,
        BranchSummaryExecutor,
        FooterDataPort,
        ResourceCatalogRefreshBootstrapFactory,
        WorkerSymbolQueryToolExecution,
    )
    from loushang.harness.session.capability_composition_inputs import (
        SessionCapabilityCompositionInputs,
        SessionCapabilityOwnerGenerationBinding,
    )
    from loushang.harness.session.command_controller import (
        SessionCommandGenerationRegistry,
    )
    from loushang.harness.session.composition import (
        ProductCompactionExecutor,
        _CompactionAgent,
    )
    from loushang.harness.session.multiagent import SessionSubagentFactory
    from loushang.harness.session.plugin_lifecycle._publication import (
        _OwnerPublicationHooks,
    )
    from loushang.harness.session.product_composition_assembly import (
        CatalogPackageCompiler,
        ProductCompositionAssemblyRequest,
        ProductPluginPlanSeed,
        ProductPluginSelectionSeed,
        ProductWorkspaceBaseSession,
        _PreparedCapabilityComposition,
        _PreparedSessionInputs,
        _WorkerOrdinarySessionBindingMethods,
    )
    from loushang.harness.session.product_composition_assembly import (
        OrdinaryWorkerSessionPreparation as OrdinaryWorkerSessionPreparation,
    )
    from loushang.harness.session.resource_refresh import ExtensionDeclarationPreflight
    from loushang.harness.session.resource_refresh_gate import (
        ResourceCatalogRefreshGatePort,
    )
    from loushang.harness.session.subagent import (
        ChildSessionRuntime,
        _InstallRootMultiagent,
    )
    from loushang.harness.session.tool_owner_binding import (
        DeferredToolRegistrationSlot,
        PreparedOwnerBindings,
        SessionCapabilityToolPack,
        _BindBasePacks,
        _DeferredSessionCapabilityGeneration,
    )
    from loushang.harness.tools.process_hosting import (
        ProcessAuditSink,
        ProcessLauncherBinder,
    )
    from loushang.harness.transcript import CompactionPreparation
    from loushang.harness.transcript.summarization import (
        TranscriptSummaryRuntime,
    )
    from loushang.harness.workspace.exec import ExecCaptureFactory
    from loushang.harness.workspace.operations import ToolOperations
    from loushang.harness.workspace.process._lsp_model import LspServerDefinition
    from loushang.harness.workspace.process.language_server_discovery import (
        LspCatalogSnapshot,
        WorkspaceLanguageServerDiscovery,
        _BuildSessionConfiguration,
    )


class _RootOwnedResourceHandles(Protocol):
    skill_activation: SkillActivationRuntime
    prompt_section_composer: PromptSectionComposer
    tool_pack_composer: CapabilityPackComposer

    def activate_resources(self, bundle: ResourceBundle) -> ResourceActivation: ...

    def dispose(self) -> None: ...


AgentT = TypeVar("AgentT")
SessionT = TypeVar("SessionT")
BundleT = TypeVar("BundleT")
RegistryT = TypeVar("RegistryT")
StandardExtensionT = TypeVar("StandardExtensionT", bound=StandardExtensionRuntime)
ConstructionDiagnosticT = TypeVar("ConstructionDiagnosticT")
PackageProductCatalogBootstrapProjectionPreparer = Callable[
    [ResourceLoader, Path, PackageProductRuntimeBindingV1], ResourceBundle
]


def _record_drafts(
    diagnostics_service: DiagnosticsService,
    diagnostics: Sequence[DiagnosticDraft],
    *,
    session_id: str,
) -> None:
    diagnostics_service.record_drafts(
        diagnostics,
        phase="resource_loading",
        source="bootstrap",
        session_id=session_id,
    )


def select_startup_tool_exec_service(
    exec_service: ExecService | None,
    *,
    has_bound_base_session: bool,
    sandbox_active: Callable[[], bool],
) -> ExecService | None:
    """Use ambient Tool execution only until the selected base pack owns it."""
    if has_bound_base_session:
        return None
    if sandbox_active() or getattr(exec_service, "execution_profile", None) is not None:
        return exec_service
    return None


def prepare_startup_tool_registry(
    registry: RegistryT | None,
    tools: Sequence[ToolDefinition] | None,
    registry_factory: Callable[[], RegistryT],
    register_tool: Callable[[RegistryT, ToolDefinition], object],
    *,
    create: bool,
    clone: Callable[[RegistryT], RegistryT] | None = None,
) -> RegistryT | None:
    """Isolate a supplied registry or stage the initial Tools in order."""
    if registry is not None:
        return clone(registry) if clone is not None else registry
    if create:
        registry = registry_factory()
        for tool in tools or ():
            register_tool(registry, tool)
    return registry


@dataclass(frozen=True, slots=True)
class RootSessionStartupTools:
    registry: WorkspaceToolRegistry | None
    construction_tools: list[ToolDefinition] | None
    agent_types: AgentTypeRegistry | None
    register_subagent_tools: bool
    append_system_prompt: tuple[str, ...]


def prepare_root_session_startup_tools(
    *,
    registry: WorkspaceToolRegistry | None,
    tools: list[ToolDefinition] | None,
    allowed_tools: Sequence[str] | ToolSelection | None,
    no_tools: NoToolsMode | None,
    capability_plugins_enabled: bool,
    append_system_prompt: Sequence[str] | None,
    load_subagents: Callable[
        [], tuple[AgentTypeRegistry, Callable[[AgentTypeRegistry], str]]
    ] | None = None,
) -> RootSessionStartupTools:
    """Stage one matching Tool registry, collaboration prompt and root registration."""
    prompts = tuple(append_system_prompt or ())
    agent_types = None
    register_subagent_tools = False
    if load_subagents is not None:
        agent_types, describe_tools = load_subagents()
        register_subagent_tools = allowed_tools is ToolSelection.ALL and no_tools is None
        if register_subagent_tools:
            prompts = (*prompts, describe_tools(agent_types))
    isolate = capability_plugins_enabled or register_subagent_tools
    session_registry = prepare_startup_tool_registry(
        registry, tools, WorkspaceToolRegistry, WorkspaceToolRegistry.register_tool,
        create=capability_plugins_enabled,
        clone=(lambda current: current.copy()) if isolate else None,
    )
    return RootSessionStartupTools(
        registry=session_registry,
        construction_tools=None if registry is None and session_registry is not None else tools,
        agent_types=agent_types,
        register_subagent_tools=register_subagent_tools,
        append_system_prompt=prompts,
    )


@dataclass(frozen=True)
class AgentBootstrapRequest:
    """Neutral values needed to construct one Agent instance."""

    session_id: str
    system_prompt: str
    thinking_level: object
    model: object | None
    convert_to_llm: Callable[..., object]
    steering_mode: object
    follow_up_mode: object
    thinking_budgets: object
    max_retry_delay_ms: int | None
    stream_fn: Callable[..., object] | None = None
    restore_history: bool = False


class AgentBootstrapRuntime(Generic[AgentT, SessionT]):
    """Construct an Agent, then let the Product create its session facade."""

    def construct(
        self,
        request: AgentBootstrapRequest,
        *,
        agent_factory: Callable[..., AgentT],
        session_factory: Callable[[AgentT], SessionT],
    ) -> SessionT:
        initial_state: dict[str, object] = {
            "system_prompt": request.system_prompt,
            "thinking_level": request.thinking_level,
            "tools": [],
        }
        if request.model is not None:
            initial_state["model"] = request.model

        agent_kwargs: dict[str, object] = {
            "initial_state": initial_state,
            "session_id": request.session_id,
            "convert_to_llm": request.convert_to_llm,
            "steering_mode": request.steering_mode,
            "follow_up_mode": request.follow_up_mode,
            "thinking_budgets": request.thinking_budgets,
            "max_retry_delay_ms": request.max_retry_delay_ms,
        }
        if request.stream_fn is not None:
            agent_kwargs["stream_fn"] = request.stream_fn

        if request.restore_history:
            from loushang.ai.options import CallOptions

            # An interrupted transcript can have unmatched tool calls.
            agent_kwargs["call_options"] = CallOptions(pairing_mode="repair")

        agent = agent_factory(**agent_kwargs)
        setattr(agent, "session_id", request.session_id)
        return session_factory(agent)


@dataclass(frozen=True)
class AgentSessionConstructionRequest(Generic[BundleT, RegistryT]):
    """Inputs for the shared tool and Agent construction pipeline."""

    session_id: str
    base_prompt: str
    resolved_prompt: str
    thinking_level: object
    model: object | None
    convert_to_llm: Callable[..., object]
    steering_mode: object
    follow_up_mode: object
    thinking_budgets: object
    max_retry_delay_ms: int | None
    stream_fn: Callable[..., object] | None
    resource_bundle: BundleT
    tools: Sequence[ToolDefinition] | None
    tool_registry: RegistryT | None
    allowed_tool_names: Sequence[str] | ToolSelection | None
    active_tool_names: Sequence[str] | None
    no_tools_mode: NoToolsMode | None
    restore_history: bool = False


class AgentSessionConstructionRuntime(
    Generic[AgentT, SessionT, BundleT, RegistryT, ConstructionDiagnosticT]
):
    """Compose shared tool registration and Agent construction steps."""

    def construct(
        self,
        request: AgentSessionConstructionRequest[BundleT, RegistryT],
        *,
        agent_factory: Callable[..., AgentT],
        register_extension_tools: Callable[
            [BundleT, RegistryT | None],
            tuple[
                BundleT,
                RegistryT | None,
                Sequence[ConstructionDiagnosticT],
            ],
        ],
        record_extension_diagnostics: Callable[
            [Sequence[ConstructionDiagnosticT]],
            None,
        ],
        registry_factory: Callable[[], RegistryT],
        register_tool: Callable[[RegistryT, ToolDefinition], object],
        session_factory: Callable[
            [
                AgentT,
                BundleT,
                RegistryT | None,
                list[str] | None,
                str,
                NoToolsMode | None,
            ],
            SessionT,
        ],
    ) -> SessionT:
        allowed_tool_names = normalize_allowed_tool_names(request.allowed_tool_names)
        if request.no_tools_mode == "all":
            allowed_tool_names = frozenset()
        resolved_registry = prepare_startup_tool_registry(
            request.tool_registry, request.tools, registry_factory, register_tool,
            create=request.tool_registry is None and bool(request.tools),
        )

        resource_bundle, resolved_registry, extension_diagnostics = (
            register_extension_tools(request.resource_bundle, resolved_registry)
        )
        record_extension_diagnostics(extension_diagnostics)
        if request.no_tools_mode == "all" and resolved_registry is None:
            resolved_registry = registry_factory()
        resolved_active_tool_names = resolve_initial_active_tool_names(
            active_tool_names=(
                list(request.active_tool_names)
                if request.active_tool_names is not None
                else None
            ),
            allowed_tool_names=allowed_tool_names,
            no_tools_mode=request.no_tools_mode,
            tool_registry=resolved_registry,
        )

        return AgentBootstrapRuntime[AgentT, SessionT]().construct(
            AgentBootstrapRequest(
                session_id=request.session_id,
                system_prompt=request.resolved_prompt,
                thinking_level=request.thinking_level,
                model=request.model,
                convert_to_llm=request.convert_to_llm,
                steering_mode=request.steering_mode,
                follow_up_mode=request.follow_up_mode,
                thinking_budgets=request.thinking_budgets,
                max_retry_delay_ms=request.max_retry_delay_ms,
                stream_fn=request.stream_fn,
                restore_history=request.restore_history,
            ),
            agent_factory=agent_factory,
            session_factory=lambda agent: session_factory(
                agent,
                resource_bundle,
                resolved_registry,
                resolved_active_tool_names,
                request.base_prompt,
                request.no_tools_mode,
            ),
        )


@dataclass(frozen=True)
class AgentProductConstructionPorts(Generic[StandardExtensionT]):
    """Product callbacks around the standard configured Agent construction."""

    activate_resources: Callable[[ResourceBundle], ResourceActivation]
    prompt_section_composer: PromptSectionComposer
    tool_pack_composer: CapabilityPackComposer
    list_tool_definitions: Callable[
        [StandardExtensionT],
        Sequence[ToolDefinition],
    ]
    get_tool_source_info: Callable[[StandardExtensionT, str], object | None]
    dispose_capabilities: Callable[[], None]


@dataclass(frozen=True)
class AgentProductConstructionRequest(Generic[AgentT, SessionT, StandardExtensionT]):
    configuration: StandardAgentSessionConfigurationRequest[StandardExtensionT]
    ports: AgentProductConstructionPorts[StandardExtensionT]
    default_system_prompt: str
    explicit_system_prompt: str | None
    append_system_prompt: Sequence[str]
    model: Model | ModelSelection | None
    thinking_level: object
    tools: Sequence[ToolDefinition] | None
    tool_registry: WorkspaceToolRegistry | None
    allowed_tool_names: Sequence[str] | ToolSelection | None
    active_tool_names: Sequence[str] | None
    no_tools: NoToolsMode | bool | None
    stream_fn: Callable[..., object] | None
    convert_to_llm: Callable[..., object]
    agent_factory: Callable[..., AgentT]
    session_factory: Callable[
        [
            AgentT,
            ResourceBundle,
            StandardExtensionT,
            WorkspaceToolRegistry | None,
            list[str] | None,
            str,
            NoToolsMode | None,
            PackageProductLifecycleOperationPort | None,
            PackageProductLifecycleInventoryPort | None,
            PackageProductLifecycleMode,
        ],
        SessionT,
    ]
    on_default_model_unavailable: Callable[[ModelSelection, Exception, str], None]
    set_scoped_models: Callable[[SessionT, list[dict[str, object]]], None]
    product_tool_pack_id: str = "product.registry"
    extension_tool_pack_id: str = "product.extensions"
    use_default_model: bool = True
    restore_history: bool = False


@dataclass(frozen=True)
class AgentProductConstructionResult(Generic[SessionT, StandardExtensionT]):
    session: SessionT
    configuration: StandardAgentSessionConfigurationResult[StandardExtensionT]


class AgentProductConstructionRuntime(Generic[AgentT, SessionT, StandardExtensionT]):
    """Compose existing configuration, prompt, model, tool, and Agent owners."""

    def construct(
        self,
        request: AgentProductConstructionRequest[
            AgentT,
            SessionT,
            StandardExtensionT,
        ],
    ) -> AgentProductConstructionResult[SessionT, StandardExtensionT]:
        session: SessionT | None = None
        try:
            configuration = StandardAgentSessionConfigurationRuntime[
                StandardExtensionT
            ]().configure(request.configuration)
            resource_bundle = configuration.resource_bundle
            extension_runtime = configuration.extension_runtime
            settings = request.configuration.settings
            base_prompt = resolve_base_system_prompt(
                explicit_prompt=request.explicit_system_prompt,
                resource_loader=request.configuration.resource_loader,
                configured_prompt=settings.system_prompt,
                default_prompt=request.default_system_prompt,
                append_fragments=request.append_system_prompt,
            )
            resolved_prompt = assemble_prompt(
                base_prompt=base_prompt,
                resource_bundle=resource_bundle,
                resource_activation=request.ports.activate_resources(resource_bundle),
                prompt_section_composer=request.ports.prompt_section_composer,
            ).system_prompt
            resolved_model = resolve_session_model(
                request.model,
                default_selection=settings.default_model if request.use_default_model else None,
                build_model=request.configuration.model_registry.build_model,
                endpoint_lookup=(
                    request.configuration.model_registry.ai_registry.get_endpoint
                ),
                on_default_unavailable=request.on_default_model_unavailable,
            )

            level = request.thinking_level
            if resolved_model is not None:
                if level is None:
                    configured_level = settings.thinking_level
                    if configured_level in available_thinking_levels(resolved_model):
                        level = configured_level
                elif isinstance(level, str):
                    validate_reasoning_request(
                        resolved_model,
                        enabled=level != "off",
                        effort=None if level == "off" else level,
                    )

            def register_extension_tools(
                bundle: ResourceBundle,
                registry: WorkspaceToolRegistry | None,
            ) -> tuple[
                ResourceBundle,
                WorkspaceToolRegistry | None,
                Sequence[DiagnosticDraft],
            ]:
                return register_resource_extension_tools(
                    extension_runtime=extension_runtime,
                    resource_bundle=bundle,
                    tool_registry=registry,
                    pack_composer=request.ports.tool_pack_composer,
                    list_tool_definitions=request.ports.list_tool_definitions,
                    get_tool_source_info=request.ports.get_tool_source_info,
                    product_pack_id=request.product_tool_pack_id,
                    extension_pack_id=request.extension_tool_pack_id,
                )

            session = AgentSessionConstructionRuntime[
                AgentT,
                SessionT,
                ResourceBundle,
                WorkspaceToolRegistry,
                DiagnosticDraft,
            ]().construct(
                AgentSessionConstructionRequest(
                    session_id=request.configuration.session_id,
                    base_prompt=base_prompt,
                    resolved_prompt=resolved_prompt,
                    thinking_level=level,
                    model=resolved_model,
                    convert_to_llm=request.convert_to_llm,
                    steering_mode=settings.steering_mode,
                    follow_up_mode=settings.follow_up_mode,
                    thinking_budgets=settings.thinking_budgets,
                    max_retry_delay_ms=settings.retry.provider_max_retry_delay_ms,
                    stream_fn=request.stream_fn,
                    resource_bundle=resource_bundle,
                    tools=request.tools,
                    tool_registry=request.tool_registry,
                    allowed_tool_names=request.allowed_tool_names,
                    active_tool_names=request.active_tool_names,
                    no_tools_mode=normalize_no_tools(request.no_tools),
                    restore_history=request.restore_history,
                ),
                agent_factory=request.agent_factory,
                register_extension_tools=register_extension_tools,
                record_extension_diagnostics=lambda diagnostics: _record_drafts(
                    request.configuration.diagnostics_service,
                    diagnostics,
                    session_id=request.configuration.session_id,
                ),
                registry_factory=WorkspaceToolRegistry,
                register_tool=WorkspaceToolRegistry.register_tool,
                session_factory=lambda agent, bundle, registry, active, prompt, mode: (
                    request.session_factory(
                        agent,
                        bundle,
                        extension_runtime,
                        registry,
                        active,
                        prompt,
                        mode,
                        request.configuration.package_product_lifecycle,
                        request.configuration.package_product_inventory,
                        request.configuration.package_product_lifecycle_mode,
                    )
                ),
            )
            scoped_models = scoped_models_from_patterns(
                settings.enabled_models,
                resolve_model=request.configuration.model_registry.get_model,
            )
            if scoped_models:
                request.set_scoped_models(session, scoped_models)
            return AgentProductConstructionResult(
                session=session,
                configuration=configuration,
            )
        except BaseException as error:
            if session is not None:
                from loushang.harness.session.agent_product import AgentProductSession

                if issubclass(type(session), AgentProductSession):
                    failure = retain_session_construction_failure(
                        error, cast(AgentProductSession, session)
                    )
                    if failure is error:
                        raise
                    raise failure from error
            if issubclass(type(error), Exception):
                request.ports.dispose_capabilities()
            raise


@dataclass(frozen=True, slots=True)
class AgentProductSessionCompletion(Generic[SessionT]):
    """Defer product wiring until the constructed Session owns its runtime."""

    session: SessionT
    finish: Callable[[], None]


_ServiceSourcePolicyT = TypeVar("_ServiceSourcePolicyT", bound="_ResourceCatalogSourcePolicy")


class _OpenWorkspaceSettings(Protocol):
    def __call__(
        self, workspace: Path, /, *,
        global_settings_path: str | Path | None = None,
        project_settings_path: str | Path | None = None,
    ) -> SettingsManager: ...


@dataclass(frozen=True)
class AgentProductConstructionBinding(Generic[AgentT, SessionT, StandardExtensionT]):
    """Compile Product policy onto the existing construction runtime."""

    default_system_prompt: str
    bind_capabilities: Callable[[], StagedResourceCompositionCandidate]
    create_extension_runtime: Callable[[ResourceBundle], StandardExtensionT]
    source_identity_check: SourceIdentityCheck
    list_tool_definitions: Callable[
        [StandardExtensionT],
        Sequence[ToolDefinition],
    ]
    get_tool_source_info: Callable[[StandardExtensionT, str], object | None]
    product_id: str | None = None
    product_tool_pack_id: str = "product.registry"
    extension_tool_pack_id: str = "product.extensions"
    bind_session_side_question: (
        Callable[[StandardExtensionT], LegacySideQuestionBinding] | None
    ) = None
    resolve_session_capability_profile: (
        Callable[
            [StandardExtensionT],
            ResolvedRuntimeProfile | SessionExtensionProfileResolution,
        ] | None
    ) = None

    def prepare_standard_agent_session_services(
        self,
        *,
        cwd: str | Path,
        services: BootstrapServices | None = None,
        resource_loader_factory: Callable[[], ResourceLoader],
        open_workspace_settings: Callable[[Path], SettingsManager] | _OpenWorkspaceSettings,
        ai_model_registry: ModelRegistry | None = None,
        resource_loader: ResourceLoader | None = None,
        settings_manager: SettingsManager | None = None,
        exec_service: ExecService | None = None,
        default_model: ModelSelection | None = None,
        thinking_level: ThinkingLevel | None = None,
        system_prompt: str = "",
        global_settings_path: str | Path | None = None,
        project_settings_path: str | Path | None = None,
        resource_loader_options: Mapping[str, object] | None = None,
        extension_flag_values: ExtensionFlagValues | None = None,
        resources_admitted: bool = False,
        admission_failure: ProductAdmissionFailure,
        prepare_catalog: Callable[..., tuple[object, ResourceCatalogBootstrapResult]],
        source_policy: _ResourceCatalogSourcePolicy | None = None,
        resource_catalog_source_policy: _ServiceSourcePolicyT | None = None,
        resolve_source_policy: Callable[[_ServiceSourcePolicyT | None], _ResourceCatalogSourcePolicy] | None = None,
    ) -> AgentSessionServices:
        """Prepare cwd-bound services and preview the admitted Catalog for Extensions."""
        if resolve_source_policy is not None:
            source_policy = resolve_source_policy(resource_catalog_source_policy)
        if source_policy is not None:
            resources_admitted = (
                source_policy.include_native_resources
                or source_policy.include_package_resources
                or source_policy.include_embedded_resources
            )
            prepare_catalog = partial(prepare_catalog, source_policy=source_policy)

        open_settings = open_workspace_settings
        if global_settings_path is not None or project_settings_path is not None:
            open_settings = partial(
                cast("_OpenWorkspaceSettings", open_workspace_settings),
                global_settings_path=global_settings_path,
                project_settings_path=project_settings_path,
            )

        def create(resolved_cwd: Path) -> BootstrapServices:
            created = create_standard_agent_bootstrap_services(
                resource_loader_factory=resource_loader_factory,
                ai_model_registry=ai_model_registry,
                resource_loader=resource_loader,
                settings_manager=settings_manager,
                open_settings=partial(open_settings, resolved_cwd),
                exec_service=exec_service,
                default_model=default_model,
                thinking_level=thinking_level,
                system_prompt=system_prompt,
            )
            _apply_service_skill_discovery_depth(created)
            return created

        if services is not None:
            # Existing callers observe the depth update even on a rejected override.
            _apply_service_skill_discovery_depth(services)
        return prepare_agent_session_services(
            cwd=cwd, services=services, create_services=create,
            service_overrides={
                "ai_model_registry": ai_model_registry, "resource_loader": resource_loader,
                "settings_manager": settings_manager, "exec_service": exec_service,
                "default_model": default_model,
            },
            build_resource_bootstrap=lambda bound: create_standard_resource_bootstrap_runtime(
                create_extension_runtime=self.create_extension_runtime,
                diagnostics_service=bound.diagnostics_service,
            ),
            get_resource_loader=lambda bound: bound.resource_loader,
            resource_loader_options=resource_loader_options,
            configure_resource_loader=lambda loader, options: loader.set_runtime_options(**dict(options)),
            prepare_catalog_projection=partial(
                prepare_services_catalog_preview, resources_admitted=resources_admitted,
                admission_failure=admission_failure, prepare_catalog=prepare_catalog,
            ),
            extension_flag_values=extension_flag_values,
        )

    def construct(
        self,
        *,
        services: BootstrapServices,
        package_materializer: PackageMaterializer | None,
        package_product_lifecycle: PackageProductLifecycleOperationPort | None = None,
        package_product_inventory: PackageProductLifecycleInventoryPort | None = None,
        package_product_lifecycle_mode: PackageProductLifecycleMode = "legacy",
        package_product_runtime_factory: PackageProductRuntimeFactoryPort | None = None,
        session_id: str,
        package_product_workspace: Path | None = None,
        cwd: str,
        extension_flag_values: ExtensionFlagValues | None,
        catalog_authoritative: bool = False,
        prepare_catalog_bootstrap_projection: (
            CatalogBootstrapProjectionPreparer | None
        ) = None,
        prepare_package_product_catalog_bootstrap_projection: (
            PackageProductCatalogBootstrapProjectionPreparer | None
        ) = None,
        package_product_catalog_failure: (
            tuple[Callable[[BaseException], None], str] | None
        ) = None,
        selected_plugin_packages: Sequence[SelectedPluginPackageInput] = (),
        explicit_system_prompt: str | None,
        append_system_prompt: Sequence[str],
        model: Model | ModelSelection | None,
        thinking_level: object | None,
        tools: Sequence[ToolDefinition] | None,
        tool_registry: WorkspaceToolRegistry | None,
        allowed_tool_names: Sequence[str] | ToolSelection | None,
        active_tool_names: Sequence[str] | None,
        no_tools: NoToolsMode | bool | None,
        stream_fn: Callable[..., object] | None,
        convert_to_llm: Callable[..., object],
        agent_factory: Callable[..., AgentT],
        session_factory: Callable[
            [
                StagedResourceCompositionCandidate,
                AgentT,
                ResourceBundle,
                StandardExtensionT,
                WorkspaceToolRegistry | None,
                list[str] | None,
                str,
                NoToolsMode | None,
                PackageProductLifecycleOperationPort | None,
                PackageProductLifecycleInventoryPort | None,
                PackageProductLifecycleMode,
            ],
            SessionT | AgentProductSessionCompletion[SessionT],
        ]
        | Callable[
            [
                StagedResourceCompositionCandidate,
                LegacySideQuestionBinding,
                AgentT,
                ResourceBundle,
                StandardExtensionT,
                WorkspaceToolRegistry | None,
                list[str] | None,
                str,
                NoToolsMode | None,
                PackageProductLifecycleOperationPort | None,
                PackageProductLifecycleInventoryPort | None,
                PackageProductLifecycleMode,
            ],
            SessionT | AgentProductSessionCompletion[SessionT],
        ],
        set_scoped_models: Callable[[SessionT, list[dict[str, object]]], None],
        on_default_model_unavailable: Callable[
            [ModelSelection, Exception, str], None
        ] | None = None,
        finish_startup: Callable[[SessionT, CwdBoundServicesAudit], None] | None = None,
        use_default_model: bool = True,
        restore_history: bool = False,
    ) -> AgentProductConstructionResult[SessionT, StandardExtensionT]:
        """Build the canonical request and delegate all execution to its owner."""

        settings = services.settings_manager.get_settings()
        if package_product_runtime_factory is not None and (
            package_product_lifecycle is not None
            or package_product_inventory is not None
            or package_product_lifecycle_mode != "legacy"
        ):
            raise ValueError(
                "Package Product runtime factory cannot be mixed with split bindings"
            )
        if package_product_runtime_factory is not None and self.product_id is None:
            raise ValueError(
                "Package Product identity is required for runtime activation"
            )
        if (
            prepare_package_product_catalog_bootstrap_projection is not None
            and package_product_runtime_factory is None
        ):
            raise ValueError(
                "Package Product Catalog preparation requires an activated runtime"
            )
        bootstrap_capability_runtime = self.bind_capabilities()
        bootstrap_capability_handles = _root_owned_resource_handles(
            bootstrap_capability_runtime
        )
        session_side_question_bindings: list[LegacySideQuestionBinding] = []
        package_runtime: PackageProductRuntimeBindingV1 | None = None
        constructed_session: SessionT | None = None

        def bind_package_runtime(session: SessionT) -> SessionT:
            nonlocal constructed_session
            if package_runtime is not None and package_runtime.on_dispose is not None:
                bind = getattr(session, "_bind_package_product_runtime", None)
                if not callable(bind):
                    raise TypeError("Package Product Session cannot own its runtime")
                bind(package_runtime)
            constructed_session = session
            return session

        def create_session(
            agent: AgentT,
            bundle: ResourceBundle,
            extension_runtime: StandardExtensionT,
            registry: WorkspaceToolRegistry | None,
            active: list[str] | None,
            prompt: str,
            mode: NoToolsMode | None,
            product_lifecycle: PackageProductLifecycleOperationPort | None,
            product_inventory: PackageProductLifecycleInventoryPort | None,
            product_lifecycle_mode: PackageProductLifecycleMode,
        ) -> SessionT:
            factory_prefix: tuple[
                StagedResourceCompositionCandidate | LegacySideQuestionBinding, ...
            ] = (bootstrap_capability_runtime,)
            prepare_side_question = None
            if self.resolve_session_capability_profile is not None:
                resolved = self.resolve_session_capability_profile(extension_runtime)
                if isinstance(resolved, SessionExtensionProfileResolution):
                    prepare_session_resource_candidate(
                        candidate=bootstrap_capability_runtime, resolution=resolved
                    )
                    prepare_side_question = resolved.bind_side_question
                else:
                    bootstrap_capability_runtime.select_final_profile(resolved)
            if self.bind_session_side_question is not None:
                side_question_binding = self.bind_session_side_question(extension_runtime)
            elif prepare_side_question is not None:
                side_question_binding = prepare_side_question()
            else:
                side_question_binding = None
            if side_question_binding is not None:
                session_side_question_bindings.append(side_question_binding)
                factory_prefix += (side_question_binding,)
            elif (
                self.bind_session_side_question is not None
                or prepare_side_question is not None
            ):
                raise AssertionError("Session side-question binding is unavailable")
            factory = cast(
                Callable[..., SessionT | AgentProductSessionCompletion[SessionT]],
                session_factory,
            )
            candidate = factory(
                *factory_prefix,
                agent,
                bundle,
                extension_runtime,
                registry,
                active,
                prompt,
                mode,
                product_lifecycle,
                product_inventory,
                product_lifecycle_mode,
            )
            if not isinstance(candidate, AgentProductSessionCompletion):
                return bind_package_runtime(candidate)

            from loushang.harness.session.agent_product import AgentProductSession

            session = bind_package_runtime(candidate.session)
            if not isinstance(session, AgentProductSession):
                raise TypeError("Product startup completion requires an Agent Product Session")
            with guard_session_construction_handoff(session):
                candidate.finish()
            return session

        try:
            if package_product_runtime_factory is not None:
                assert self.product_id is not None
                package_runtime = activate_package_product_runtime(
                    package_product_runtime_factory,
                    PackageProductRuntimeRequestV1(
                        product_id=self.product_id,
                        session_id=session_id,
                        cwd=str((package_product_workspace or Path(cwd)).resolve(strict=False)),
                    ),
                )
                package_product_lifecycle = package_runtime.lifecycle
                package_product_inventory = package_runtime.inventory
                package_product_lifecycle_mode = package_runtime.mode
            selected_catalog_preparer = prepare_catalog_bootstrap_projection
            if (
                package_runtime is not None
                and prepare_package_product_catalog_bootstrap_projection is not None
            ):
                activated_runtime = package_runtime
                product_catalog_preparer = (
                    prepare_package_product_catalog_bootstrap_projection
                )

                def prepare_selected_product_catalog(
                    loader: ResourceLoader, resolved_cwd: Path
                ) -> ResourceBundle:
                    try:
                        return product_catalog_preparer(
                            loader, resolved_cwd, activated_runtime
                        )
                    except BaseException as error:
                        if package_product_catalog_failure is not None:
                            record_failure, cleanup_label = (
                                package_product_catalog_failure
                            )
                            record_failure(error)
                            run_cleanup_steps(
                                error, ((cleanup_label, activated_runtime.dispose_runtime),)
                            )
                        raise

                selected_catalog_preparer = prepare_selected_product_catalog
            result = AgentProductConstructionRuntime[
                AgentT,
                SessionT,
                StandardExtensionT,
            ]().construct(
                AgentProductConstructionRequest(
                    configuration=StandardAgentSessionConfigurationRequest(
                        settings=settings,
                        settings_manager=services.settings_manager,
                        model_registry=services.model_registry,
                        resource_loader=services.resource_loader,
                        diagnostics_service=services.diagnostics_service,
                        package_materializer=package_materializer,
                        skill_activation_runtime=(
                            bootstrap_capability_handles.skill_activation
                        ),
                        session_id=session_id,
                        cwd=cwd,
                        create_extension_runtime=self.create_extension_runtime,
                        source_identity_check=self.source_identity_check,
                        extension_flag_values=extension_flag_values,
                        catalog_authoritative=catalog_authoritative,
                        prepare_catalog_bootstrap_projection=(
                            selected_catalog_preparer
                        ),
                        selected_plugin_packages=tuple(selected_plugin_packages),
                        package_product_lifecycle=package_product_lifecycle,
                        package_product_inventory=package_product_inventory,
                        package_product_lifecycle_mode=package_product_lifecycle_mode,
                    ),
                    ports=AgentProductConstructionPorts(
                        activate_resources=(
                            bootstrap_capability_handles.activate_resources
                        ),
                        prompt_section_composer=(
                            bootstrap_capability_handles.prompt_section_composer
                        ),
                        tool_pack_composer=(
                            bootstrap_capability_handles.tool_pack_composer
                        ),
                        list_tool_definitions=self.list_tool_definitions,
                        get_tool_source_info=self.get_tool_source_info,
                        dispose_capabilities=bootstrap_capability_handles.dispose,
                    ),
                    default_system_prompt=self.default_system_prompt,
                    explicit_system_prompt=explicit_system_prompt,
                    append_system_prompt=append_system_prompt,
                    model=model,
                    use_default_model=use_default_model,
                    restore_history=restore_history,
                    thinking_level=thinking_level,
                    tools=tools,
                    tool_registry=tool_registry,
                    allowed_tool_names=allowed_tool_names,
                    active_tool_names=active_tool_names,
                    no_tools=no_tools,
                    stream_fn=stream_fn,
                    convert_to_llm=convert_to_llm,
                    agent_factory=agent_factory,
                    session_factory=create_session,
                    on_default_model_unavailable=(
                        on_default_model_unavailable
                        if on_default_model_unavailable is not None
                        else partial(
                            record_default_model_unavailable,
                            diagnostics_service=services.diagnostics_service,
                            session_id=session_id,
                        )
                    ),
                    set_scoped_models=set_scoped_models,
                    product_tool_pack_id=self.product_tool_pack_id,
                    extension_tool_pack_id=self.extension_tool_pack_id,
                )
            )
        except BaseException as error:
            cleanup = get_session_construction_cleanup(error)
            if cleanup is not None and cleanup.owns_session(constructed_session):
                from loushang.harness.session.agent_product import AgentProductSession

                if issubclass(type(constructed_session), AgentProductSession):
                    raise
            def cleanup_steps() -> Iterator[CleanupStep]:
                if package_runtime is not None:
                    yield (
                        "Package Product runtime cleanup",
                        partial(methodcaller("dispose_runtime"), package_runtime),
                    )
                dispose = methodcaller("dispose")
                for binding in reversed(session_side_question_bindings):
                    yield "final Session side-question cleanup", partial(dispose, binding)
                yield "bootstrap capability cleanup", partial(dispose, bootstrap_capability_runtime)

            run_cleanup_steps(error, cleanup_steps())
            raise

        if finish_startup is not None:
            from loushang.harness.session.agent_product import AgentProductSession

            startup_session = result.session
            if not isinstance(startup_session, AgentProductSession):
                raise TypeError("Startup handoff requires an Agent Product Session")
            with guard_session_construction_handoff(startup_session):
                finish_startup(startup_session, result.configuration.cwd_bound_services_audit)
        return result


def _root_owned_resource_handles(
    runtime: StagedResourceCompositionCandidate,
) -> _RootOwnedResourceHandles:
    """Adapt legacy test/Product fakes while canonical code uses narrow handles."""

    factory = getattr(runtime, "_root_owned_handles", None)
    value = factory() if callable(factory) else runtime
    return cast(_RootOwnedResourceHandles, value)


__all__ = [
    "AgentBootstrapRequest",
    "AgentBootstrapRuntime",
    "AgentProductConstructionBinding",
    "AgentProductConstructionPorts",
    "AgentProductConstructionRequest",
    "AgentProductConstructionResult",
    "AgentProductConstructionRuntime",
    "AgentProductSessionCompletion",
    "AgentSessionConstructionRequest",
    "AgentSessionConstructionRuntime",
]


if TYPE_CHECKING:
    from loushang.harness.extensions.agent import ExtensionRunner
    from loushang.harness.extensions.types import LoadedExtension
    from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
        _PreparationFailureCleanup,
    )

class _PreparedStartupPlugin(Protocol):
    state_cleanup: Callable[[], None] | None
    private_state_cleanup: Callable[[], None] | None

    def close(self) -> None: ...


_PreparationT = TypeVar("_PreparationT", bound=_PreparedStartupPlugin)


@contextmanager
def hold_session_construction_resources(
    profile: ResolvedRuntimeProfile,
    *,
    prepare_registrations: Callable[[], PreparedOwnerBindings],
    candidate: StagedResourceCompositionCandidate | None,
    side_question: LegacySideQuestionBinding | None,
    resolve_profile: Callable[[], SessionExtensionProfileResolution] | None,
    worker_tool_lease: Callable[[], RegistrationLease | None],
    capability: _PublishedCapabilityComposition | None,
    base: _PreparedStartupPlugin | None,
    product_label: str,
) -> Iterator[
    tuple[
        StagedResourceCompositionCandidate,
        Callable[[], LegacySideQuestionBinding],
        PreparedOwnerBindings,
    ]
]:
    """Retain prepared bindings from registration through direct Session construction."""
    runtime: StagedResourceCompositionCandidate | None = None
    owned_side_question = None
    try:
        registrations = prepare_registrations()
        resolution = (
            resolve_profile()
            if resolve_profile is not None and (candidate is None or side_question is None)
            else None
        )
        prepared = prepare_session_resource_candidate(
            profile, candidate=candidate, resolution=resolution,
        )
        runtime = prepared

        def bind_side_question() -> LegacySideQuestionBinding:
            nonlocal owned_side_question
            if side_question is not None:
                return side_question
            owned_side_question = (
                resolution.bind_side_question()
                if resolution is not None
                else bind_legacy_side_question(prepared.profile)
            )
            return owned_side_question

        yield prepared, bind_side_question, registrations
    except BaseException as error:
        lease = worker_tool_lease()
        abort = capability.abort_unpublished if capability is not None else None
        close = base.close if base is not None else None
        steps: list[CleanupStep] = []
        if lease is not None:
            rollback = cast("Callable[[], None]", lease.rollback_registration)
            steps.append((f"{product_label} Worker turn Tool admission rollback", rollback))
        if abort is not None:
            steps.append((f"{product_label} Capability Plugin evidence cleanup", abort))
        if close is not None:
            steps.append((f"{product_label} base Plugin evidence cleanup", close))
        if owned_side_question is not None:
            steps.append(("direct Session side-question cleanup", owned_side_question.dispose))
        if candidate is None and runtime is not None:
            steps.append(("direct Session capability cleanup", runtime.dispose))
        run_cleanup_steps(error, steps)
        raise


class _DirectSessionBasePreparation(_PreparedStartupPlugin, Protocol):
    def selected_package_inputs(self) -> tuple[SelectedPluginPackageInput, ...]: ...


_CompactionCapacityProbe = Callable[["CompactionPreparation", object, "PreparedRequestLimits | None"], bool]


class _PreparedSessionManager(Protocol):
    def get_cwd(self) -> str: ...

    def get_header(self) -> ConversationHeader: ...


class SessionCompositionExtension(Protocol):
    """Extend the prepared Product inputs inside startup custody."""

    def __call__(
        self, inputs: SessionCapabilityCompositionInputs, /
    ) -> tuple[SessionCapabilityCompositionInputs, CapabilityComponentHost]: ...


class PreparedAgentSessionOptions(TypedDict, total=False):
    """Optional shared inputs for a Session prepared under startup custody."""

    initial_model_override: Model | None
    use_default_model: bool
    settings_manager: SettingsManager | None
    model_registry: ModelCatalog | None
    resource_loader: ResourceLoader | None
    resource_bundle: ResourceBundle | None
    extension_runner: ExtensionRunner | None
    tool_registry: WorkspaceToolRegistry | None
    allowed_tool_names: list[str] | ToolSelection | None
    active_tool_names: list[str] | None
    default_activate_new_tools: bool | None
    show_empty_tool_prompt: bool
    base_prompt: str | None
    diagnostics_service: DiagnosticsService | None
    package_materializer: PackageMaterializer | None
    package_product_lifecycle: PackageProductLifecycleOperationPort | None
    package_product_inventory: PackageProductLifecycleInventoryPort | None
    package_product_lifecycle_mode: PackageProductLifecycleMode
    session_start_event: SessionStartEvent | None
    api_registry: APIRegistry | None
    footer_data_provider: FooterDataPort | None
    exec_service: ExecService | None
    output_capture_factory: ExecCaptureFactory | None
    approval_resolver: InteractiveApprovalResolver | None
    tool_policy_evaluator: PolicyEvaluator | None
    capability_runtime: StagedResourceCompositionCandidate | None
    side_question_binding: LegacySideQuestionBinding | None
    sandbox_runtime: SandboxExecutionRuntime | None
    workspace_capability_binding: CapabilityBundleProviderBinding | None
    initial_resource_catalog_bootstrap: InitialSessionResourceCatalogBootstrap | None
    resource_catalog_refresh_bootstrap_factory: ResourceCatalogRefreshBootstrapFactory | None
    resource_catalog_refresh_lock: ResourceCatalogRefreshGatePort | None


class PreparedAgentSessionInitialization(TypedDict):
    capability_runtime: StagedResourceCompositionCandidate
    side_question_binding: LegacySideQuestionBinding
    execute_compaction: ProductCompactionExecutor
    execute_branch_summary: BranchSummaryExecutor
    single_call_capacity_probe: _CompactionCapacityProbe
    footer_data_provider: FooterDataPort
    default_tool_profile: DefaultToolProfileSnapshot
    selected_plugin_packages: tuple[SelectedPluginPackageInput, ...]
    tool_exec_service: ExecService | None
    capability_composition_inputs: SessionCapabilityCompositionInputs | None
    capability_component_host: CapabilityComponentHost | None
    extension_declaration_preflight: ExtensionDeclarationPreflight | None
    capability_owner_generation_bindings: tuple[SessionCapabilityOwnerGenerationBinding, ...]
    command_generation_registry: SessionCommandGenerationRegistry | None


class _PreparedAgentSessionInitializer(Protocol):
    def __call__(self, **inputs: Unpack[PreparedAgentSessionInitialization]) -> None: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class PreparedSessionPluginTypes:
    capability: type[_PublishedCapabilityComposition]
    legacy_base: type[object]
    legacy_session: type[object]
    product_base: type[ProductWorkspaceBaseSession[Any]]
    workspace_witness: type[ProductWorkspaceWitness]


_PreparedCatalogPluginsContra = TypeVar("_PreparedCatalogPluginsContra", contravariant=True)
_PreparedManagerContra = TypeVar(
    "_PreparedManagerContra", bound=_PreparedSessionManager, contravariant=True,
)
_PreparedManagerT = TypeVar("_PreparedManagerT", bound=_PreparedSessionManager)


class _BindPreparedOwnerPublications(Protocol[_PreparedManagerContra, _PreparedCatalogPluginsContra]):
    def __call__(
        self, session_manager: _PreparedManagerContra, /, *,
        plugins: _PreparedCatalogPluginsContra, selection: ProductSessionSelection,
    ) -> tuple[_OwnerPublicationHooks, ...]: ...


def initialize_prepared_agent_session(
    session: AgentProductSession,
    initialize: _PreparedAgentSessionInitializer,
    *,
    agent: _CompactionAgent,
    session_manager: _PreparedManagerT,
    construction_options: PreparedAgentSessionOptions,
    plugins: CatalogPreparedSessionPlugins[
        _CatalogSeedSourceT, _CapabilityAssemblyT, _LegacyBaseAssemblyT,
        _ProductBaseAssemblyT, _CatalogWorkerT, _CatalogWorkerToolT, _CatalogDataT,
    ] | None,
    bind_owner_publications: _BindPreparedOwnerPublications[
        _PreparedManagerT, CatalogPreparedSessionPlugins[
            _CatalogSeedSourceT, _CapabilityAssemblyT, _LegacyBaseAssemblyT,
            _ProductBaseAssemblyT, _CatalogWorkerT, _CatalogWorkerToolT, _CatalogDataT,
        ]
    ],
    profile: ResolvedRuntimeProfile,
    resolve_extensions: Callable[[Iterable[LoadedExtension]], SessionExtensionProfileResolution],
    summary_runtime: TranscriptSummaryRuntime,
    prepare_extensions: Callable[[ResolvedRuntimeProfile], ExtensionDeclarationPreflight],
    bind_base_packs: _BindBasePacks,
    base_slot: type[DeferredToolRegistrationSlot],
    capability_packs: Mapping[str, SessionCapabilityToolPack[Any]],
    product_id: str,
    product_label: str,
) -> None:
    """Initialize the admitted graph and registrations under their startup guard."""
    from loushang.harness.session.changelog import read_changelog_for_cwd
    from loushang.harness.session.composition import (
        ConfiguredSessionCompaction,
        sleep_for_retry,
    )
    from loushang.harness.session.product_composition_assembly import (
        admit_prepared_product_session,
        select_prepared_session_inputs,
    )
    from loushang.harness.session.tool_owner_binding import (
        prepare_catalog_owner_bindings,
        select_prepared_capability_tool_packs,
    )

    if plugins is None:
        plugins = CatalogPreparedSessionPlugins()
    plugin_types = session._prepared_plugin_types
    selection: ProductSessionSelection = admit_prepared_product_session(
        plugins=plugins, capability_type=plugin_types.capability,
        legacy_base_type=plugin_types.legacy_base, legacy_session_type=plugin_types.legacy_session,
        product_base_type=plugin_types.product_base, load_worker_preparation=session._load_worker_preparation,
        session_manager=session_manager, construction_options=construction_options,
        workspace_witness_type=plugin_types.workspace_witness, product_id=product_id, product_label=product_label,
    )
    selected_packs = select_prepared_capability_tool_packs(plugins.capabilities, capability_packs)
    session._clear_retired_profile_access()
    publication_hooks = bind_owner_publications(session_manager, plugins=plugins, selection=selection)
    options = construction_options
    extension_runner = options.get("extension_runner")
    sandbox = options.get("sandbox_runtime")
    session._sandbox_runtime = sandbox
    # Values produced under the startup guard take precedence over peer inputs.
    shared_options = {
        name: value for name, value in options.items()
        if name != "sandbox_runtime" and name not in PreparedAgentSessionInitialization.__annotations__
    }
    shared_options.setdefault("allowed_tool_names", ToolSelection.ALL)
    initialize = partial(
        cast(Callable[..., None], initialize), agent=agent, session_manager=session_manager,
        get_changelog=read_changelog_for_cwd, retry_sleep=sleep_for_retry,
        owner_publication_hooks=publication_hooks, **shared_options,
    )
    base_preparation, capabilities = plugins.primary, plugins.capabilities
    legacy_base, product_base, worker = plugins.legacy, plugins.base, plugins.worker
    with hold_session_construction_resources(
        profile,
        prepare_registrations=partial(
            prepare_catalog_owner_bindings,
            plugins=plugins,
            has_catalog_bootstrap=options.get("initial_resource_catalog_bootstrap") is not None,
            bind_base_packs=bind_base_packs,
            base_slot=base_slot,
            capability_packs=selected_packs,
            settings=options.get("settings_manager"),
            diagnostics=options.get("diagnostics_service"),
            product_label=product_label,
        ),
        candidate=options.get("capability_runtime"),
        side_question=options.get("side_question_binding"),
        resolve_profile=(
            lambda: resolve_extensions(extension_runner.active_extensions)
        ) if extension_runner is not None else None,
        worker_tool_lease=lambda: session._worker_turn_tool_lease,
        capability=capabilities,
        base=base_preparation,
        product_label=product_label,
    ) as (runtime, bind_side_question, registrations):
        tool_profile = workspace_default_tool_profile(
            session._startup_tool_defaults,
            product_base.compilation if product_base is not None else base_preparation,
            active=options.get("active_tool_names"), activate_new=options.get("default_activate_new_tools"),
        )
        bound_side_question = bind_side_question()
        compaction = ConfiguredSessionCompaction(
            agent, options.get("settings_manager"),
            summarize=lambda **options: summary_runtime.compact(**options),
            probe=summary_runtime.single_call_capacity,
        )
        inputs = select_prepared_session_inputs(
            worker=worker, capabilities=capabilities, legacy_base=legacy_base, product_base=product_base,
        )
        host = capabilities.component_host if capabilities is not None else None
        if plugins.extend_inputs is not None:
            if inputs is None:
                raise ValueError("Additional Provider requires a Product composition")
            inputs, extra_host = plugins.extend_inputs(inputs)
            if host is None:
                host = extra_host
        initialize(
            capability_runtime=runtime,
            side_question_binding=bound_side_question,
            execute_compaction=compaction.execute,
            execute_branch_summary=lambda entries, **options: summary_runtime.summarize_branch(
                entries, **options,
            ),
            single_call_capacity_probe=compaction.single_call_capacity,
            footer_data_provider=(
                options.get("footer_data_provider")
                or FooterDataProvider(session_manager.get_cwd())
            ),
            default_tool_profile=tool_profile,
            selected_plugin_packages=(
                base_preparation.selected_package_inputs() if base_preparation is not None else ()
            ),
            tool_exec_service=select_startup_tool_exec_service(
                options.get("exec_service"),
                has_bound_base_session=legacy_base is not None or product_base is not None,
                sandbox_active=lambda: sandbox is not None and sandbox.status().state != "disabled",
            ),
            capability_composition_inputs=inputs,
            capability_component_host=host,
            extension_declaration_preflight=(
                prepare_extensions(runtime.profile) if extension_runner is not None else None
            ),
            capability_owner_generation_bindings=registrations.generations,
            command_generation_registry=registrations.command_registry,
        )
        registrations.bind_tool_slots(lambda: session._composition.tool_controller)
        session._stage_worker_query_tool(plugins.worker_tool, worker, product_id=product_id)


def require_catalog_receipt(
    loader: ResourceLoader,
    cwd: Path,
    admission_failure: ProductAdmissionFailure,
    receipt: ResourceCatalogInputReceipt | None = None,
) -> ResourceCatalogInputReceipt:
    if receipt is None:
        try:
            receipt = loader.prepare_catalog_input_receipt(cwd)
        except (AttributeError, RuntimeError) as exc:
            raise admission_failure(("catalog_receipt_unavailable",)) from exc
    if not isinstance(receipt, ResourceCatalogInputReceipt):
        raise admission_failure(("catalog_receipt_unavailable",))
    return receipt


def prepare_services_catalog_preview(
    loader: ResourceLoader,
    cwd: Path,
    *,
    resources_admitted: bool,
    admission_failure: ProductAdmissionFailure,
    prepare_catalog: Callable[..., tuple[object, ResourceCatalogBootstrapResult]],
) -> ResourceBundle:
    """Project the admitted Catalog for Extension flag discovery."""
    if not resources_admitted:
        return ResourceBundle(cwd=cwd)
    scope_id = hashlib.sha256(str(cwd).encode("utf-8")).hexdigest()
    evaluated_at = int(time.time())
    _, projection = prepare_catalog(
        require_catalog_receipt(loader, cwd, admission_failure),
        cwd=cwd,
        session_id=f"services-preview:{scope_id}",
        admission_now=evaluated_at,
    )
    return projection.bundle


_RuntimeT = TypeVar("_RuntimeT", bound="ProcessLauncherBinder")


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


def bind_workspace_execution(
    services: BootstrapServices,
    get_cwd: Callable[[], str],
    *,
    session_id: str,
    writable_workspace: bool,
    allow_host_access: bool,
    hosted_workspace: _AttachedWorkspaceExecutionRoots | None,
    delegated_execution_profile: DelegatedExecutionProfile | None,
    authority_factory: Callable[
        [
            Path,
            EffectiveExecutionProfile,
            EffectiveExecutionProfile,
            Callable[[], PermissionProfileSnapshot],
            Callable[[], tuple[Path, ...]] | None,
        ],
        WorkspaceExecutionSelection,
    ],
    bind_runtime: Callable[..., _RuntimeT],
    operations_factory: Callable[
        [Path, ToolOperations, EffectiveExecutionProfile, ExecutionProfileProvider],
        ToolOperations,
    ],
    policy_evaluator: PolicyEvaluator | None,
    approval_resolver: InteractiveApprovalResolver | None,
    audit_sink: ProcessAuditSink,
    provider_id: str,
    source_id: str,
    fingerprint_namespace: str,
    product_label: str,
) -> tuple[_RuntimeT, CapabilityBundleProviderBinding]:
    """Select and bind one live workspace authority for sandbox, processes and files."""
    from loushang.harness.tools.process_hosting import ProcessExecutionScope

    base_exec_service = services.exec_service or ExecService()
    workspace_root = Path(get_cwd()).resolve()
    settings = services.settings_manager.get_sandbox_settings()
    workspace_profile, ceiling, settings = select_session_workspace_profiles(
        workspace_root,
        settings,
        writable=writable_workspace,
        allow_host_access=allow_host_access,
        attached_roots=hosted_workspace.roots if hosted_workspace is not None else None,
        private_roots=hosted_workspace.private_roots if hosted_workspace is not None else (),
    )
    for profile in (
        getattr(base_exec_service, "execution_profile", None),
        delegated_execution_profile.execution_profile_ceiling
        if delegated_execution_profile is not None
        else None,
    ):
        if profile is None:
            continue
        if not isinstance(profile, EffectiveExecutionProfile):
            raise TypeError(
                f"{product_label} workspace execution ceiling must be an EffectiveExecutionProfile"
            )
        ceiling = constrain_execution_profile(ceiling, profile)
    authority = authority_factory(
        workspace_root,
        workspace_profile,
        ceiling,
        services.settings_manager.get_permission_profile_snapshot,
        hosted_workspace.current_roots if hosted_workspace is not None else None,
    )
    runtime = bind_runtime(
        workspace_root=get_cwd(),
        writable_workspace=writable_workspace,
        settings=settings,
        base_exec_service=base_exec_service,
        diagnostics_service=services.diagnostics_service,
        session_id=session_id,
        execution_profile=authority.ceiling,
        execution_profile_provider=authority,
    )
    if (
        not isinstance(authority, WorkspaceExecutionSelection)
        or ceiling is not authority.ceiling
    ):
        raise TypeError("authorized workspace requires its matching execution authority")
    process_launcher = runtime.bind_process_launcher(
        ProcessExecutionScope(
            policy_evaluator=policy_evaluator,
            approval_resolver=approval_resolver,
            audit_sink=audit_sink,
            execution_profile_ceiling=ceiling,
            execution_profile_provider=authority,
        )
    )
    root = authority.workspace_root
    fingerprint = workspace_profile_binding_fingerprint(ceiling, namespace=fingerprint_namespace)
    return runtime, workspace_capability_provider_binding(
        operations=operations_factory(
            root, LOCAL_TOOL_OPERATIONS, ceiling, authority.for_workspace_operation
        ),
        process_launcher=process_launcher,
        scope_instance_id=f"workspace:{root}",
        binding_input_fingerprint=fingerprint,
        provider_id=provider_id,
        source_id=source_id,
    )


class _ManagedStartupLayout(Protocol):
    def matches_package_materializer(self, materializer: PackageMaterializer) -> bool: ...
    def open_package_materializer(self, materializer_type: type[_MaterializerT]) -> _MaterializerT: ...


class _ManagedStartupLifecycle(Protocol):
    def release_owned_process_startup_lease(self) -> None: ...


class _ManagedStartupSession(Protocol):
    @property
    def persist(self) -> bool: ...

    def get_cwd(self) -> str: ...
    def package_product_workspace(self) -> Path: ...
    def legacy_plugin_workspace(self) -> Path | None: ...


_LayoutT = TypeVar("_LayoutT", bound=_ManagedStartupLayout)
_LayoutCo = TypeVar("_LayoutCo", bound=_ManagedStartupLayout, covariant=True)
_LifecycleT = TypeVar("_LifecycleT", bound=_ManagedStartupLifecycle)
_MaterializerT = TypeVar("_MaterializerT", bound=PackageMaterializer)
_StartupCompositionT = TypeVar("_StartupCompositionT", bound=_CompositionSetPlanRecord[Any, Any])
_StartupCompositionContra = TypeVar(
    "_StartupCompositionContra", bound=_CompositionSetPlanRecord[Any, Any], contravariant=True,
)
_PrimaryT = TypeVar("_PrimaryT")
_PrimaryCo = TypeVar("_PrimaryCo", covariant=True)
_LifecycleContra = TypeVar("_LifecycleContra", bound=_ManagedStartupLifecycle, contravariant=True)
_MaterializerContra = TypeVar("_MaterializerContra", bound=PackageMaterializer, contravariant=True)
_Cleanup = Callable[[], None]
_SESSION_MANAGER_PLUGIN_OWNER_LOCK = threading.Lock()
_SESSION_PLUGIN_HOST_BOOT_ID = secrets.token_hex(16)


class _ResolvePersistentPluginLayout(Protocol[_LayoutCo]):
    def __call__(
        self, workspace: Path, /, *, historical_origin: Path | None,
    ) -> _LayoutCo: ...


def resolve_session_plugin_lifecycle_layout(
    session: _ManagedStartupSession, *,
    resolve: _ResolvePersistentPluginLayout[_LayoutT],
) -> _LayoutT:
    """Resolve the same durable Plugin namespace for startup and compatibility readers."""
    return resolve(
        session.package_product_workspace(),
        historical_origin=session.legacy_plugin_workspace(),
    )

_ManagedRequestT = TypeVar("_ManagedRequestT")
_ManagedRequestCo = TypeVar("_ManagedRequestCo", covariant=True)
_ManagedConfigT = TypeVar("_ManagedConfigT")
_ManagedPreparationT = TypeVar("_ManagedPreparationT")


class _ManagedRequestFactory(Protocol[_ManagedRequestCo]):
    def __call__(
        self, *, clock: Callable[[], int], plugin_ids: frozenset[str],
        product_policy_revision: str = ...,
    ) -> _ManagedRequestCo: ...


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


@dataclass(slots=True)
class PreparationRootCustody(Generic[_PreparationT]):
    """One partial-progress authority for a preparation and its two roots."""

    state_root: ExplicitTemporaryDirectory | None = None
    private_root: ExplicitTemporaryDirectory | None = None
    preparation: _PreparationT | None = None
    started: bool = False

    def begin_once(self, message: str) -> None:
        if self.started:
            raise RuntimeError(message)
        self.started = True

    def prepare_roots(
        self,
        *,
        state_prefix: str | None,
        private_prefix: str | None,
        persistent_root: Callable[[], Path],
    ) -> Path:
        self.state_root = (
            ExplicitTemporaryDirectory(prefix=state_prefix) if state_prefix is not None else None
        )
        self.private_root = (
            ExplicitTemporaryDirectory(prefix=private_prefix)
            if private_prefix is not None
            else None
        )
        return (
            Path(self.state_root.name)
            if self.state_root is not None
            else persistent_root()
        )

    def attach_cleanup(self, preparation: _PreparationT) -> None:
        preparation.state_cleanup = self.state_cleanup
        preparation.private_state_cleanup = self.private_cleanup

    @property
    def state_cleanup(self) -> Callable[[], None] | None:
        return self.state_root.cleanup if self.state_root is not None else None

    @property
    def private_cleanup(self) -> Callable[[], None] | None:
        return self.private_root.cleanup if self.private_root is not None else None

    def cleanup_preparation_sequentially(self) -> None:
        if self.preparation is not None:
            self.preparation.close()
        self.cleanup_roots_sequentially()

    def cleanup_roots_sequentially(self) -> None:
        if self.state_root is not None:
            self.state_root.cleanup()
        if self.private_root is not None:
            self.private_root.cleanup()


_StartupSessionT = TypeVar("_StartupSessionT", bound="AgentProductSession")
_RuntimeResultT = TypeVar("_RuntimeResultT")

class _CatalogBaseCompilation(
    ProductBaseSelectionEvidence, _InstalledResourceCompilation, _WorkspaceToolBase, Protocol,
):
    pass


_CatalogBaseT = TypeVar("_CatalogBaseT", bound=_CatalogBaseCompilation)


class _CatalogDataCompilation(_InstalledResourceCompilation, Protocol):
    @property
    def selected_manifests(self) -> tuple[PackageProductSelectedPluginManifestV1, ...]: ...


class _CatalogSeedSource(_DirectSessionBasePreparation, _WorkspaceToolBase, Protocol):
    @property
    def plan_seed(self) -> ProductPluginPlanSeed: ...

    def resource_plan_seed(self) -> ProductPluginPlanSeed | None: ...



_CatalogSeedSourceT = TypeVar("_CatalogSeedSourceT", bound=_CatalogSeedSource)


class _LegacyCatalogBase(Protocol):
    @property
    def product_composition(self) -> ProductCompositionCompilation: ...


_LegacyCatalogBaseT = TypeVar("_LegacyCatalogBaseT", bound=_LegacyCatalogBase)


_CatalogSeedSourceContra = TypeVar(
    "_CatalogSeedSourceContra", bound=_CatalogSeedSource, contravariant=True,
)
_LegacyCatalogBaseCo = TypeVar("_LegacyCatalogBaseCo", bound=_LegacyCatalogBase, covariant=True)


class LegacyCatalogBasePreparer(Protocol[_CatalogSeedSourceContra, _LegacyCatalogBaseCo]):
    def __call__(
        self, assembly: _CatalogSeedSourceContra, /, *, evaluated_at: int,
        selection_seed: ProductPluginSelectionSeed,
    ) -> _LegacyCatalogBaseCo: ...


class _CatalogSourcePolicy(Protocol):
    @property
    def include_package_resources(self) -> bool: ...


class _StartupInvocationProfile(_BasePluginStartupProfile, Protocol):
    @property
    def composition_set_id(self) -> str: ...

    @property
    def resource_catalog_source_policy(self) -> _CatalogSourcePolicy: ...

    @property
    def sandbox_workspace_writable(self) -> bool: ...

    @property
    def include_configured_resource_plugins(self) -> bool: ...

    @property
    def include_lsp_provider(self) -> bool: ...


_CatalogDataT = TypeVar("_CatalogDataT", bound=_CatalogDataCompilation)
_WorkspaceConfigurationCo = TypeVar("_WorkspaceConfigurationCo", covariant=True)
_CatalogPolicyT = TypeVar("_CatalogPolicyT", bound=_CatalogSourcePolicy)
_DeferredGenerationT = TypeVar(
    "_DeferredGenerationT", bound="_DeferredSessionCapabilityGeneration[Any, Any]"
)


_WorkspaceAssemblyCo = TypeVar("_WorkspaceAssemblyCo", covariant=True)
_CapabilityAssemblyT = TypeVar("_CapabilityAssemblyT", bound=_PublishedCapabilityComposition)
_LegacyBaseAssemblyT = TypeVar("_LegacyBaseAssemblyT", bound="_PreparedSessionInputs")
_ProductBaseAssemblyT = TypeVar(
    "_ProductBaseAssemblyT", bound="ProductWorkspaceBaseSession[Any]",
)
_CatalogWorkerT = TypeVar("_CatalogWorkerT", bound="_WorkerOrdinarySessionBindingMethods")
_CatalogWorkerToolT = TypeVar("_CatalogWorkerToolT", bound="WorkerSymbolQueryToolExecution")


class _WorkerStartupTranscript(Protocol):
    @property
    def persist(self) -> bool: ...

    def is_persisted(self) -> bool: ...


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


_CatalogTranscriptT = TypeVar("_CatalogTranscriptT", bound="_CatalogStartupSession")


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
        from loushang.harness.session.product_composition_assembly import (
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
                from loushang.harness.package_product._coding_package_layout import (
                    coding_fenced_product_exists,
                    resolve_coding_plugin_lifecycle_state_layout,
                )
                from loushang.harness.session.plugin_lifecycle._coding_admission import (
                    coding_admission_pending,
                )

                layout = resolve_session_plugin_lifecycle_layout(
                    transcript, resolve=resolve_coding_plugin_lifecycle_state_layout,
                )
                if coding_admission_pending(layout):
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
                elif layout.instance_runtime.is_file() and not coding_fenced_product_exists(layout):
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


class _PreparedWorkspacePlugin(Protocol[_WorkspaceAssemblyCo]):
    def bind_workspace(
        self,
        workspace_binding: CapabilityBundleProviderBinding,
        *,
        host_boot_id: str,
        tool_modes: Mapping[str, CapabilityMountMode],
        clock: Callable[[], int],
    ) -> _WorkspaceAssemblyCo: ...


class _CatalogPreparation(
    _PreparedStartupPlugin,
    _LegacyCatalogBase,
    _PreparedWorkspacePlugin[_PublishedCapabilityComposition],
    Protocol,
):
    pass


_CatalogPreparationT = TypeVar("_CatalogPreparationT", bound=_CatalogPreparation)
_StartupRequestT = TypeVar("_StartupRequestT")
_StartupConfigurationT = TypeVar("_StartupConfigurationT")
_StartupRequestContra = TypeVar("_StartupRequestContra", contravariant=True)
_StartupConfigurationContra = TypeVar("_StartupConfigurationContra", contravariant=True)
_StartupPrimaryCo = TypeVar("_StartupPrimaryCo", covariant=True)
_StartupPreparationCo = TypeVar("_StartupPreparationCo", covariant=True)


class _ManagedCatalogStartup(
    Protocol[_StartupPrimaryCo, _StartupRequestContra, _StartupConfigurationContra, _StartupPreparationCo],
):
    @property
    def primary(self) -> _StartupPrimaryCo | None: ...

    @property
    def eager_cleanup(self) -> _Cleanup | None: ...

    @property
    def deferred_cleanup(self) -> _Cleanup | None: ...

    def prepare_eager(
        self,
        request: _StartupRequestContra,
        configurations: Mapping[str, _StartupConfigurationContra],
        state_root: Path,
        plan_seed: ProductPluginPlanSeed | None,
        state_cleanup: _Cleanup | None,
        private_cleanup: _Cleanup | None,
        /,
    ) -> _StartupPreparationCo: ...

    def prepare_deferred(
        self, configurations: Mapping[str, _StartupConfigurationContra], state_root: Path,
        state_cleanup: _Cleanup | None, /,
    ) -> _StartupPreparationCo: ...


class _PreparedWorkspaceBase(Protocol[_WorkspaceAssemblyCo]):
    def bind_workspace(
        self, workspace_binding: CapabilityBundleProviderBinding, /
    ) -> _WorkspaceAssemblyCo: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class CatalogCapabilityStartup(Generic[_StartupConfigurationT]):
    """Configure selected capabilities using the original Catalog's state roots."""

    temporary_prefix: str
    private_plugin_id: str
    private_directory: str
    private_capability_label: str
    configure_private: Callable[[str, Path], _StartupConfigurationT]
    legacy_private_path: Path


_CatalogPluginCapabilityT = TypeVar("_CatalogPluginCapabilityT")


@dataclass(frozen=True, slots=True, kw_only=True)
class CatalogPreparedSessionPlugins(
    Generic[
        _CatalogSeedSourceT, _CatalogPluginCapabilityT, _LegacyBaseAssemblyT,
        _ProductBaseAssemblyT, _CatalogWorkerT, _CatalogWorkerToolT, _CatalogDataT,
    ],
):
    """Plugin ownership and Package evidence from one Catalog handoff."""

    extend_inputs: SessionCompositionExtension | None = None
    admission_pending: bool = False
    primary: _CatalogSeedSourceT | None = None
    capabilities: _CatalogPluginCapabilityT | None = None
    legacy: _LegacyBaseAssemblyT | None = None
    base: _ProductBaseAssemblyT | None = None
    worker: _CatalogWorkerT | None = None
    worker_tool: _CatalogWorkerToolT | None = None
    external: _CatalogDataT | None = None
    runtime: PackageProductRuntimeBindingV1 | None = None
    selected_capabilities: tuple[PackageProductSelectedPluginManifestV1, ...] = ()
    desired: tuple[PackageProductPluginDesiredSelectionV1, ...] = ()
    workspace_witness: ProductWorkspaceWitness | None = field(default=None, repr=False)
    clock: Callable[[], int] | None = field(default=None, repr=False)


class _FencedCapabilityCompiler(
    Protocol[_CatalogBaseT, _StartupConfigurationContra, _StartupPreparationCo],
):
    def __call__(
        self, runtime: PackageProductRuntimeBindingV1, base: _CatalogBaseT | None,
        state_root: Path, configurations: Mapping[str, _StartupConfigurationContra],
        external_ids: tuple[str, ...], /, *, resume_parents: object | None,
        session_id: str, clock: Callable[[], int],
    ) -> tuple[_CatalogBaseT | None, _StartupPreparationCo]: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class FencedCatalogPreparation(
    Generic[_StartupCompositionT, _CatalogBaseT, _CatalogDataT, _StartupConfigurationT, _CatalogPreparationT],
):
    resources: FencedResourceCompilers[_StartupCompositionT, _CatalogBaseT, _CatalogDataT]
    prepare_capabilities: _FencedCapabilityCompiler[
        _CatalogBaseT, _StartupConfigurationT, _CatalogPreparationT,
    ]


class _CatalogStartupSession(
    _ManagedStartupSession, _WorkerStartupTranscript, _ResumeBootstrapWriter[Any], Protocol,
):
    @property
    def _hosted_workspace(self) -> _AttachedWorkspaceExecutionRoots | None: ...

    def get_session_dir(self) -> Path: ...

    def get_entries(self) -> Sequence[object]: ...

    def get_header(self) -> ConversationHeader: ...

    def bind_new_composition_plan(self, plan: Any) -> Any: ...


class _CatalogWorkspaceBinder(Protocol):
    def __call__(
        self, services: BootstrapServices, get_cwd: Callable[[], str], /, *,
        hosted_workspace: _AttachedWorkspaceExecutionRoots | None,
        session_id: str, audit_sink: ProcessAuditSink, product_label: str,
        writable_workspace: bool,
        delegated_execution_profile: DelegatedExecutionProfile | None,
        approval_resolver: InteractiveApprovalResolver | None,
        policy_evaluator: PolicyEvaluator | None,
    ) -> tuple[SandboxExecutionRuntime, CapabilityBundleProviderBinding]: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class CatalogWorkspaceSessionProfile(Generic[_StartupSessionT]):
    """Product choices for binding the admitted Catalog to a workspace Session."""

    bind_workspace: _CatalogWorkspaceBinder
    session_type: type[_StartupSessionT]
    composition_argument: str
    extend_inputs: SessionCompositionExtension | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class DeferredCatalogPlugin(Generic[_DeferredGenerationT]):
    resolve_generation: Callable[[], type[_DeferredGenerationT]]
    state_directory: str
    capability_label: str
    duplicate_owner: str
    invalid_declaration: str


class _RootWorkspaceLeaseFactory(Protocol):
    def __call__(self, *, cwd: str, exec_service: ExecService | None) -> WorkspaceLeasePort: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class RootMultiagentStartup(Generic[_StartupSessionT]):
    """Product bindings shared by multiagent tool preparation and publication."""

    agent_types: Callable[[], AgentTypeRegistry]
    describe_tools: Callable[..., str]
    create_factory: Callable[..., SessionSubagentFactory]
    install: _InstallRootMultiagent[_StartupSessionT]
    open_workspace_lease_port: _RootWorkspaceLeaseFactory

    def prepare_tools(
        self, host: HostEnvironment,
    ) -> tuple[AgentTypeRegistry, Callable[[AgentTypeRegistry], str]]:
        return self.agent_types(), partial(self.describe_tools, host_environment=host)


class _CatalogSessionArguments(TypedDict):
    """Session inputs derived from the original Catalog and workspace owners."""

    initial_model_override: Model | None
    use_default_model: bool
    settings_manager: SettingsManager
    model_registry: ModelCatalog
    resource_loader: ResourceLoader
    diagnostics_service: DiagnosticsService
    allowed_tool_names: list[str] | ToolSelection | None
    active_tool_names: list[str] | None
    default_activate_new_tools: bool
    show_empty_tool_prompt: bool
    exec_service: ExecService
    sandbox_runtime: SandboxExecutionRuntime
    workspace_capability_binding: CapabilityBundleProviderBinding
    package_materializer: PackageMaterializer | None
    initial_resource_catalog_bootstrap: InitialSessionResourceCatalogBootstrap
    resource_catalog_refresh_bootstrap_factory: Callable[[int], InitialSessionResourceCatalogBootstrap]
    resource_catalog_refresh_lock: ResourceCatalogRefreshGatePort


@dataclass(frozen=True, slots=True, kw_only=True)
class LegacyCatalogPreparation(Generic[_StartupRequestT]):
    default_revision: str
    make_request: _ManagedRequestFactory[_StartupRequestT]
    management_disabled: Callable[[Exception], bool]


@dataclass(slots=True, kw_only=True)
class SessionStartupCustody(
    PreparationRootCustody[_CatalogPreparationT],
    Generic[
        _CatalogPreparationT, _CatalogPolicyT, _CatalogBaseT, _CatalogDataT,
        _CatalogSeedSourceT, _LegacyCatalogBaseT,
        _StartupRequestT, _StartupConfigurationT, _MaterializerT,
        _CatalogTranscriptT, _StartupCompositionT, AgentT,
    ],
):
    """Hand prepared Catalog and Plugin owners to one original Session."""

    product_id: str
    product_label: str
    host_boot_id: str = _SESSION_PLUGIN_HOST_BOOT_ID
    admission_failure: type[ResourceCatalogAdmissionError]
    workspace_startup: CatalogWorkspaceStartup[
        _CatalogPolicyT, _MaterializerT, _StartupConfigurationT, _CatalogTranscriptT, _StartupCompositionT, AgentT,
    ] = field(repr=False)
    exact_tool_names: frozenset[str]
    clock: Callable[[], int] = lambda: time.time_ns() // 1_000_000
    capability_startup: CatalogCapabilityStartup[_StartupConfigurationT]
    fenced: FencedCatalogPreparation[
        _StartupCompositionT, _CatalogBaseT, _CatalogDataT, _StartupConfigurationT, _CatalogPreparationT,
    ]
    legacy: LegacyCatalogPreparation[_StartupRequestT]
    prepare_managed: Callable[
        [CatalogWorkspaceStartup[_CatalogPolicyT, _MaterializerT, object, _CatalogTranscriptT, _StartupCompositionT, AgentT], Callable[[], int]],
        _ManagedCatalogStartup[
            _CatalogSeedSourceT, _StartupRequestT, _StartupConfigurationT, _CatalogPreparationT,
        ] | None,
    ] = field(repr=False)
    managed: _ManagedCatalogStartup[
        _CatalogSeedSourceT, _StartupRequestT, _StartupConfigurationT, _CatalogPreparationT,
    ] | None = field(default=None, init=False, repr=False)
    legacy_packages: CatalogPackageCompiler
    prepare_legacy_base: LegacyCatalogBasePreparer[_CatalogSeedSourceT, _LegacyCatalogBaseT]
    bind_catalog_adapter: Callable[..., InitialResourceCatalogProductAdapter] = field(repr=False)
    legacy_preparation: _LegacyCatalogBaseT | None = field(default=None, init=False)
    catalog_adapter: InitialResourceCatalogProductAdapter | None = field(
        default=None, init=False, repr=False
    )
    catalog_selection: ProductCatalogSelection = field(
        default_factory=ProductCatalogSelection, init=False, repr=False
    )
    base: _CatalogBaseT | None = field(default=None, init=False)
    external: _CatalogDataT | None = field(default=None, init=False)
    _constructed_session: AgentProductSession | None = field(
        default=None, init=False, repr=False
    )

    @classmethod
    def from_admission(
        cls,
        admission: AdmittedWorkspaceStartup[
            _CatalogPolicyT, _MaterializerT, _StartupCompositionT, _StartupInvocationT, _CatalogTranscriptT, AgentT,
        ],
        *,
        construction: AgentProductConstructionBinding[AgentT, _StartupSessionT, StandardExtensionT],
        workspace: CatalogWorkspaceSessionProfile[_StartupSessionT],
        deferred: DeferredCatalogPlugin[_DeferredGenerationT],
        product_id: str,
        product_label: str,
        admission_failure: type[ResourceCatalogAdmissionError],
        exact_tool_names: frozenset[str],
        capability_startup: CatalogCapabilityStartup[_StartupConfigurationT],
        fenced: FencedCatalogPreparation[
            _StartupCompositionT, _CatalogBaseT, _CatalogDataT, _StartupConfigurationT, _CatalogPreparationT,
        ],
        legacy: LegacyCatalogPreparation[_StartupRequestT],
        prepare_managed: Callable[
            [CatalogWorkspaceStartup[_CatalogPolicyT, _MaterializerT, object, _CatalogTranscriptT, _StartupCompositionT, AgentT], Callable[[], int]],
            _ManagedCatalogStartup[
                _CatalogSeedSourceT, _StartupRequestT, _StartupConfigurationT, _CatalogPreparationT,
            ] | None,
        ],
        legacy_packages: CatalogPackageCompiler,
        prepare_legacy_base: LegacyCatalogBasePreparer[_CatalogSeedSourceT, _LegacyCatalogBaseT],
        bind_catalog_adapter: Callable[..., InitialResourceCatalogProductAdapter],
        runtime_builder: Callable[..., ChildSessionRuntime],
        blocked_image_placeholder: str,
        read_failure_custodian: Callable[[BaseException], _PreparationFailureCleanup | None],
        bind_language_servers: Callable[..., WorkspaceLanguageServerDiscovery[LspServerDefinition, LspCatalogSnapshot]],
        configure_language_servers: _BuildSessionConfiguration[LspServerDefinition, _StartupConfigurationT],
        lsp_definitions: Iterable[LspServerDefinition],
        lsp_baseline_environment: Mapping[str, str] | None,
        lsp_reader_override: object | None,
        workspace_reader_error: str,
        registry: WorkspaceToolRegistry | None,
        tools: list[ToolDefinition] | None,
        append_system_prompt: Sequence[str] | None,
        session_start_event: SessionStartEvent | None,
        output_capture_factory: ExecCaptureFactory | None,
        load_multiagent: Callable[[], RootMultiagentStartup[Any]] | None,
        materializer_type: type[_MaterializerT],
    ) -> _StartupSessionT:
        """Prepare and deliver a workspace through the original Catalog and cleanup owner."""
        from loushang.harness.session.product_composition_assembly import (
            BasePluginContributionSelection,
        )

        multiagent = load_multiagent() if load_multiagent is not None else None
        packages = admission.packages
        configuration_plugin_id = admission.configuration_plugin_id
        session, resume = admission.session_manager, admission.resume
        hosted_workspace = session._hosted_workspace
        has_workspace_tools = hosted_workspace is None or bool(hosted_workspace.roots)
        history = session.get_entries()
        restore_history = bool(history)
        capabilities = select_workspace_capability_startup(
            requested=packages.requested_plugins, modes=admission.mounts.plugin_modes(),
            excluded=(configuration_plugin_id,) if admission.invocation is not None and not admission.invocation.include_lsp_provider else (),
            may_defer=(configuration_plugin_id,),
            allow_workspace_tools=has_workspace_tools and admission.no_tools != "all",
            legacy_disabled=packages.legacy_disabled, has_history=restore_history,
            read_startup=lambda: admission.composition_evidence.read_receipt(history),
        )
        if resume is not None:
            resume.require_startup_participation(
                plugins_selected=bool(capabilities.eager),
                worker_selected=packages.worker is not None,
                changed=admission_failure,
            )
        if configuration_plugin_id in capabilities.enabled:
            discovery = bind_language_servers(
                workspace=session.get_cwd, settings_manager=admission.services.settings_manager,
                baseline_environment=lsp_baseline_environment, explicit_definitions=lsp_definitions,
            )
            configure_initial, configure_deferred = discovery.bind_configurations(
                configure_language_servers, read_definitions=lambda catalog: catalog.definitions,
                eager=configuration_plugin_id in capabilities.eager,
                enabled=True,
                reader_override=lsp_reader_override, workspace_reader_error=workspace_reader_error,
            )
        else:
            def disabled_configuration() -> _StartupConfigurationT:
                raise RuntimeError("Disabled workspace capability cannot configure a provider")

            configure_initial = configure_deferred = disabled_configuration
        startup_tools = prepare_root_session_startup_tools(
            registry=registry, tools=tools, allowed_tools=admission.agent_inputs["allowed_tool_names"],
            no_tools=admission.no_tools,
            capability_plugins_enabled=bool(capabilities.enabled),
            append_system_prompt=append_system_prompt,
            load_subagents=partial(multiagent.prepare_tools, admission.host) if multiagent is not None else None,
        )
        materializer = packages.resolve_materializer(session, materializer_type=materializer_type)
        session_id = session.get_header().conversation_id
        workspace_witness_type = workspace.session_type._prepared_plugin_types.workspace_witness
        workspace_witness = bind_product_workspace_witness(
            packages.factory, session_id=session_id, witness=workspace_witness_type,
            product_label=workspace_witness_type._product_label,
        )
        workspace_startup = CatalogWorkspaceStartup(
            admission.composition, packages, capabilities, admission.mounts, restore_history,
            configuration_plugin_id, configure_initial, configure_deferred,
            BasePluginContributionSelection.startup_options(
                allow_base_tools=admission.no_tools is None, profile=admission.invocation,
            ),
            None if admission.invocation is None else admission.invocation.include_configured_resource_plugins,
            startup_tools,
            materializer, session_id, session_start_event, output_capture_factory, admission.host,
            admission.kernel_prompt, resume, session, admission.services, workspace_witness, admission.authority,
            admission.agent_inputs, multiagent,
        )
        custody = cls(
            product_id=product_id,
            product_label=product_label,
            admission_failure=admission_failure,
            workspace_startup=workspace_startup,
            exact_tool_names=exact_tool_names,
            capability_startup=capability_startup,
            fenced=fenced,
            legacy=legacy,
            prepare_managed=prepare_managed,
            legacy_packages=legacy_packages,
            prepare_legacy_base=prepare_legacy_base,
            bind_catalog_adapter=bind_catalog_adapter,
        )
        return custody.construct_startup(
            construction,
            workspace=workspace,
            deferred=deferred,
            runtime_builder=runtime_builder,
            blocked_image_placeholder=blocked_image_placeholder,
            read_failure_custodian=read_failure_custodian,
        ).session

    @property
    def session_id(self) -> str:
        return self.workspace_startup.session_id

    @property
    def session_manager(self) -> _CatalogTranscriptT:
        return self.workspace_startup.session_manager

    @property
    def services(self) -> BootstrapServices:
        return self.workspace_startup.services

    @property
    def base_assembly(self) -> _CatalogSeedSourceT | None:
        return self.managed.primary if self.managed is not None else None

    def _persistent_capability_root(self) -> Path:
        from loushang.harness.approval._plugin_resume_parents import (
            _coding_capability_plugin_state_root,
        )

        return _coding_capability_plugin_state_root(self.session_manager, session_id=self.session_id)

    def _plugin_lifecycle_layout(self) -> CodingPluginLifecycleStateLayout:
        from loushang.harness.package_product._coding_package_layout import (
            resolve_coding_plugin_lifecycle_state_layout,
        )

        return resolve_session_plugin_lifecycle_layout(
            self.session_manager, resolve=resolve_coding_plugin_lifecycle_state_layout,
        )

    def _prepare_capability_roots(self, plugin_ids: Collection[str], *, fenced: bool) -> Path:
        roots = self.capability_startup
        prefix = roots.temporary_prefix + ("product-" if fenced else "")
        persistent = self.session_manager.persist
        return self.prepare_roots(
            state_prefix=None if persistent else f"{prefix}capability-plugins-",
            private_prefix=(
                f"{prefix}{roots.private_directory}-"
                if not persistent and roots.private_plugin_id in plugin_ids
                else None
            ),
            persistent_root=self._persistent_capability_root,
        )

    def _configure_startup_capabilities(
        self,
        plugin_ids: Collection[str],
        state_root: Path,
        product_runtime: PackageProductRuntimeBindingV1 | None = None,
    ) -> dict[str, _StartupConfigurationT]:
        """Configure the selected Plugins against the roots this startup retains."""
        profile = self.capability_startup
        startup = self.workspace_startup
        configuration_id = startup.configuration_plugin_id
        configurations: dict[str, _StartupConfigurationT] = {}
        if configuration_id in plugin_ids:
            configurations[configuration_id] = startup.configure_initial()
        private_id = profile.private_plugin_id
        if private_id in plugin_ids:
            cwd = self.session_manager.get_cwd()
            if self.private_root is not None:
                private_root = Path(self.private_root.name)
            elif product_runtime is None:
                private_root = state_root / profile.legacy_private_path
            else:
                from loushang.harness.package_product._coding_private_installation import (
                    prepare_coding_product_arch_private_data_root,
                )

                private_root = prepare_coding_product_arch_private_data_root(
                    self._plugin_lifecycle_layout(), product_runtime, session_id=self.session_id,
                )
            configurations[private_id] = profile.configure_private(cwd, private_root)
        return configurations

    def prepare_managed_startup_capabilities(
        self,
        plan_seed: ProductPluginPlanSeed | None,
    ) -> _CatalogPreparationT | None:
        """Prepare the managed selection with the roots retained by startup custody."""
        self.begin_once(f"{self.product_label} Capability Plugins were already prepared")
        legacy = self.legacy
        plugin_ids = self.workspace_startup.capabilities.eager
        state_root = self._prepare_capability_roots(plugin_ids, fenced=False)
        revision = plan_seed.plan.context.policy_revision if plan_seed is not None else None
        request = legacy.make_request(
            clock=self.clock, plugin_ids=plugin_ids,
            product_policy_revision=legacy.default_revision if revision is None else revision,
        )
        configuration = self._configure_startup_capabilities(plugin_ids, state_root)
        try:
            assert self.managed is not None
            return self.managed.prepare_eager(
                request, configuration, state_root, plan_seed, self.state_cleanup, self.private_cleanup,
            )
        except Exception as error:
            if not legacy.management_disabled(error):
                raise
            return None

    def prepare_fenced_catalog(
        self,
        loader: ResourceLoader,
        cwd: Path,
        runtime: PackageProductRuntimeBindingV1,
        *,
        base_plugin_id: str,
    ) -> ResourceBundle:
        """Prepare and retain one fenced selection for Session handoff and refresh."""
        if self.base is not None:
            raise RuntimeError(f"{self.product_label} Product base Catalog was already prepared")
        self.require_catalog_unprepared(
            f"{self.product_label} Product base cannot mix Catalog routes"
        )
        disabled_base = capture_catalog_base_selection(runtime, base_plugin_id, self.admission_failure)
        preparation = self.fenced
        inputs = FencedSelectedResourceInputs(
            runtime.capture_selected_plugin_manifest_for, preparation.resources,
            read_session_id=lambda: self.session_id, read_time=self.clock,
            read_host=lambda: self.workspace_startup.host,
        )
        composition = self.workspace_startup.composition
        base = external = receipt = evaluated_at = None
        if disabled_base is not None:
            external_ids = runtime.selected_external_data_plugin_ids()
            if external_ids:
                external = inputs.compile_standalone(
                    external_ids, composition=composition,
                )
        else:
            base, evaluated_at = inputs.compile_base(
                base_plugin_id, composition,
                **self.workspace_startup.base_contributions,
            )
            receipt = self.require_catalog_input(loader, cwd)

        enabled, selections = observe_requested_plugins(
            runtime, self.workspace_startup.capabilities.eager_requests, self.admission_failure
        )
        plugin_resume_parents = self.workspace_startup.plugin_resume_parents
        if enabled:
            state_root = self._prepare_capability_roots(enabled, fenced=True)
            configuration = self._configure_startup_capabilities(enabled, state_root, runtime)
            try:
                external_ids = (
                    runtime.selected_external_data_plugin_ids() if base is not None else ()
                )
                base, self.preparation = preparation.prepare_capabilities(
                    runtime, base, state_root, configuration, external_ids,
                    resume_parents=plugin_resume_parents, session_id=self.session_id, clock=self.clock,
                )
            except BaseException as error:
                if base is None:
                    self.cleanup_roots_sequentially()
                else:
                    state_label = f"{self.product_label} Product Capability state cleanup"
                    steps = (
                        (state_label, self.state_cleanup),
                        (
                            f"{self.product_label} Product {self.capability_startup.private_capability_label}"
                            " private-state cleanup",
                            self.private_cleanup,
                        ),
                    )
                    run_cleanup_steps(
                        error, ((label, step) for label, step in steps if step is not None)
                    )
                raise
            self.attach_cleanup(self.preparation)
        elif plugin_resume_parents is not None:
            raise self.admission_failure(("resume_plugin_participation_changed",))
        elif base is not None:
            assert evaluated_at is not None
            external_ids = runtime.selected_external_data_plugin_ids()
            if external_ids:
                base = inputs.extend_base(
                    base, external_ids, evaluated_at=evaluated_at,
                )

        if receipt is None:
            receipt = self.require_catalog_input(loader, cwd)
        bundle = self.prepare_initial_catalog(
            self._build_fenced_catalog_adapter(
                receipt, base, external, evaluated_at if base is not None else None,
                enabled_data_policy=self.workspace_startup.packages.standard_source_policy,
            ),
            cwd=cwd,
        )
        self.catalog_selection = ProductCatalogSelection(
            runtime=runtime,
            capability_selections=selections,
            disabled_base=disabled_base,
            base=base.selected_manifest if base is not None else None,
            capabilities=base.selected_capability_manifests if base is not None else (),
            external=(
                base.selected_external_data_manifests
                if base is not None
                else external.selected_manifests if external is not None else ()
            ),
        )
        self.base, self.external = base, external
        return bundle

    def _compile_legacy_composition(
        self,
        receipt: ResourceCatalogInputReceipt,
        evaluated_at: int,
        *,
        refresh: bool,
        prepare_capabilities: Callable[
            [ProductPluginPlanSeed | None], _CatalogPreparationT | None
        ] | None = None,
    ) -> ProductCompositionCompilation | None:
        """Compile the current Catalog and retain only the original workspace preparation."""
        base = self.base_assembly
        packages = self.legacy_packages
        configured_override = self.workspace_startup.configured_resource_override
        seed = None
        if base is not None:
            seed = base.resource_plan_seed() if refresh else base.plan_seed
        if seed is not None or not refresh:
            seed = packages.prepare(
                receipt, product_scope_id=self.session_id, evaluated_at=evaluated_at,
                plan_seed=seed, include_configured_resource_plugins=(
                    self.workspace_startup.packages.source_policy.include_package_resources
                    if configured_override is None else configured_override
                ),
            )
        if (
            base is not None and seed is None
            and (not refresh or self.workspace_startup.packages.source_policy.include_package_resources)
        ):
            raise self.admission_failure(("product_selected_package_missing",))
        supplied = self.workspace_startup.packages.supplied_catalog
        if supplied is not None and (not refresh or base is None):
            if not refresh and prepare_capabilities is not None:
                raise self.admission_failure(("peer_product_compilation",))
            from loushang.harness.session.product_composition_assembly import (
                assemble_product_composition,
            )

            return assemble_product_composition(supplied, evaluated_at=evaluated_at)
        if not refresh and prepare_capabilities is not None:
            self.preparation = prepare_capabilities(seed)
            if self.preparation is not None:
                return self.preparation.product_composition
        if base is None or seed is None:
            return None
        prepared_base = self.prepare_legacy_base(
            base, evaluated_at=evaluated_at, selection_seed=packages.finalize(seed),
        )
        if not refresh:
            self.legacy_preparation = prepared_base
        return prepared_base.product_composition

    def prepare_legacy_catalog(
        self,
        loader: ResourceLoader,
        cwd: Path,
        *,
        prepare_capabilities: Callable[
            [ProductPluginPlanSeed | None], _CatalogPreparationT | None
        ] | None,
    ) -> ResourceBundle:
        """Settle the selected legacy Plugin plan before staging its Catalog."""
        try:
            self.require_catalog_unprepared("Initial Resource Catalog projection was already prepared")
            receipt = self.require_catalog_input(loader, cwd)
            clock = self.clock if self.base_assembly is not None or self.workspace_startup.capabilities.enabled else None
            evaluated_at = clock() if clock is not None else int(time.time())
            composition = self._compile_legacy_composition(
                receipt, evaluated_at, refresh=False, prepare_capabilities=prepare_capabilities,
            )
            from loushang.harness.package_product._coding_plugin_enablement import (
                bind_coding_plugin_enablement_compatibility,
            )

            compatibility = bind_coding_plugin_enablement_compatibility(
                self._plugin_lifecycle_layout(), self.services.settings_manager,
            )
            if compatibility is not None and not self.workspace_startup.packages.admission_pending:
                compatibility._reconcile_session()
            if composition is not None:
                evaluated_at = composition.authority_context.evaluated_at
            return self.prepare_initial_catalog(
                self.build_adapter(receipt, composition, evaluated_at, clock=clock), cwd=cwd
            )
        except self.admission_failure as error:
            self.record_admission_failure(error)
            raise

    def record_admission_failure(self, error: BaseException) -> None:
        if not isinstance(error, self.admission_failure):
            return
        self.services.diagnostics_service.capture_failure(
            code=error.code, error=str(error), phase="startup", source="bootstrap",
            session_id=self.session_id, details={"reasons": list(error.reasons)},
        )

    def prepare_initial_catalog(
        self,
        adapter: InitialResourceCatalogProductAdapter,
        *,
        cwd: Path,
    ) -> ResourceBundle:
        """Stage only an adapter whose synchronous Catalog projection succeeded."""
        bundle = adapter.prepare_bootstrap_projection(
            product_id=self.product_id, session_id=self.session_id, cwd=cwd
        )
        self.catalog_adapter = adapter
        return bundle

    def build_adapter(
        self,
        receipt: ResourceCatalogInputReceipt,
        composition: ProductCompositionCompilation | None,
        evaluated_at: int | None,
        *,
        clock: Callable[[], int] | None,
        snapshot: _InstalledResourceCompilation | None = None,
        empty_snapshot: bool = False,
        source_policy: _CatalogPolicyT | None = None,
    ) -> InitialResourceCatalogProductAdapter:
        disabled_skills = self.services.settings_manager.get_settings().disabled_skills
        resources = (
            snapshot.product_resource_inputs()
            if snapshot is not None else () if empty_snapshot else None
        )
        if evaluated_at is None:
            evaluated_at = clock() if clock is not None else int(time.time())
        return self.bind_catalog_adapter(
            receipt,
            product_scope_id=self.session_id,
            disabled_skills=disabled_skills,
            product_composition=composition,
            product_snapshot_resources=resources,
            package_admission_now=evaluated_at,
            clock=clock,
            source_policy=(
                self.workspace_startup.packages.source_policy if source_policy is None else source_policy
            ),
        )

    def _build_fenced_catalog_adapter(
        self,
        receipt: ResourceCatalogInputReceipt,
        base: _InstalledResourceCompilation | None,
        external: _InstalledResourceCompilation | None,
        evaluated_at: int | None,
        *,
        enabled_data_policy: _CatalogPolicyT | None = None,
    ) -> InitialResourceCatalogProductAdapter:
        """Use the installed snapshot, keeping an admitted empty graph explicit."""
        disabled_composition = None
        if base is None:
            if external is not None:
                disabled_composition = external.product_composition
            elif (preparation := self.preparation) is not None:
                disabled_composition = preparation.product_composition
        policy = self.workspace_startup.packages.source_policy
        if base is None:
            policy = (
                (enabled_data_policy or policy)
                if disabled_composition is not None
                else self.workspace_startup.packages.empty_product_source_policy
            )
        return self.build_adapter(
            receipt,
            base.product_composition if base is not None else disabled_composition,
            evaluated_at,
            clock=self.clock,
            snapshot=base if base is not None else external,
            empty_snapshot=disabled_composition is not None,
            source_policy=policy,
        )

    def session_arguments(
        self,
        *,
        defaults: DefaultToolProfileSnapshot,
        model_override: Callable[[], Model | None],
        use_default_model: bool,
        base_tools: _WorkspaceToolBase | None,
        registry: WorkspaceToolRegistry | None,
        allowed: list[str] | ToolSelection | None,
        requested_active: list[str] | None,
        initial_active: list[str] | None,
        no_tools: NoToolsMode | None,
        runtime: SandboxExecutionRuntime,
        workspace: CapabilityBundleProviderBinding,
        bootstrap: InitialSessionResourceCatalogBootstrap,
    ) -> _CatalogSessionArguments:
        """Prepare the Session through the same Catalog that owns its refresh."""
        services = self.services
        active = initial_workspace_tool_names(initial_active, base_tools, registry, defaults)
        return _CatalogSessionArguments(
            initial_model_override=model_override(),
            use_default_model=use_default_model,
            settings_manager=services.settings_manager,
            model_registry=services.model_registry,
            resource_loader=services.resource_loader,
            diagnostics_service=services.diagnostics_service,
            allowed_tool_names=[] if no_tools == "all" else allowed,
            active_tool_names=active,
            default_activate_new_tools=no_tools != "all" and requested_active is None,
            show_empty_tool_prompt=no_tools == "all",
            exec_service=runtime.exec_service,
            sandbox_runtime=runtime,
            workspace_capability_binding=workspace,
            package_materializer=self.workspace_startup.materializer,
            initial_resource_catalog_bootstrap=bootstrap,
            resource_catalog_refresh_bootstrap_factory=self.prepare_resource_catalog_refresh,
            resource_catalog_refresh_lock=services.resource_catalog_refresh_lock,
        )

    def prepare_resource_catalog_refresh(
        self,
        catalog_generation: int,
    ) -> InitialSessionResourceCatalogBootstrap:
        """Refresh the pinned Catalog from the same Session workspace authority."""
        services, manager = self.services, self.session_manager
        configure_session_skill_discovery(services, manager.get_cwd, manager._hosted_workspace)
        self.catalog_selection.require_current(
            product_label=self.product_label, refresh_failure=self.admission_failure
        )
        cwd = Path(manager.get_cwd())
        receipt = self.require_catalog_input(services.resource_loader, cwd)
        disabled_base = self.catalog_selection.disabled_base is not None
        clock = self.clock if self.base_assembly is not None else None
        base = self.base
        evaluated_at = (
            base.product_composition.authority_context.evaluated_at
            if base is not None else clock() if clock is not None else int(time.time())
        )
        if base is not None or disabled_base:
            adapter = self._build_fenced_catalog_adapter(receipt, base, self.external, evaluated_at)
        else:
            adapter = self.build_adapter(
                receipt, self._compile_legacy_composition(receipt, evaluated_at, refresh=True),
                evaluated_at, clock=clock,
            )
        return adapter.prepare_session_bootstrap(
            product_id=self.product_id,
            session_id=self.session_id,
            base_resource_bundle=adapter.prepare_bootstrap_projection(
                product_id=self.product_id, session_id=self.session_id, cwd=cwd
            ),
            catalog_generation=catalog_generation,
        )

    def require_catalog_input(self, loader: ResourceLoader, cwd: Path) -> ResourceCatalogInputReceipt:
        return require_catalog_receipt(loader, cwd, self.admission_failure)

    def require_catalog_unprepared(self, error: str) -> None:
        """Require an empty Catalog and preserve its exact Tool owners."""
        if self.catalog_adapter is not None:
            raise RuntimeError(error)
        supplied_names = set(registered_tool_names(self.workspace_startup.tools.registry))
        supplied_names.update(
            name
            for definition in self.workspace_startup.tools.construction_tools or ()
            if isinstance((name := getattr(definition, "name", None)), str)
        )
        if supplied_names.intersection(self.exact_tool_names):
            raise self.admission_failure(("peer_exact_tool_publisher",))

    def bind_catalog_workspace_session(
        self,
        *,
        workspace_profile: CatalogWorkspaceSessionProfile[_StartupSessionT],
        finish: Callable[[_StartupSessionT, CapabilityBundleProviderBinding], None],
    ) -> Callable[
        [StagedResourceCompositionCandidate, LegacySideQuestionBinding | None, AgentT,
         ResourceBundle, StandardExtensionT, WorkspaceToolRegistry | None, list[str] | None,
         str, NoToolsMode | None, PackageProductLifecycleOperationPort | None,
         PackageProductLifecycleInventoryPort | None, PackageProductLifecycleMode],
        AgentProductSessionCompletion[_StartupSessionT],
    ]:
        """Combine the configured Agent and the staged Catalog on their original owners."""
        startup = self.workspace_startup
        manager = startup.session_manager
        authority = startup.authority
        agent_inputs = startup.agent_inputs
        allowed_tools = agent_inputs["allowed_tool_names"]
        requested_active_tools = agent_inputs["active_tool_names"]
        has_model_override = agent_inputs["model"] is not None

        def create(
            capability_runtime, side_question_binding, agent, bundle, extension_runner,
            registry, initial_active, base_prompt, mode, lifecycle, inventory, lifecycle_mode,
        ):
            selection = self.catalog_selection
            product_base = self.base
            product_runtime = selection.runtime
            workspace_factory = partial(
                workspace_profile.bind_workspace, self.services, manager.get_cwd,
                hosted_workspace=manager._hosted_workspace, session_id=self.session_id,
                audit_sink=self.emit_workspace_audit, product_label=self.product_label,
                writable_workspace=authority.writable_workspace,
                delegated_execution_profile=authority.delegated_execution_profile,
                approval_resolver=authority.approval_resolver, policy_evaluator=authority.policy_evaluator,
            )

            def construct(runtime, workspace, capability, legacy, base, worker, worker_tool, bootstrap):
                arguments = self.session_arguments(
                    defaults=workspace_profile.session_type._startup_tool_defaults,
                    model_override=lambda: agent.model if has_model_override else None,
                    use_default_model=agent_inputs["use_default_model"],
                    base_tools=product_base if product_base is not None else self.base_assembly,
                    registry=registry,
                    allowed=allowed_tools, requested_active=requested_active_tools,
                    initial_active=initial_active, no_tools=mode, runtime=runtime,
                    workspace=workspace, bootstrap=bootstrap,
                )
                return workspace_profile.session_type(
                    agent=agent, session_manager=manager, resource_bundle=bundle,
                    session_start_event=startup.start_event,
                    output_capture_factory=startup.output_capture_factory,
                    extension_runner=extension_runner, tool_registry=registry,
                    base_prompt=base_prompt, package_product_lifecycle=lifecycle,
                    package_product_inventory=inventory,
                    package_product_lifecycle_mode=lifecycle_mode,
                    capability_runtime=capability_runtime,
                    side_question_binding=side_question_binding,
                    approval_resolver=authority.approval_resolver,
                    tool_policy_evaluator=authority.policy_evaluator,
                    delegated_execution_profile=authority.delegated_execution_profile,
                    _catalog_plugin_inputs=CatalogPreparedSessionPlugins(
                        extend_inputs=workspace_profile.extend_inputs,
                        admission_pending=startup.packages.admission_pending,
                        primary=self.base_assembly, capabilities=capability, legacy=legacy,
                        base=base, worker=worker, worker_tool=worker_tool, external=self.external,
                        runtime=product_runtime,
                        selected_capabilities=selection.capture_capabilities_without_base(),
                        desired=selection.desired,
                        workspace_witness=self.workspace_startup.workspace_witness,
                        clock=self.clock,
                    ),
                    **arguments,
                    **{workspace_profile.composition_argument: startup.composition},
                )

            return self.construct_catalog_workspace_session(
                bundle=bundle, bind_workspace=workspace_factory,
                capability=cast(
                    "_PreparedCapabilityComposition[_PublishedCapabilityComposition] | None",
                    self.preparation,
                ),
                legacy_base=cast(_PreparedWorkspaceBase[_LegacyBaseAssemblyT] | None, self.legacy_preparation),
                product_base=product_base,
                tool_modes=self.workspace_startup.mounts.tool_modes(),
                session_type=workspace_profile.session_type,
                registry=registry,
                construct=construct, finish=finish,
            )

        return create

    def construct_catalog_workspace_session(
        self,
        *,
        bundle: ResourceBundle,
        bind_workspace: Callable[[], tuple[_RuntimeT, CapabilityBundleProviderBinding]],
        capability: _PreparedCapabilityComposition[_CapabilityAssemblyT] | None,
        legacy_base: _PreparedWorkspaceBase[_LegacyBaseAssemblyT] | None,
        product_base: _CatalogBaseT | None,
        tool_modes: Mapping[str, CapabilityMountMode],
        session_type: type[_StartupSessionT],
        registry: WorkspaceToolRegistry | None,
        construct: Callable[
            [_RuntimeT, CapabilityBundleProviderBinding, _CapabilityAssemblyT | None,
             _LegacyBaseAssemblyT | None, ProductWorkspaceBaseSession[Any] | None,
             _CatalogWorkerT | None, WorkerSymbolQueryToolExecution | None,
             InitialSessionResourceCatalogBootstrap], _StartupSessionT,
        ],
        finish: Callable[[_StartupSessionT, CapabilityBundleProviderBinding], None],
    ) -> AgentProductSessionCompletion[_StartupSessionT]:
        """Stage and hand off the workspace Plugin graph and selected Worker."""
        runtime_binding = self.catalog_selection.runtime
        product_base_type = session_type._prepared_plugin_types.product_base
        cleanup: CleanupStep | None = None
        try:
            adapter = self.catalog_adapter
            if adapter is None:
                raise RuntimeError("Initial Resource Catalog projection adapter is unavailable")
            self.catalog_adapter = None
            self.catalog_selection.require_current(product_label=self.product_label)
            runtime, workspace_binding = bind_workspace()
            selected_tool_modes = (
                {
                    capability_id: tool_modes[capability_id]
                    for capability_id in capability.provider_owner_authorities
                }
                if capability is not None
                else {}
            )
            product_base_session_assembly = None
            capability_plugin_assembly = None
            if capability is not None:
                if runtime_binding is not None and product_base is not None:
                    product_base_session_assembly, capability_plugin_assembly = (
                        product_base_type.bind_with_capabilities(
                            capability, workspace_binding, base=product_base,
                            host_boot_id=self.host_boot_id, tool_modes=selected_tool_modes,
                            clock=self.clock,
                        )
                    )
                else:
                    capability_plugin_assembly = capability.bind_workspace(
                        workspace_binding=workspace_binding, host_boot_id=self.host_boot_id,
                        tool_modes=selected_tool_modes, clock=self.clock,
                    )
            if capability_plugin_assembly is not None:
                cleanup = (
                    f"{self.product_label} Capability Plugin assembly cleanup",
                    capability_plugin_assembly.abort_unpublished,
                )
            base_plugin_session_assembly = (
                legacy_base.bind_workspace(workspace_binding)
                if legacy_base is not None
                else None
            )
            if product_base_session_assembly is None and product_base is not None:
                product_base_session_assembly = product_base_type.bind_base(
                    product_base, workspace_binding, label=f"{self.product_label} base Product",
                )

            worker = None
            worker_tool = None
            worker_startup = self.workspace_startup.packages.worker
            if worker_startup is not None:
                if product_base_session_assembly is None or runtime_binding is None:
                    raise worker_startup.failure("ordinary_base_product_unavailable")
                load_worker_preparation = session_type._load_worker_preparation
                if load_worker_preparation is None:
                    raise worker_startup.failure("ordinary_worker_preparation_unavailable")
                preparation = load_worker_preparation()
                worker = preparation.prepare(
                    ordinary=product_base_session_assembly, runtime=runtime_binding,
                    plugin_id=worker_startup.plugin_id,
                    product_owner=worker_startup.factory.product_owner_for_worker(),
                    session_manager=self.session_manager, clock=self.clock,
                    resume_parent_context=self.workspace_startup.worker_resume_parent,
                )
                if worker is not None and worker_startup.query_tool:
                    from loushang.harness.session.agent_product import (
                        prepare_worker_symbol_query_tool,
                    )

                    worker_tool = prepare_worker_symbol_query_tool(
                        worker, plugin_id=worker_startup.plugin_id, registry=registry,
                        create=preparation.make_query_tool,
                        name_conflict=lambda: worker_startup.failure("query_tool_name_conflict"),
                    )

            # Catalog input rollback precedes aborting the unpublished Plugins.
            session = adapter.construct_session(
                product_id=self.product_id,
                session_id=self.session_id,
                base_resource_bundle=bundle,
                construct=partial(
                    construct, runtime, workspace_binding, capability_plugin_assembly,
                    base_plugin_session_assembly, product_base_session_assembly, worker, worker_tool,
                ),
            )
            self._constructed_session = session

            def complete() -> None:
                finish(session, workspace_binding)
                if worker_tool is not None:
                    worker_tool.bind_session(session)

            return AgentProductSessionCompletion(session, complete)
        except BaseException as error:
            if cleanup is not None:
                run_cleanup_steps(error, (cleanup,))
            raise

    async def emit_workspace_audit(self, event: Mapping[str, object]) -> None:
        session = self._constructed_session
        if session is None:
            raise RuntimeError(f"{self.product_label} workspace Session is not yet bound")
        await session.emit_product_tool_audit_event(event)

    def install_deferred_workspace_plugin(
        self,
        session: _StartupSessionT,
        workspace_binding: CapabilityBundleProviderBinding,
        *,
        deferred: DeferredCatalogPlugin[_DeferredGenerationT],
    ) -> None:
        """Connect the admitted Catalog to one dormant workspace capability."""
        startup = self.workspace_startup
        if startup.configuration_plugin_id not in startup.capabilities.deferred:
            return
        generation = deferred.resolve_generation()
        if generation._plugin_id != startup.configuration_plugin_id:
            raise RuntimeError("Deferred Plugin differs from the admitted workspace configuration")
        runtime = self.catalog_selection.runtime
        managed = self.managed
        management_cleanup = managed.deferred_cleanup if managed is not None else None
        roots = self.capability_startup
        state_directory = deferred.state_directory
        def assemble() -> tuple[_PublishedCapabilityComposition, _Cleanup | None]:
            custody: PreparationRootCustody[_CatalogPreparationT] = PreparationRootCustody()
            state_root = custody.prepare_roots(
                state_prefix=None if self.session_manager.persist else f"{roots.temporary_prefix}{state_directory}-",
                private_prefix=None,
                persistent_root=lambda: self._persistent_capability_root() / state_directory,
            )
            try:
                configuration = startup.configure_deferred()
                require_current = (
                    capture_enabled_plugin_recheck(
                        runtime,
                        generation._plugin_id,
                        admission_failure=self.admission_failure,
                    )
                    if runtime is not None
                    else None
                )
                configurations = {generation._plugin_id: configuration}
                if runtime is not None:
                    _, custody.preparation = self.fenced.prepare_capabilities(
                        runtime, None, state_root, configurations, (), resume_parents=None,
                        session_id=self.session_id, clock=self.clock,
                    )
                    if custody.state_root is not None:
                        custody.preparation.state_cleanup = custody.state_cleanup
                else:
                    assert managed is not None
                    custody.preparation = managed.prepare_deferred(
                        configurations, state_root, custody.state_cleanup,
                    )
                return custody.preparation.bind_workspace(
                    workspace_binding=workspace_binding,
                    host_boot_id=self.host_boot_id,
                    tool_modes={generation._capability.capability_id: "on_demand"},
                    clock=self.clock,
                ), require_current
            except BaseException:
                custody.cleanup_preparation_sequentially()
                raise

        generation.install_selected(
            session,
            session_id=self.session_id,
            workspace_binding=workspace_binding,
            assemble=assemble,
            runtime=runtime,
            management_cleanup=management_cleanup,
            retain_cleanup=session._retain_deferred_tool_cleanup,
            install=lambda slot: session._install_deferred_tool_slot(
                slot,
                capability_id=generation._capability.capability_id,
                plugin_id=generation._plugin_id,
                management_cleanup=management_cleanup,
                duplicate_owner=deferred.duplicate_owner,
                invalid_declaration=deferred.invalid_declaration,
            ),
        )

    def finish_root_session(
        self,
        session: _StartupSessionT,
        audit: CwdBoundServicesAudit,
        *,
        runtime_builder: Callable[..., ChildSessionRuntime],
    ) -> None:
        """Publish the audit and install the staged root Tool owners in the handoff."""
        session.cwd_bound_services_audit = audit
        startup = self.workspace_startup
        tools = startup.tools
        if tools.agent_types is None:
            return
        multiagent = startup.multiagent
        assert multiagent is not None
        selected_base = self.base if self.base is not None else self.base_assembly
        manager = self.session_manager
        child_factory = multiagent.create_factory(
            session_dir=manager.get_session_dir(), cwd=manager.get_cwd(),
            tool_registry=tools.registry or WorkspaceToolRegistry(),
            default_model_provider=lambda: session.agent.model, services=self.services,
            approval_resolver=startup.authority.approval_resolver, host_environment=startup.host,
            selected_exact_tool_names=(
                *(selected_base.tool_names if selected_base is not None else ()),
                *session._selected_capability_tool_names(),
            ),
            workspace_leases=multiagent.open_workspace_lease_port(
                cwd=manager.get_cwd(), exec_service=self.services.exec_service,
            ),
            runtime_builder=partial(
                runtime_builder, composition_set=startup.composition,
                stream_fn=startup.agent_inputs["stream_fn"],
                agent_factory=startup.agent_inputs["agent_factory"],
                tool_policy_evaluator=startup.authority.policy_evaluator,
            ),
        )
        multiagent.install(
            session, child_factory=child_factory, agent_types=tools.agent_types,
            register_tools=tools.register_subagent_tools,
        )

    def construct_startup(
        self,
        construction: AgentProductConstructionBinding[AgentT, _StartupSessionT, StandardExtensionT],
        *,
        workspace: CatalogWorkspaceSessionProfile[_StartupSessionT],
        deferred: DeferredCatalogPlugin[_DeferredGenerationT],
        runtime_builder: Callable[..., ChildSessionRuntime],
        blocked_image_placeholder: str,
        read_failure_custodian: Callable[[BaseException], _PreparationFailureCleanup | None],
    ) -> AgentProductConstructionResult[_StartupSessionT, StandardExtensionT]:
        """Construct and publish through this Catalog's original rollback custody."""
        session_factory = self.bind_catalog_workspace_session(
            workspace_profile=workspace,
            finish=partial(self.install_deferred_workspace_plugin, deferred=deferred),
        )
        startup = self.workspace_startup
        construct = replace(construction, default_system_prompt=startup.kernel_prompt).construct
        self.managed = self.prepare_managed(startup, self.clock)
        try:
            prepare_capabilities = (
                self.prepare_managed_startup_capabilities
                if self.workspace_startup.capabilities.eager else None
            )
            base_plugin_id = startup.packages.base_plugin_id
            prepare_fenced = (
                partial(self.prepare_fenced_catalog, base_plugin_id=base_plugin_id)
                if base_plugin_id is not None else None
            )
            selected_plugin_packages = self.selected_base_packages()
            session_manager = self.session_manager
            from loushang.harness.transcript.profile import (
                context_items_to_model_messages,
            )

            return construct(
                **startup.agent_inputs,
                session_factory=session_factory,
                session_id=self.session_id,
                package_product_workspace=session_manager.package_product_workspace(),
                cwd=session_manager.get_cwd(),
                catalog_authoritative=True,
                prepare_catalog_bootstrap_projection=partial(
                    self.prepare_legacy_catalog, prepare_capabilities=prepare_capabilities,
                ),
                prepare_package_product_catalog_bootstrap_projection=prepare_fenced,
                package_product_catalog_failure=(
                    (self.record_admission_failure, f"{self.product_label} Product runtime bootstrap cleanup")
                    if prepare_fenced is not None
                    else None
                ),
                selected_plugin_packages=selected_plugin_packages,
                services=self.services,
                package_materializer=startup.materializer,
                package_product_runtime_factory=startup.packages.factory,
                tools=startup.tools.construction_tools,
                tool_registry=startup.tools.registry,
                append_system_prompt=startup.tools.append_system_prompt,
                restore_history=startup.restore_history,
                set_scoped_models=lambda session, scoped_models: session.set_scoped_models(scoped_models),
                finish_startup=partial(
                    self.finish_root_session, runtime_builder=runtime_builder,
                ),
                convert_to_llm=lambda messages: context_items_to_model_messages(
                    messages,
                    image_placeholder=(
                        blocked_image_placeholder
                        if self.services.settings_manager.get_block_images()
                        else None
                    ),
                ),
            )

        except BaseException as error:
            cleanup = get_session_construction_cleanup(error)
            if cleanup is not None and cleanup.owns_session(self._constructed_session):
                raise
            failure_custodian = read_failure_custodian(error)
            managed = self.managed
            after = (
                f"{self.product_label} base Plugin cleanup",
                self.base_assembly.close if self.base_assembly is not None else None,
            )
            # A retained failure custodian settles its own leases and roots.
            preparation = self.preparation if failure_custodian is None else failure_custodian
            preparation_label = f"{self.product_label} Capability Plugin preparation cleanup"
            steps: tuple[tuple[str, Callable[[], None] | None], ...]
            if preparation is None:
                steps = (
                    (
                        f"{self.product_label} Capability Plugin management-state cleanup",
                        managed.eager_cleanup if managed is not None else None,
                    ),
                    (preparation_label, self.state_cleanup),
                    (
                        f"{self.product_label} {self.capability_startup.private_capability_label} private-state cleanup",
                        self.private_cleanup,
                    ),
                )
            else:
                steps = ((preparation_label, preparation.close),)
            before = (
                f"Deferred {self.product_label} {deferred.capability_label} management-state cleanup",
                managed.deferred_cleanup if managed is not None else None,
            )
            run_cleanup_steps(
                error,
                ((label, cleanup) for label, cleanup in (before, *steps, after) if cleanup is not None),
            )
            raise

    def selected_base_packages(self) -> tuple[SelectedPluginPackageInput, ...]:
        """Expose package inputs from the Base preparation retained by this Catalog."""
        return self.base_assembly.selected_package_inputs() if self.base_assembly is not None else ()
