"""Private Product-root assembly from finalized Plugin selection to compilation."""

from __future__ import annotations

import secrets
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, ClassVar, Generic, Protocol, Self, TypeVar, cast

from loushang.harness.capabilities.consumer_requirements import (
    ProductCompositionCompilation,
)
from loushang.harness.capabilities.contribution_admission import (
    CatalogConsumerContributionSpec,
    OwnerContributionCandidateEnvelope,
    OwnerContributionSpec,
    ResourceContributionSpec,
    _digest_document,
)
from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleProviderBinding,
)
from loushang.harness.capabilities.provider_selection import (
    ProductCapabilityProviderResolver,
    ProductCapabilityProviderSelectionPlanV1,
)
from loushang.harness.capabilities.providers import CapabilityBundleProvider
from loushang.harness.plugin_authoring.consumer_pack import (
    CommandPackDeclarationPayload,
    ToolPackDeclarationPayload,
)
from loushang.harness.plugin_authoring.resource_item import (
    ResourceItemDeclarationPayload,
)
from loushang.harness.resources.plugins.authority import PluginRuntimeResolution
from loushang.harness.resources.plugins.declarations import (
    PluginContributionReservation,
    PluginDeclaration,
)
from loushang.harness.resources.plugins.engine import (
    MANAGED_SKILL_ACTION_CONFIGURATION_KEY,
)
from loushang.harness.resources.plugins.selection import (
    PluginSelection,
    PluginSelectionPlanV2,
)
from loushang.harness.resources.plugins.selection import (
    build_product_plugin_selection_plan as build_product_plugin_selection_plan,
)
from loushang.harness.session._product_composition._constants import (
    _AGENT_HOST_CAPABILITY_IDS,
    _AGENT_HOST_DEFINITIONS,
)
from loushang.harness.session._product_composition.base_plugin import (
    BasePluginContributionSelection as BasePluginContributionSelection,
)
from loushang.harness.session._product_composition.base_plugin import (
    PreparedBasePluginSession as PreparedBasePluginSession,
)
from loushang.harness.session._product_composition.base_plugin import (
    ProductBasePluginPolicy as ProductBasePluginPolicy,
)
from loushang.harness.session._product_composition.base_plugin import (
    StoreBaseSessionCompilation as StoreBaseSessionCompilation,
)
from loushang.harness.session._product_composition.base_plugin import (
    _PreparedBasePluginComposition as _PreparedBasePluginComposition,
)
from loushang.harness.session._product_composition.catalog import (
    CatalogContributionOwnerPolicy as CatalogContributionOwnerPolicy,
)
from loushang.harness.session._product_composition.catalog import (
    CatalogPackageCompiler as CatalogPackageCompiler,
)
from loushang.harness.session._product_composition.catalog import (
    _complete_catalog_plugin_selection_seed as _complete_catalog_plugin_selection_seed,
)
from loushang.harness.session._product_composition.catalog import (
    _finalize_catalog_plugin_plan_seed as _finalize_catalog_plugin_plan_seed,
)
from loushang.harness.session._product_composition.catalog import (
    _prepare_catalog_plugin_plan_seed as _prepare_catalog_plugin_plan_seed,
)
from loushang.harness.session._product_composition.contributions import (
    ProductCompositionAssemblyError as ProductCompositionAssemblyError,
)
from loushang.harness.session._product_composition.contributions import (
    ProductCompositionAssemblyRequest as ProductCompositionAssemblyRequest,
)
from loushang.harness.session._product_composition.contributions import (
    ProductContributionOwnerBinding as ProductContributionOwnerBinding,
)
from loushang.harness.session._product_composition.contributions import (
    ProductOptionalRequirementSelector as ProductOptionalRequirementSelector,
)
from loushang.harness.session._product_composition.contributions import (
    ProductPluginSelectionSeed as ProductPluginSelectionSeed,
)
from loushang.harness.session._product_composition.contributions import (
    _assemble_product_contribution_candidates as _assemble_product_contribution_candidates,
)
from loushang.harness.session._product_composition.contributions import (
    _bind_authority as _bind_authority,
)
from loushang.harness.session._product_composition.contributions import (
    _extend_configured_resource_owner_binding as _extend_configured_resource_owner_binding,
)
from loushang.harness.session._product_composition.contributions import (
    _rebind_resource_owner_trust as _rebind_resource_owner_trust,
)
from loushang.harness.session._product_composition.contributions import (
    _validate_product_plugin_seed_evidence as _validate_product_plugin_seed_evidence,
)
from loushang.harness.session._product_composition.contributions import (
    assemble_product_composition as assemble_product_composition,
)
from loushang.harness.session._product_composition.contributions import (
    prepare_compiled_registration_packs as prepare_compiled_registration_packs,
)
from loushang.harness.session._product_composition.contributions import (
    project_product_owner_candidates as project_product_owner_candidates,
)
from loushang.harness.session._product_composition.data import (
    ProductDataBaseSelection as ProductDataBaseSelection,
)
from loushang.harness.session._product_composition.data import (
    ProductDataResourcePolicy as ProductDataResourcePolicy,
)
from loushang.harness.session._product_composition.data import (
    SelectedProductDataCandidatePreparer as SelectedProductDataCandidatePreparer,
)
from loushang.harness.session._product_composition.data import (
    SelectedProductDataDeclaration as SelectedProductDataDeclaration,
)
from loushang.harness.session._product_composition.data import (
    StandaloneProductDataSelection as StandaloneProductDataSelection,
)
from loushang.harness.session._product_composition.data import (
    _CaptureResourceBodies as _CaptureResourceBodies,
)
from loushang.harness.session._product_composition.data import (
    _complete_product_base_compilation as _complete_product_base_compilation,
)
from loushang.harness.session._product_composition.data import (
    _FencedBaseCompilation as _FencedBaseCompilation,
)
from loushang.harness.session._product_composition.data import (
    _FencedBaseT as _FencedBaseT,
)
from loushang.harness.session._product_composition.data import (
    assemble_agent_data_composition as assemble_agent_data_composition,
)
from loushang.harness.session._product_composition.data import (
    selected_data_declarations as selected_data_declarations,
)
from loushang.harness.session._product_composition.inputs import (
    PreparedAgentSessionOptions,
    _PreparedSessionManager,
)
from loushang.harness.session._product_composition.plan_seed import (
    ProductPluginPlanSeed as ProductPluginPlanSeed,
)
from loushang.harness.session._product_composition.providers import (
    BoundBasePluginSession as BoundBasePluginSession,
)
from loushang.harness.session._product_composition.providers import (
    ProductCapabilityComponentCandidate as ProductCapabilityComponentCandidate,
)
from loushang.harness.session._product_composition.providers import (
    ProductCapabilityProviderOwnerBinding as ProductCapabilityProviderOwnerBinding,
)
from loushang.harness.session._product_composition.providers import (
    ProductCapabilityProviderSelector as ProductCapabilityProviderSelector,
)
from loushang.harness.session._product_composition.providers import (
    ProductPluginCompositionAssembly as ProductPluginCompositionAssembly,
)
from loushang.harness.session._product_composition.providers import (
    ProductPluginCompositionAssemblyRequest as ProductPluginCompositionAssemblyRequest,
)
from loushang.harness.session._product_composition.providers import (
    ProductPluginCompositionPreparation as ProductPluginCompositionPreparation,
)
from loushang.harness.session._product_composition.providers import (
    _PreparedCapabilityProviderCandidate as _PreparedCapabilityProviderCandidate,
)
from loushang.harness.session._product_composition.providers import (
    assemble_product_plugin_composition as assemble_product_plugin_composition,
)
from loushang.harness.session._product_composition.providers import (
    bind_selected_registration_authority as bind_selected_registration_authority,
)
from loushang.harness.session._product_composition.providers import (
    prepare_product_plugin_composition as prepare_product_plugin_composition,
)
from loushang.harness.session._product_composition.worker import (
    _WorkerSessionComposition,
)
from loushang.harness.session._product_composition.workspace import (
    CapabilityWorkspacePlanPolicy as CapabilityWorkspacePlanPolicy,
)
from loushang.harness.session._product_composition.workspace import (
    CapabilityWorkspacePolicy as CapabilityWorkspacePolicy,
)
from loushang.harness.session._product_composition.workspace import (
    _PreparedCapabilityComposition as _PreparedCapabilityComposition,
)
from loushang.harness.session._product_composition.workspace import (
    _WorkspaceApprovalRequest as _WorkspaceApprovalRequest,
)
from loushang.harness.session._product_composition.workspace import (
    require_session_workspace_provider as require_session_workspace_provider,
)
from loushang.harness.session.capability_composition_inputs import (
    SessionCapabilityCompositionInputs,
    validate_session_capability_composition_closure,
)
from loushang.harness.session.composition_evidence import (
    _capture_worker_startup_selection,
    read_composition_receipt,
)
from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
    _PublishedCapabilityComposition,
)

