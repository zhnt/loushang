"""Shared startup authorities, preparation ports and catalog inputs."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, Generic, Literal, Protocol, TypeVar

from loushang.harness.capabilities.consumer_requirements import (
    ProductCompositionCompilation,
)
from loushang.harness.package_product._selected_plugin_revisions import (
    FencedResourceCompilers,
    ProductBaseSelectionEvidence,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeBindingV1,
)
from loushang.harness.resource_catalog.bootstrap_projection import (
    _InstalledResourceCompilation,
)
from loushang.harness.resources.packages.materializer import PackageMaterializer
from loushang.harness.session._resume_continuation import _ResumeBootstrapWriter
from loushang.harness.session._startup.publication import (
    SessionCompositionExtension,
    _CatalogDataT,
    _CatalogSeedSource,
)
from loushang.harness.session._startup.roots import _PreparedStartupPlugin
from loushang.harness.session.bootstrap_services import (
    BootstrapServices,
    _AttachedWorkspaceExecutionRoots,
)
from loushang.harness.session.bootstrap_utils import (
    _BasePluginStartupProfile,
    _WorkspaceToolBase,
)
from loushang.harness.session.composition_evidence import _CompositionSetPlanRecord
from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
    _PublishedCapabilityComposition,
)
from loushang.harness.workspace.exec import ExecService

if TYPE_CHECKING:
    from loushang.foundation.host_environment import HostEnvironment
    from loushang.harness.approval import InteractiveApprovalResolver
    from loushang.harness.capabilities.provider_binding import (
        CapabilityBundleProviderBinding,
    )
    from loushang.harness.config.agent import CapabilityMountMode, SettingsManager
    from loushang.harness.conversation import ConversationHeader
    from loushang.harness.multiagent import (
        AgentTypeRegistry,
        DelegatedExecutionProfile,
        WorkspaceLeasePort,
    )
    from loushang.harness.policy import PolicyEvaluator
    from loushang.harness.sandbox.runtime import SandboxExecutionRuntime
    from loushang.harness.session._product_composition.contributions import (
        ProductPluginSelectionSeed,
    )
    from loushang.harness.session._product_composition.plan_seed import (
        ProductPluginPlanSeed,
    )
    from loushang.harness.session.agent_product import AgentProductSession
    from loushang.harness.session.multiagent import SessionSubagentFactory
    from loushang.harness.session.subagent import _InstallRootMultiagent
    from loushang.harness.session.tool_owner_binding import (
        _DeferredSessionCapabilityGeneration,
    )
    from loushang.harness.tools.process_hosting import ProcessAuditSink


InteractiveAdmission = Literal["pending", "optional", "normal"]
AgentT = TypeVar("AgentT")


class _ManagedStartupLayout(Protocol):
    def matches_package_materializer(self, materializer: PackageMaterializer) -> bool: ...
    def open_package_materializer(self, materializer_type: type[_MaterializerT]) -> _MaterializerT: ...


class _ManagedStartupSession(Protocol):
    @property
    def persist(self) -> bool: ...

    def get_cwd(self) -> str: ...
    def package_product_workspace(self) -> Path: ...
    def legacy_plugin_workspace(self) -> Path | None: ...


_LayoutT = TypeVar("_LayoutT", bound=_ManagedStartupLayout)
_LayoutCo = TypeVar("_LayoutCo", bound=_ManagedStartupLayout, covariant=True)
_MaterializerT = TypeVar("_MaterializerT", bound=PackageMaterializer)
_MaterializerContra = TypeVar("_MaterializerContra", bound=PackageMaterializer, contravariant=True)
_StartupCompositionT = TypeVar("_StartupCompositionT", bound=_CompositionSetPlanRecord[Any, Any])
_Cleanup = Callable[[], None]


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


_ManagedRequestCo = TypeVar("_ManagedRequestCo", covariant=True)


class _ManagedRequestFactory(Protocol[_ManagedRequestCo]):
    def __call__(
        self, *, clock: Callable[[], int], plugin_ids: frozenset[str],
        product_policy_revision: str = ...,
    ) -> _ManagedRequestCo: ...


_StartupSessionT = TypeVar("_StartupSessionT", bound="AgentProductSession")
_RuntimeResultT = TypeVar("_RuntimeResultT")


class _CatalogBaseCompilation(
    ProductBaseSelectionEvidence, _InstalledResourceCompilation, _WorkspaceToolBase, Protocol,
):
    pass


_CatalogBaseT = TypeVar("_CatalogBaseT", bound=_CatalogBaseCompilation)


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


_WorkspaceConfigurationCo = TypeVar("_WorkspaceConfigurationCo", covariant=True)
_CatalogPolicyT = TypeVar("_CatalogPolicyT", bound=_CatalogSourcePolicy)
_DeferredGenerationT = TypeVar(
    "_DeferredGenerationT", bound="_DeferredSessionCapabilityGeneration[Any, Any]"
)


_WorkspaceAssemblyCo = TypeVar("_WorkspaceAssemblyCo", covariant=True)
_CapabilityAssemblyT = TypeVar("_CapabilityAssemblyT", bound=_PublishedCapabilityComposition)


class _WorkerStartupTranscript(Protocol):
    @property
    def persist(self) -> bool: ...

    def is_persisted(self) -> bool: ...


_CatalogTranscriptT = TypeVar("_CatalogTranscriptT", bound="_CatalogStartupSession")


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
    persistent_root: Callable[[_CatalogStartupSession, str], Path]
    managed_private_root: Callable[[_ManagedStartupSession, PackageProductRuntimeBindingV1, str], Path]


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


@dataclass(frozen=True, slots=True, kw_only=True)
class LegacyCatalogPreparation(Generic[_StartupRequestT]):
    default_revision: str
    make_request: _ManagedRequestFactory[_StartupRequestT]
    management_disabled: Callable[[Exception], bool]
    reconcile_compatibility: Callable[[_ManagedStartupSession, SettingsManager, bool], None]