if TYPE_CHECKING:
    from loushang.harness.config.agent import CapabilityMountMode
    from loushang.harness.package_product._selected_plugin_revisions import (
        ProductBaseSelectionEvidence,
        ProductSessionSelection,
    )
    from loushang.harness.package_product.product_local_wheel_runtime import (
        PackageProductSelectedPluginManifestV1,
        PosixLocalWheelProductSessionOwner,
        WindowsLocalWheelProductSessionOwner,
    )
    from loushang.harness.package_product.product_runtime import (
        PackageProductPluginDesiredSelectionV1,
        PackageProductRuntimeBindingV1,
    )
    from loushang.harness.resume_effects import ResumeEffectParentContextV1
    from loushang.harness.session._worker_operator_query import (
        SelectedWorkerOperatorQuery,
    )
    from loushang.harness.session._worker_provider import (
        WorkerSessionInputPreparation,
        _PendingWorkerSessionInputs,
    )
    from loushang.harness.session.agent_product import WorkerSymbolQueryToolExecution
    from loushang.harness.transcript.product_session import ProductTranscriptSession
    from loushang.harness.worker._ordinary_prepare import _PendingLaunch
    from loushang.harness.worker.facet_proxy import _WorkerSymbolFacetConsumer
    from loushang.harness.worker.product_activation import (
        ProductWorkerActivationReceiptV1,
        _WorkerResumeSettlementMethods,
    )


class _PreparedSessionInputs(Protocol):
    @property
    def session_inputs(self) -> SessionCapabilityCompositionInputs: ...


class _PreparedBaseSession(_PreparedSessionInputs, Protocol):
    @property
    def compilation(self) -> ProductBaseSelectionEvidence: ...
    @property
    def workspace_binding(self) -> CapabilityBundleProviderBinding: ...


class _PreparedCapabilitySession(_PreparedSessionInputs, Protocol):
    @property
    def runtime(self) -> PluginRuntimeResolution: ...
    @property
    def selection(self) -> PluginSelection: ...
    @property
    def plugin_assembly(self) -> ProductPluginCompositionAssembly: ...


class _SessionWorkspaceWitness(Protocol):
    @property
    def session_id(self) -> str: ...
    def assert_current(self) -> None: ...


_PreparedCapabilityT = TypeVar("_PreparedCapabilityT", bound=_PreparedCapabilitySession)


class _ExternalSelection(Protocol):
    @property
    def selected_manifests(self) -> tuple[PackageProductSelectedPluginManifestV1, ...]: ...


class _PreparedPlugins(Protocol):
    """Read only the evidence used for admission, without constructing a Session."""

    @property
    def base(self) -> object | None: ...
    @property
    def primary(self) -> object | None: ...
    @property
    def legacy(self) -> object | None: ...
    @property
    def worker(self) -> object | None: ...
    @property
    def worker_tool(self) -> object | None: ...
    @property
    def capabilities(self) -> _PreparedCapabilitySession | None: ...
    @property
    def runtime(self) -> PackageProductRuntimeBindingV1 | None: ...
    @property
    def selected_capabilities(self) -> tuple[PackageProductSelectedPluginManifestV1, ...]: ...
    @property
    def desired(self) -> tuple[PackageProductPluginDesiredSelectionV1, ...]: ...
    @property
    def external(self) -> _ExternalSelection | None: ...
    @property
    def clock(self) -> Callable[[], int] | None: ...
    @property
    def workspace_witness(self) -> _SessionWorkspaceWitness | None: ...


def admit_prepared_product_session(
    *,
    plugins: _PreparedPlugins,
    capability_type: type[_PreparedCapabilityT],
    legacy_base_type: type[object],
    legacy_session_type: type[object],
    product_base_type: type[object],
    load_worker_preparation: Callable[[], OrdinaryWorkerSessionPreparation[Any]] | None,
    session_manager: _PreparedSessionManager,
    construction_options: PreparedAgentSessionOptions,
    workspace_witness_type: type[_SessionWorkspaceWitness],
    product_id: str,
    product_label: str,
) -> ProductSessionSelection:
    """Admit the Catalog's prepared graph and pin its exact Package Product evidence."""
    options = construction_options
    for name in options:
        if name not in PreparedAgentSessionOptions.__annotations__:
            raise TypeError(
                f"{product_label} Session got an unexpected keyword argument {name!r}"
            )
    workspace_binding = options.get("workspace_capability_binding")
    base = cast(_PreparedBaseSession | None, plugins.base)
    capabilities, legacy_base, legacy_session = (
        plugins.capabilities,
        plugins.primary,
        plugins.legacy,
    )
    worker = cast("_WorkerOrdinarySessionBindingMethods | None", plugins.worker)
    runtime, selected_capabilities = plugins.runtime, plugins.selected_capabilities
    for value, expected, label in (
        (capabilities, capability_type, "Capability Plugin assembly"),
        (legacy_base, legacy_base_type, "base Plugin assembly"),
        (legacy_session, legacy_session_type, "base Plugin Session assembly"),
        (base, product_base_type, "base Product Session assembly"),
    ):
        if value is not None and not isinstance(value, expected):
            raise TypeError(f"{product_label} {label} is invalid")
    if base is not None and any((legacy_base, legacy_session)):
        raise ValueError(
            f"{product_label} base Product cannot mix Plugin session routes"
        )

    from loushang.harness.package_product._selected_plugin_revisions import (
        ProductSessionSelection,
    )
    from loushang.harness.package_product.product_runtime import (
        PackageProductRuntimeBindingV1,
    )

    if worker is not None:
        if load_worker_preparation is None:
            raise TypeError(
                f"{product_label} Worker Session preparation is unavailable"
            )
        load_worker_preparation().binding_type._require_prepared(
            base=base,
            worker=worker,
            workspace_binding=workspace_binding,
        )
    if plugins.worker_tool is not None and (
        worker is None or worker.activation_receipt is None
    ):
        raise ValueError(
            f"{product_label} Worker turn Tool requires a selected Worker receipt"
        )
    selected_external = (
        plugins.external.selected_manifests
        if base is None and plugins.external is not None
        else ()
    )
    selected_worker = worker.selected_worker_manifest if worker is not None else None
    if (
        base is not None
        and capabilities is not None
        and (
            capabilities.session_inputs is not base.session_inputs
            or capabilities.selection.plan != base.compilation.plan
            or capabilities.plugin_assembly.product_composition
            is not base.compilation.product_composition
        )
    ):
        raise ValueError(f"{product_label} Product Session composition changed")
    compilation = base.compilation if base is not None else None
    pinned = ProductSessionSelection(
        runtime=runtime,
        desired=plugins.desired,
        base=compilation.selected_manifest if compilation is not None else None,
        capabilities=(
            compilation.selected_capability_manifests
            if compilation is not None
            else selected_capabilities
        ),
        external=(
            compilation.selected_external_data_manifests
            if compilation is not None
            else selected_external
        ),
        worker=selected_worker,
    )
    if capabilities is not None and (
        base is not None or runtime is not None or selected_capabilities
    ):
        # Managed plugins have no Product Package pins.
        pinned.require_prepared_inventory(
            capabilities.runtime.packages, product_label=product_label
        )
    if base is not None:
        if options.get("package_materializer") is not None:
            raise ValueError(
                f"{product_label} base Product cannot use a peer materializer"
            )
        if options.get("initial_resource_catalog_bootstrap") is None:
            raise ValueError(f"{product_label} base Product requires Catalog bootstrap")
        if workspace_binding is not base.workspace_binding:
            raise ValueError(f"{product_label} base Product workspace binding changed")
        if runtime is None:
            raise ValueError(f"{product_label} base Product requires runtime binding")
        if (
            base.compilation.plan.context.scope_id
            != f"session:{session_manager.get_header().conversation_id}"
        ):
            raise ValueError(f"{product_label} base Product Session identity changed")
    if runtime is not None and (
        not isinstance(runtime, PackageProductRuntimeBindingV1)
        or runtime.product_id != product_id
    ):
        raise ValueError(f"{product_label} Product runtime binding is invalid")
    workspace_witness = plugins.workspace_witness
    if workspace_witness is not None:
        if (
            not isinstance(workspace_witness, workspace_witness_type)
            or workspace_witness.session_id
            != session_manager.get_header().conversation_id
        ):
            raise ValueError(
                f"{product_label} Product workspace witness changed Session"
            )
        workspace_witness.assert_current()
    if legacy_base is not None and legacy_session is None and capabilities is None:
        raise ValueError(
            f"{product_label} base Plugin requires one Session composition"
        )
    if plugins.clock is not None and not callable(plugins.clock):
        raise TypeError(f"{product_label} Plugin clock is invalid")
    return pinned


def select_prepared_session_inputs(
    *,
    worker: _WorkerOrdinarySessionBindingMethods | None,
    capabilities: _PreparedSessionInputs | None,
    legacy_base: _PreparedSessionInputs | None,
    product_base: _PreparedSessionInputs | None,
) -> SessionCapabilityCompositionInputs | None:
    """Use the complete Worker or Capability graph before any base-only graph."""
    if worker is not None:
        return worker.combined
    for assembly in (capabilities, legacy_base, product_base):
        if assembly is not None:
            return assembly.session_inputs
    return None


def bind_agent_host_session_inputs(
    compilation: ProductCompositionCompilation,
    workspace_provider: CapabilityBundleProvider,
) -> SessionCapabilityCompositionInputs:
    """Bind a compiled data-only Session to the standard Agent host."""
    context = compilation.authority_context
    providers = (workspace_provider,)
    resolved = ProductCapabilityProviderResolver().resolve(
        ProductCapabilityProviderSelectionPlanV1(
            product_id=context.product_id,
            roots=(),
            choices=(),
            policy_revision=context.product_policy_revision,
        ),
        definitions=_AGENT_HOST_DEFINITIONS,
        admissions=(),
        owner_snapshots=(),
        evaluated_at=context.evaluated_at,
        prebound_providers=providers,
    )
    validate_session_capability_composition_closure(
        compilation,
        resolved,
        host_capability_ids=_AGENT_HOST_CAPABILITY_IDS,
        host_providers=providers,
    )
    return SessionCapabilityCompositionInputs(
        product_composition=compilation,
        resolved_providers=resolved,
        component_requests=(),
    )


_WorkerBindingT = TypeVar(
    "_WorkerBindingT", bound="_WorkerOrdinarySessionBindingMethods"
)


class _StartupReceiptOwner(Protocol):
    def issue(self) -> ProductWorkerActivationReceiptV1 | None: ...
    def _plan_worker_launch(
        self, receipt: ProductWorkerActivationReceiptV1, *, attempt_id: str
    ) -> _PendingLaunch: ...


@dataclass(frozen=True, slots=True)
class _OrdinaryWorkerPlatform:
    """Historical receipt/prepare tuple retained for imports and stored references."""

    receipt_owner_type: type[_StartupReceiptOwner]
    open_receipt_owner: Callable[..., _StartupReceiptOwner]
    prepare_pending: Callable[..., SessionCapabilityCompositionInputs]


@dataclass(frozen=True, slots=True, kw_only=True)
class OrdinaryWorkerSessionPreparation(Generic[_WorkerBindingT]):
    """Bind one Product's Worker admission to the existing Session preparation."""

    session_inputs: WorkerSessionInputPreparation
    transcript_type: type[ProductTranscriptSession]
    ordinary_type: type[_PreparedBaseSession]
    posix: _PendingWorkerSessionInputs[Any, Any, Any, Any]
    windows: _PendingWorkerSessionInputs[Any, Any, Any, Any]
    invalid_inputs: str
    startup_type: str
    startup_label: str
    startup_failure: Callable[[str], RuntimeError]
    eligibility_duration: int
    admission_duration: int
    binding_type: type[_WorkerBindingT]
    query_consumer_type: type[_WorkerSymbolFacetConsumer]
    product_label: str
    turn_tool_name: str
    turn_tool_description: str
    load_query_tool: Callable[[], type[WorkerSymbolQueryToolExecution]]
    load_operator_query: Callable[[], type[SelectedWorkerOperatorQuery[ProductTranscriptSession[Any, Any], Any, Any]]]

    def make_query_tool(self, plugin_id: str) -> WorkerSymbolQueryToolExecution:
        """Use the same query contract that admits this Worker into the graph."""
        tool_type = self.load_query_tool()

        profile = self.session_inputs.query_profile
        return tool_type(
            plugin_id,
            product_label=self.product_label,
            name=self.turn_tool_name,
            description=self.turn_tool_description,
            query_profile=profile,
        )

    @property
    def composition(self) -> _WorkerSessionComposition:
        return self.session_inputs.worker_composition

    def bind_operator_query(
        self,
    ) -> SelectedWorkerOperatorQuery[ProductTranscriptSession[Any, Any], Any, Any]:
        """Use this Session preparation's Transcript and exact POSIX receipt owner."""
        query_type = self.load_operator_query()

        receipt_owner = self.posix.receipt_owner_type
        return query_type(
            transcript_type=self.transcript_type,
            open_receipt_owner=lambda **inputs: receipt_owner._open_product_selected(
                **inputs
            ),
            session_inputs=self.session_inputs,
            consumer_type=self.query_consumer_type,
        )

    def prepare(
        self,
        *,
        product_owner: PosixLocalWheelProductSessionOwner
        | WindowsLocalWheelProductSessionOwner,
        runtime: PackageProductRuntimeBindingV1,
        session_manager: object,
        plugin_id: str,
        ordinary: _PreparedBaseSession,
        clock: Callable[[], int],
        resume_parent_context: ResumeEffectParentContextV1 | None = None,
    ) -> _WorkerBindingT:
        """Prove one receipt and compile its deferred Worker into the Session graph."""
        from loushang.harness.package_product._application_runtime import (
            is_explicit_worker_plugin_id,
        )
        from loushang.harness.package_product._worker_product_authority import (
            _issue_selected_worker_receipt,
        )
        from loushang.harness.package_product.product_local_wheel_runtime import (
            PosixLocalWheelProductSessionOwner,
            WindowsLocalWheelProductSessionOwner,
        )
        from loushang.harness.package_product.product_runtime import (
            PackageProductRuntimeBindingV1,
        )
        from loushang.harness.resume_effects import ResumeEffectParentContextV1

        native_type = type(product_owner)
        if (
            native_type
            not in (
                PosixLocalWheelProductSessionOwner,
                WindowsLocalWheelProductSessionOwner,
            )
            or not isinstance(runtime, PackageProductRuntimeBindingV1)
            or not isinstance(session_manager, self.transcript_type)
            or not isinstance(ordinary, self.ordinary_type)
            or not is_explicit_worker_plugin_id(plugin_id)
            or not callable(clock)
            or (
                resume_parent_context is not None
                and type(resume_parent_context) is not ResumeEffectParentContextV1
            )
        ):
            raise TypeError(self.invalid_inputs)
        platform = (
            self.windows
            if native_type is WindowsLocalWheelProductSessionOwner
            else self.posix
        )
        startup_failure = self.startup_failure
        if not session_manager.is_persisted():
            raise startup_failure("transcript_not_materialized")
        base_context = ordinary.session_inputs.product_composition.authority_context
        plan_context = ordinary.compilation.plan.context
        if (
            runtime.session_id != session_manager.get_header().conversation_id
            or plan_context.scope_id != f"session:{runtime.session_id}"
            or base_context.product_policy_revision != plan_context.policy_revision
        ):
            raise startup_failure("product_scope_changed")
        startup = read_composition_receipt(
            session_manager.get_entries(),
            extension_type=self.startup_type,
            label=self.startup_label,
        )
        if startup is None and session_manager.get_entries():
            raise startup_failure("startup_provenance_missing")
        owner, receipt = _issue_selected_worker_receipt(
            platform.receipt_owner_type._open_product_selected,
            product_owner=product_owner,
            runtime=runtime,
            plugin_id=plugin_id,
            session_dir=session_manager.get_session_dir(),
            session_manager=session_manager,
            active_session=True,
        )
        if receipt is None:
            raise startup_failure("candidate_not_allowed")
        settlement = (
            platform.resume_settlement_type(
                receipt=receipt, context=resume_parent_context
            )
            if resume_parent_context is not None
            else None
        )
        selected = _capture_worker_startup_selection(
            runtime=runtime,
            plugin_id=plugin_id,
            receipt=receipt,
            existing_startup=startup,
            failure=startup_failure,
        )
        base_policy = platform.base_policy_type(
            base=ordinary.compilation, receipt_owner=owner, receipt=receipt
        )
        provider_owner = self.composition.make_provider_owner()
        resolved, evaluated_at = self.composition.resolve_provider(
            owner=provider_owner,
            receipt_owner=owner,
            receipt=receipt,
            plugin_id=plugin_id,
            clock=lambda: base_context.evaluated_at,
            eligibility_duration=self.eligibility_duration,
            admission_duration=self.admission_duration,
            base_policy_binding=base_policy,
        )
        assert type(owner) is platform.receipt_owner_type
        pending = owner._plan_worker_launch(receipt, attempt_id=secrets.token_hex(16))
        worker = platform.prepare(
            resolved_providers=resolved,
            provider_owner=provider_owner,
            receipt_owner=owner,
            receipt=receipt,
            pending_launch=pending,
            evaluated_at=evaluated_at,
            clock=clock,
            base_policy_binding=base_policy,
            resume_parent_context=resume_parent_context,
            resume_settlement=settlement,
        )
        combined = self.composition.compose_selected(
            ordinary=ordinary.session_inputs,
            worker=worker,
            workspace_binding=ordinary.workspace_binding,
        )
        return self.binding_type(
            ordinary=ordinary.session_inputs,
            combined=combined,
            workspace_binding=ordinary.workspace_binding,
            selected_worker_manifest=selected,
            activation_receipt=receipt,
            resume_settlement=settlement,
        )


@dataclass(frozen=True, slots=True)
class _WorkerOrdinarySessionBindingMethods:
    """Readmit a Product's existing ordinary graph with its selected Worker."""

    _composition: ClassVar[_WorkerSessionComposition]
    _worker_session_label: ClassVar[str]
    ordinary: SessionCapabilityCompositionInputs
    combined: SessionCapabilityCompositionInputs
    workspace_binding: CapabilityBundleProviderBinding
    selected_worker_manifest: PackageProductSelectedPluginManifestV1 | None = None
    activation_receipt: ProductWorkerActivationReceiptV1 | None = None
    resume_settlement: _WorkerResumeSettlementMethods | None = None

    def __post_init__(self) -> None:
        """Check that the graph and its selected Worker evidence agree."""
        self._composition.validate(
            ordinary=self.ordinary,
            combined=self.combined,
            workspace_binding=self.workspace_binding,
        )
        selected, receipt = self.selected_worker_manifest, self.activation_receipt
        label = self._worker_session_label
        if (selected is None) != (receipt is None):
            raise ValueError(f"{label} Worker selection evidence is incomplete")
        if self.resume_settlement is not None and receipt is None:
            raise ValueError(f"{label} Worker Resume settlement lacks a receipt")
        if (
            selected is not None
            and receipt is not None
            and (
                selected.snapshot.installation_key.plugin_id != receipt.policy.plugin_id
                or selected.snapshot.root_ref.artifact_digest
                != receipt.policy.plugin_revision_digest
            )
        ):
            raise ValueError(f"{label} Worker selection evidence changed")

    @classmethod
    def _require_prepared(
        cls,
        *,
        base: _PreparedBaseSession | None,
        worker: Self,
        workspace_binding: CapabilityBundleProviderBinding | None,
    ) -> None:
        """Readmit the original ordinary and Worker graph at Session construction."""
        label = cls._worker_session_label
        if (
            not isinstance(worker, cls)
            or base is None
            or worker.ordinary is not base.session_inputs
            or workspace_binding is not base.workspace_binding
            or worker.workspace_binding is not workspace_binding
        ):
            raise ValueError(f"{label} Product Worker ordinary Session changed")
        cls._composition.validate(
            ordinary=worker.ordinary,
            combined=worker.combined,
            workspace_binding=cast(CapabilityBundleProviderBinding, workspace_binding),
        )


_CapabilityAssemblyT = TypeVar(
    "_CapabilityAssemblyT", bound=_PublishedCapabilityComposition
)


_WorkspaceBaseT = TypeVar("_WorkspaceBaseT", bound="ProductBaseSelectionEvidence")


@dataclass(frozen=True)
class ProductWorkspaceBaseSession(Generic[_WorkspaceBaseT]):
    """Bind a Store base to the standalone host graph or the prepared Plugin graph."""

    __slots__ = ()
    compilation: _WorkspaceBaseT = field(repr=False)
    workspace_binding: CapabilityBundleProviderBinding = field(repr=False)
    session_inputs: SessionCapabilityCompositionInputs

    @classmethod
    def bind_base(
        cls,
        compilation: _WorkspaceBaseT,
        workspace_binding: CapabilityBundleProviderBinding,
        *,
        label: str,
    ) -> Self:
        provider = require_session_workspace_provider(
            workspace_binding,
            invalid_binding=f"{label} requires a workspace binding",
            wrong_provider=f"{label} host Provider is not workspace",
        )
        return cls(
            compilation=compilation,
            workspace_binding=workspace_binding,
            session_inputs=bind_agent_host_session_inputs(
                compilation.product_composition, provider
            ),
        )

    @classmethod
    def bind_with_capabilities(
        cls,
        capability: _PreparedCapabilityComposition[_CapabilityAssemblyT],
        workspace_binding: CapabilityBundleProviderBinding,
        *,
        base: _WorkspaceBaseT,
        host_boot_id: str,
        tool_modes: Mapping[str, CapabilityMountMode],
        clock: Callable[[], int],
    ) -> tuple[Self, _CapabilityAssemblyT]:
        def complete(
            assembly: _CapabilityAssemblyT,
        ) -> tuple[Self, _CapabilityAssemblyT]:
            base_session = cls(
                compilation=base,
                workspace_binding=workspace_binding,
                session_inputs=assembly.session_inputs,
            )
            return base_session, assembly

        return capability._bind_workspace_provider(
            workspace_binding,
            host_boot_id=host_boot_id,
            tool_modes=tool_modes,
            clock=clock,
            complete=complete,
        )


__all__: list[str] = []


def prepare_product_selected_contribution_candidate(
    selected: PackageProductSelectedPluginManifestV1,
    plan: PluginSelectionPlanV2,
    reservation: PluginContributionReservation,
    declaration: PluginDeclaration,
    *,
    product_label: str,
    selection_error_code: str,
    missing_resource_error_code: str,
    make_error: Callable[[str, str], Exception],
) -> OwnerContributionCandidateEnvelope:
    """Project one captured Product declaration into its exact owner evidence."""
    snapshot = selected.snapshot
    manifest = selected.manifest
    if declaration.plugin_id != manifest.name:
        raise make_error(
            "Selected Product declaration changed Plugin identity", selection_error_code
        )
    contribution: OwnerContributionSpec
    payload = declaration.to_dict()["payload"]
    if declaration.kind == "resource_item":
        resource = ResourceItemDeclarationPayload.from_dict(payload)
        resource_root = selected.manifest.root_relative_path.as_posix()
        locator = (
            resource.locator
            if resource_root == "."
            else f"{resource_root}/{resource.locator}"
        )
        files = {path for path, _ in selected.snapshot.files}
        if resource.locator_kind == "file":
            valid = locator in files
        else:
            valid = locator not in files and any(
                (path.startswith(f"{locator}/") for path in files)
            )
        if not valid:
            raise make_error(
                f"Selected {product_label} Resource locator is outside the Product root",
                missing_resource_error_code,
            )
        contribution = ResourceContributionSpec(
            resource_kind=resource.resource_kind,
            locator=resource.locator,
            locator_kind=resource.locator_kind,
            media_type=resource.media_type,
            schema_id=resource.schema_id,
            schema_version=resource.schema_version,
            managed_skill_actions=reservation.configuration.get(
                MANAGED_SKILL_ACTION_CONFIGURATION_KEY
            )
            is True,
        )
        owner_namespace = resource.owner_namespace
    elif declaration.kind in {"tool_pack", "command_pack"}:
        consumer = (
            ToolPackDeclarationPayload.from_dict(payload)
            if declaration.kind == "tool_pack"
            else CommandPackDeclarationPayload.from_dict(payload)
        )
        contribution = CatalogConsumerContributionSpec(
            contribution_kind="tool_pack"
            if declaration.kind == "tool_pack"
            else "command_pack",
            catalog_id=consumer.catalog_id,
            catalog_revision=consumer.catalog_revision,
            item_ids=consumer.item_ids,
            requirements=consumer.requirements,
        )
        owner_namespace = consumer.owner_namespace
    else:
        raise make_error(
            f"Selected {product_label} contribution kind is unsupported",
            selection_error_code,
        )
    if owner_namespace != reservation.owner or reservation.requested_authorities:
        raise make_error(
            f"Selected {product_label} owner or authority changed", selection_error_code
        )
    root = manifest.root_relative_path.as_posix()
    source_path = reservation.declaration_source.relative_path.as_posix()
    document_path = source_path if root == "." else f"{root}/{source_path}"
    document = dict(selected.declaration_documents)[document_path]
    evidence_fingerprint = _digest_document(
        "loushang.product-selected-declaration-evidence/v1",
        {
            "committedSetId": snapshot.committed_record.committed_set.set_id,
            "declarationFingerprint": declaration.fingerprint,
            "documentBytesDigest": document.bytes_digest,
            "documentPath": document_path,
            "reservationFingerprint": reservation.fingerprint,
            "rootRef": snapshot.root_ref.to_dict(),
        },
    )
    trust = next(
        (
            item
            for item in plan.source_trust_snapshots
            if item.plugin_id == manifest.name
        )
    )
    candidate_fingerprint = _digest_document(
        "loushang.product-selected-plugin-candidate/v1",
        {
            "declarationEvidenceFingerprint": evidence_fingerprint,
            "declarationFingerprint": declaration.fingerprint,
            "instanceRevisionRef": snapshot.instance_revision_ref.to_dict(),
            "packageSourceIdentity": trust.package_source_identity,
            "policyRevision": plan.context.policy_revision,
            "productId": plan.context.product_id,
            "scopeId": plan.context.scope_id,
            "sourceTrustClass": trust.source_trust_class,
            "sourceTrustPolicyRevision": trust.source_trust_policy_revision,
        },
    )
    return OwnerContributionCandidateEnvelope(
        owner_id=reservation.owner,
        plugin_id=manifest.name,
        contribution_id=reservation.contribution_id,
        contribution=contribution,
        plugin_candidate_fingerprint=candidate_fingerprint,
        declaration_fingerprint=declaration.fingerprint,
        declaration_evidence_fingerprint=evidence_fingerprint,
        package_content_digest=snapshot.package_revision.package_content_digest,
        dependency_lock_digest=snapshot.package_revision.dependency_lock_digest,
        product_id=plan.context.product_id,
        scope_id=plan.context.scope_id,
        product_policy_revision=plan.context.policy_revision,
        instance_revision_ref=snapshot.instance_revision_ref,
        package_source_identity=trust.package_source_identity,
        source_trust_class=trust.source_trust_class,
        source_trust_policy_revision=trust.source_trust_policy_revision,
        source_trusted=trust.trusted,
    )
