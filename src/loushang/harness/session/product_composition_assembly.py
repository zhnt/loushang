"""Private Product-root assembly from finalized Plugin selection to compilation."""

from __future__ import annotations

import secrets
from abc import ABC, abstractmethod
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import Field, dataclass, field, fields, replace
from functools import partial
from itertools import chain
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Generic,
    Protocol,
    Self,
    TypedDict,
    TypeVar,
    cast,
)

from loushang.harness.capabilities import (
    MODEL_INPUT_CAPABILITY_DEFINITION,
    WORKSPACE_CAPABILITY_DEFINITION,
)
from loushang.harness.capabilities.component_host import (
    CapabilityActivationApprovalIssuer,
    CapabilityComponentHost,
)
from loushang.harness.capabilities.consumer_requirements import (
    ProductCapabilityConsumerRequirementPreview,
    ProductCapabilityOptionalRequirementChoice,
    ProductCompositionAuthorityContext,
    ProductCompositionCompilation,
    ProductCompositionCompiler,
)
from loushang.harness.capabilities.contracts import (
    CapabilityDefinition,
    CapabilityRequirement,
)
from loushang.harness.capabilities.contribution_admission import (
    CatalogConsumerContributionSpec,
    OwnerContributionAdmissionRecord,
    OwnerContributionAuthority,
    OwnerContributionCandidateEnvelope,
    OwnerContributionKind,
    OwnerContributionSnapshot,
    OwnerContributionSpec,
    ResourceContributionSpec,
    _digest_document,
)
from loushang.harness.capabilities.provider_admission import (
    CapabilityProviderAdmissionRecord,
    CapabilityProviderCandidateEnvelope,
    CapabilityProviderOwnerAuthority,
    CapabilityProviderOwnerPolicy,
    CapabilityProviderOwnerSnapshot,
    _admit_provider_for_duration,
)
from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleProviderBinding,
)
from loushang.harness.capabilities.provider_selection import (
    ProductCapabilityProviderChoice,
    ProductCapabilityProviderResolver,
    ProductCapabilityProviderSelectionPlanV1,
    ResolvedCapabilityProvider,
    ResolvedCapabilityProviderSet,
)
from loushang.harness.capabilities.providers import CapabilityBundleProvider
from loushang.harness.environment import HostEnvironment
from loushang.harness.plugin_authoring.consumer_pack import (
    CommandPackDeclarationPayload,
    ToolPackDeclarationPayload,
)
from loushang.harness.plugin_authoring.contribution_admission import (
    prepare_owner_contribution_candidate,
)
from loushang.harness.plugin_authoring.host import PluginDeclarationHost
from loushang.harness.plugin_authoring.provider_admission import (
    prepare_capability_provider_candidate,
)
from loushang.harness.plugin_authoring.resource_item import (
    ResourceItemDeclarationPayload,
)
from loushang.harness.resource_catalog.product_snapshot_source import (
    ProductSelectedResourceInput,
    project_base_resource_inputs,
    read_captured_resource_body,
    validate_base_resource_selection,
)
from loushang.harness.resources._catalog_input_receipt import (
    ResourceCatalogInputReceipt,
)
from loushang.harness.resources.packages.roots import SelectedPluginPackageInput
from loushang.harness.resources.plugins.authority import (
    PluginRuntimeResolution,
)
from loushang.harness.resources.plugins.contribution_types import (
    PLUGIN_OWNER_CONTRIBUTION_KINDS,
)
from loushang.harness.resources.plugins.declarations import (
    PluginContributionReservation,
    PluginDeclaration,
)
from loushang.harness.resources.plugins.engine import (
    MANAGED_SKILL_ACTION_CONFIGURATION_KEY,
)
from loushang.harness.resources.plugins.selection import (
    PendingOnlyPluginExecutionDecisionLookup,
    PluginContributionRef,
    PluginEffectiveConfigurationEntry,
    PluginEffectiveConfigurationSetV1,
    PluginInstanceRevisionRef,
    PluginPreflightContextV1,
    PluginSelection,
    PluginSelectionPlanV2,
    PluginSourceTrustSnapshotV1,
    build_product_data_selection_plan,
)
from loushang.harness.resources.plugins.selection import (
    build_product_plugin_selection_plan as build_product_plugin_selection_plan,
)
from loushang.harness.resources.plugins.types import (
    PluginSourceBinding,
    PublishedPluginPackage,
)
from loushang.harness.session._cleanup import run_cleanup_steps
from loushang.harness.session.bootstrap_utils import _BasePluginStartupProfile
from loushang.harness.session.capability_composition_inputs import (
    SessionCapabilityComponentRequest,
    SessionCapabilityCompositionInputs,
    SessionCapabilityOwnerAuthorityGate,
    SessionCapabilityWorkerComponentRequest,
    validate_session_capability_composition_closure,
)
from loushang.harness.session.composition_evidence import (
    _capture_worker_startup_selection,
    _CompositionSetPlanRecord,
    read_composition_receipt,
)
from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
    _CleanupFlags,
    _PreparationFailureCleanup,
    _PreparedCompositionCleanup,
    _PublishedCapabilityComposition,
)
from loushang.harness.session.plugin_lifecycle._session_lease import (
    _RuntimeClaimingBaseLease,
)
from loushang.harness.tools.workspace.factory import ToolsOptions, WorkspaceToolProfile
from loushang.harness.tools.workspace.selection import platform_tool_profile

if TYPE_CHECKING:
    from loushang.harness.approval._plugin_resume_parents import (
        _PluginResumeParentMethods,
    )
    from loushang.harness.approval.plugin_execution import PluginApprovalAuthorizationV1
    from loushang.harness.config.agent import CapabilityMountMode
    from loushang.harness.package_product._selected_plugin_revisions import (
        ProductBaseSelectionEvidence,
        ProductSelectedRevisions,
        ProductSessionSelection,
    )
    from loushang.harness.package_product._worker_product_authority import (
        _ProductWorkerBasePolicyGuard,
    )
    from loushang.harness.package_product.product_local_wheel_runtime import (
        PackageProductSelectedPluginManifestV1,
        PosixLocalWheelProductSessionOwner,
        WindowsLocalWheelProductSessionOwner,
    )
    from loushang.harness.package_product.product_runtime import (
        PackageProductRuntimeBindingV1,
    )
    from loushang.harness.plugin_authoring.host import PluginDefinitionApprovalIssuer
    from loushang.harness.plugin_management.assembly import (
        _ManagedCapabilitySpec,
        _ManagedPluginErrors,
        _ManagedPluginLifecycle,
    )
    from loushang.harness.plugin_management.records import (
        PluginInstallationKeyV1,
        PluginPackageRevisionRefV1,
    )
    from loushang.harness.resource_catalog.product_snapshot_source import (
        CapturedProductResourceBody,
    )
    from loushang.harness.resources.packages.materializer import PackageMaterializer
    from loushang.harness.resources.plugins.distribution_evidence import (
        InstalledPythonDistributionEvidenceResolver,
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
    from loushang.harness.session.bootstrap_construction import (
        CatalogPreparedSessionPlugins,
        PreparedAgentSessionOptions,
        _PreparedSessionManager,
    )
    from loushang.harness.session.plugin_lifecycle._session_lease import (
        _PluginSessionLease,
    )
    from loushang.harness.session.tool_owner_binding import (
        SessionCapabilityToolPack,
        _ReservedToolPackOwner,
    )
    from loushang.harness.transcript.product_session import ProductTranscriptSession
    from loushang.harness.worker._ordinary_prepare import _PendingLaunch
    from loushang.harness.worker.facet_owner import WorkerSymbolQueryProfile
    from loushang.harness.worker.facet_proxy import _WorkerSymbolFacetConsumer
    from loushang.harness.worker.product_activation import (
        ProductWorkerActivationReceiptV1,
        _WorkerResumeSettlementMethods,
    )


ProductOptionalRequirementSelector = Callable[
    [ProductCapabilityConsumerRequirementPreview],
    tuple[ProductCapabilityOptionalRequirementChoice, ...],
]
ProductCapabilityProviderSelector = Callable[
    [tuple[CapabilityProviderAdmissionRecord, ...]],
    tuple[ProductCapabilityProviderChoice, ...],
]
_ToolPackOwnerT = TypeVar("_ToolPackOwnerT")
_CommandPackOwnerT = TypeVar("_CommandPackOwnerT")
_RegistrationOwnersT = TypeVar("_RegistrationOwnersT")


_AGENT_HOST_DEFINITIONS = (
    MODEL_INPUT_CAPABILITY_DEFINITION,
    WORKSPACE_CAPABILITY_DEFINITION,
)
_AGENT_HOST_REQUIRED_ROOTS = (MODEL_INPUT_CAPABILITY_DEFINITION.capability_id,)
_AGENT_HOST_CAPABILITY_IDS = tuple(
    definition.capability_id for definition in _AGENT_HOST_DEFINITIONS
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
_CatalogPluginsT = TypeVar("_CatalogPluginsT", bound="CatalogPreparedSessionPlugins[Any, Any, Any, Any, Any, Any, Any]")


def admit_prepared_product_session(
    *,
    plugins: _CatalogPluginsT,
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
    from loushang.harness.session.bootstrap_construction import (
        PreparedAgentSessionOptions,
    )

    options = construction_options
    for name in options:
        if name not in PreparedAgentSessionOptions.__annotations__:
            raise TypeError(f"{product_label} Session got an unexpected keyword argument {name!r}")
    workspace_binding = options.get("workspace_capability_binding")
    base = cast(_PreparedBaseSession | None, plugins.base)
    capabilities, legacy_base, legacy_session = plugins.capabilities, plugins.primary, plugins.legacy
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
        raise ValueError(f"{product_label} base Product cannot mix Plugin session routes")

    from loushang.harness.package_product._selected_plugin_revisions import (
        ProductSessionSelection,
    )
    from loushang.harness.package_product.product_runtime import (
        PackageProductRuntimeBindingV1,
    )

    if worker is not None:
        if load_worker_preparation is None:
            raise TypeError(f"{product_label} Worker Session preparation is unavailable")
        load_worker_preparation().binding_type._require_prepared(
            base=base,
            worker=worker,
            workspace_binding=workspace_binding,
        )
    if plugins.worker_tool is not None and (worker is None or worker.activation_receipt is None):
        raise ValueError(f"{product_label} Worker turn Tool requires a selected Worker receipt")
    selected_external = (
        plugins.external.selected_manifests if base is None and plugins.external is not None else ()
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
            or workspace_witness.session_id != session_manager.get_header().conversation_id
        ):
            raise ValueError(f"{product_label} Product workspace witness changed Session")
        workspace_witness.assert_current()
    if legacy_base is not None and legacy_session is None and capabilities is None:
        raise ValueError(f"{product_label} base Plugin requires one Session composition")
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


def require_session_workspace_provider(
    binding: CapabilityBundleProviderBinding,
    *,
    invalid_binding: str,
    wrong_provider: str,
) -> CapabilityBundleProvider:
    """Admit only the standard workspace Provider for Product host assembly."""
    if not isinstance(binding, CapabilityBundleProviderBinding):
        raise TypeError(invalid_binding)
    provider = binding.provider
    if provider.capability_id != WORKSPACE_CAPABILITY_DEFINITION.capability_id:
        raise ValueError(wrong_provider)
    return provider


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


_WorkerBindingT = TypeVar("_WorkerBindingT", bound="_WorkerOrdinarySessionBindingMethods")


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


@dataclass(frozen=True, slots=True)
class _WorkerSessionComposition:
    """Join one admitted Worker without replacing ordinary Session facts.

    Product policy supplies the Provider and Consumer contract and legacy
    errors. Compilation, selection and closure retain their existing owners.
    This object owns no activation, process or graph-publication lifetime.
    """

    product_id: str
    worker_requirement: CapabilityRequirement
    error_type: type[RuntimeError]
    error_prefix: str
    invalid_composition_inputs: str
    invalid_session_inputs: str
    worker_definition: CapabilityDefinition = field(repr=False, compare=False)
    make_provider: Callable[[str], CapabilityBundleProvider] = field(
        repr=False, compare=False
    )
    make_provider_owner: Callable[[], CapabilityProviderOwnerAuthority] = field(
        repr=False, compare=False
    )
    read_candidate: Callable[..., CapabilityProviderCandidateEnvelope] = field(
        repr=False, compare=False
    )

    @classmethod
    def for_symbol_query(
        cls,
        profile: WorkerSymbolQueryProfile,
        *,
        product_id: str,
        read_candidate: Callable[..., CapabilityProviderCandidateEnvelope],
        error_type: type[RuntimeError],
        error_prefix: str,
        invalid_composition_inputs: str,
        invalid_session_inputs: str,
    ) -> Self:
        """Assemble the Provider and Consumer from the same admitted query contract."""
        return cls(
            product_id=product_id, worker_requirement=profile.requirement,
            worker_definition=profile.definition, make_provider=profile.provider,
            make_provider_owner=profile.owner_authority, read_candidate=read_candidate,
            error_type=error_type, error_prefix=error_prefix,
            invalid_composition_inputs=invalid_composition_inputs,
            invalid_session_inputs=invalid_session_inputs,
        )

    def __getstate__(self) -> list[object]:
        # Saved compose/validate methods may have only the original slots.
        return [getattr(self, item.name) for item in fields(self) if hasattr(self, item.name)]

    def resolve_provider(
        self,
        *,
        owner: CapabilityProviderOwnerAuthority,
        receipt_owner: object,
        receipt: ProductWorkerActivationReceiptV1,
        plugin_id: str,
        clock: Callable[[], int],
        eligibility_duration: int,
        admission_duration: int,
        base_policy_binding: _ProductWorkerBasePolicyGuard | None = None,
    ) -> tuple[ResolvedCapabilityProviderSet, int]:
        """Prove the selected candidate before starting its admission clock."""
        provider = self.make_provider(plugin_id)
        candidate = self.read_candidate(
            receipt_owner=receipt_owner,
            receipt=receipt,
            definition=self.worker_definition,
            provider=provider,
            base_policy_binding=base_policy_binding,
        )
        evaluated_at = clock()
        admission = _admit_provider_for_duration(
            owner,
            candidate,
            issued_at=evaluated_at,
            eligibility_duration=eligibility_duration,
            admission_duration=admission_duration,
        )
        resolved = ProductCapabilityProviderResolver().resolve(
            ProductCapabilityProviderSelectionPlanV1(
                product_id=self.product_id,
                roots=(self.worker_requirement.capability,),
                choices=(
                    ProductCapabilityProviderChoice(
                        capability_id=self.worker_requirement.capability,
                        provider_id=provider.provider_id,
                        candidate_fingerprint=admission.candidate_fingerprint,
                    ),
                ),
                policy_revision=(
                    receipt.policy.product_policy_revision
                    if base_policy_binding is None
                    else base_policy_binding.policy_revision
                ),
            ),
            definitions=(self.worker_definition,),
            admissions=(admission,),
            owner_snapshots=(owner.snapshot(),),
            evaluated_at=evaluated_at,
        )
        return resolved, evaluated_at

    def compose_selected(
        self,
        *,
        ordinary: SessionCapabilityCompositionInputs,
        worker: SessionCapabilityCompositionInputs,
        workspace_binding: CapabilityBundleProviderBinding,
    ) -> SessionCapabilityCompositionInputs:
        definitions = {
            item.capability_id: item
            for item in (
                *_AGENT_HOST_DEFINITIONS,
                self.worker_definition,
                *(entry.definition for entry in ordinary.resolved_providers.entries),
            )
        }
        return self.compose(
            ordinary=ordinary, worker=worker, definitions=tuple(definitions.values()),
            workspace_binding=workspace_binding,
        )

    def compose(
        self,
        *,
        ordinary: SessionCapabilityCompositionInputs,
        worker: SessionCapabilityCompositionInputs,
        definitions: tuple[CapabilityDefinition, ...],
        workspace_binding: CapabilityBundleProviderBinding,
    ) -> SessionCapabilityCompositionInputs:
        """Recompile one Product graph containing ordinary and selected Worker facts.

        The Worker-only query graph cannot be spliced into an ordinary Session. This
        function retains both sets of owner-issued admissions, resolves their
        Providers together, and returns requests bound to that single resolution.
        It does not activate a Worker or authorize an ordinary Session route.
        """

        if (
            not isinstance(ordinary, SessionCapabilityCompositionInputs)
            or not isinstance(worker, SessionCapabilityCompositionInputs)
            or not isinstance(workspace_binding, CapabilityBundleProviderBinding)
            or workspace_binding.provider.capability_id
            != WORKSPACE_CAPABILITY_DEFINITION.capability_id
            or any(not isinstance(item, CapabilityDefinition) for item in definitions)
        ):
            raise TypeError(self.invalid_composition_inputs)
        base_context = ordinary.product_composition.authority_context
        worker_context = worker.product_composition.authority_context
        worker_request = (
            worker.component_requests[0]
            if len(worker.component_requests) == 1
            else None
        )
        if (
            base_context.product_id != self.product_id
            or worker_context.product_id != self.product_id
            or base_context.scope_id != worker_context.scope_id
            or base_context.product_policy_revision
            != worker_context.product_policy_revision
            or base_context.evaluated_at != worker_context.evaluated_at
            or ordinary.resolved_providers.evaluated_at
            != worker.resolved_providers.evaluated_at
            or ordinary.resolved_providers.evaluated_at != base_context.evaluated_at
            or not isinstance(worker_request, SessionCapabilityWorkerComponentRequest)
            or worker.resolved_providers.prebound_providers
            or worker.product_composition.resource_admissions
            or worker.product_composition.catalog_admissions
            or worker.product_composition.consumer_requirements.optional_choices
            or worker.product_composition.consumer_requirements.entries
            or worker_context.owner_snapshots
            or worker_context.trust_snapshots != (worker_request.trust_snapshot,)
        ):
            raise self._failure("ordinary_composition_authority_mismatch")
        assert isinstance(worker_request, SessionCapabilityWorkerComponentRequest)
        worker_id = worker_request.capability_id
        worker_roots = worker.product_composition.consumer_requirements
        if (
            worker_roots.mandatory_roots
            != tuple(
                sorted((MODEL_INPUT_CAPABILITY_DEFINITION.capability_id, worker_id))
            )
            or worker_roots.roots != worker_roots.mandatory_roots
            or worker_id in ordinary.product_composition.consumer_requirements.roots
            or worker_id
            in {item.capability_id for item in ordinary.resolved_providers.entries}
            or worker.resolved_providers.roots != (worker_id,)
        ):
            raise self._failure("ordinary_composition_overlap")
        self._validate_closure(
            ordinary.product_composition, ordinary.resolved_providers, workspace_binding
        )
        base_requirements = ordinary.product_composition.consumer_requirements
        if (
            MODEL_INPUT_CAPABILITY_DEFINITION.capability_id
            not in base_requirements.mandatory_roots
            or WORKSPACE_CAPABILITY_DEFINITION.capability_id
            not in base_requirements.roots
        ):
            raise self._failure("ordinary_composition_base_missing")
        trust_by_key = {
            (item.plugin_id, item.package_source_identity): item
            for item in base_context.trust_snapshots
        }
        worker_trust = worker_request.trust_snapshot
        trust_key = (worker_trust.plugin_id, worker_trust.package_source_identity)
        if trust_key in trust_by_key and trust_by_key[trust_key] != worker_trust:
            raise self._failure("ordinary_composition_trust_changed")
        trust_by_key[trust_key] = worker_trust
        combined_context = replace(
            base_context, trust_snapshots=tuple(trust_by_key.values())
        )
        definition_by_id = {item.capability_id: item for item in definitions}
        if (
            len(definition_by_id) != len(definitions)
            or definition_by_id.get(MODEL_INPUT_CAPABILITY_DEFINITION.capability_id)
            != MODEL_INPUT_CAPABILITY_DEFINITION
            or definition_by_id.get(WORKSPACE_CAPABILITY_DEFINITION.capability_id)
            != WORKSPACE_CAPABILITY_DEFINITION
            or any(
                definition_by_id.get(item.capability_id) != item.definition
                for item in (
                    *ordinary.resolved_providers.entries,
                    *worker.resolved_providers.entries,
                )
            )
        ):
            raise self._failure("ordinary_composition_definition_mismatch")
        compilation = ProductCompositionCompiler().compile(
            authority_context=combined_context,
            mandatory_roots=tuple(
                sorted((*base_requirements.mandatory_roots, worker_id))
            ),
            admissions=(
                *ordinary.product_composition.resource_admissions,
                *ordinary.product_composition.catalog_admissions,
            ),
            definitions=definitions,
            optional_choices=base_requirements.optional_choices,
        )
        prior_entries = (
            *ordinary.resolved_providers.entries,
            *worker.resolved_providers.entries,
        )
        roots = tuple(sorted((*ordinary.resolved_providers.roots, worker_id)))
        resolved = ProductCapabilityProviderResolver().resolve(
            ProductCapabilityProviderSelectionPlanV1(
                product_id=self.product_id,
                roots=roots,
                choices=tuple(
                    sorted(
                        (item.choice for item in prior_entries),
                        key=lambda item: item.capability_id,
                    )
                ),
                policy_revision=base_context.product_policy_revision,
            ),
            definitions=definitions,
            admissions=tuple(item.admission for item in prior_entries),
            owner_snapshots=tuple(
                item.owner_snapshot
                for item in (*ordinary.component_requests, *worker.component_requests)
            ),
            evaluated_at=base_context.evaluated_at,
            prebound_providers=ordinary.resolved_providers.prebound_providers,
        )
        selected = {item.capability_id: item for item in resolved.entries}
        if (
            any(selected.get(item.capability_id) != item for item in prior_entries)
            or resolved.prebound_providers
            != ordinary.resolved_providers.prebound_providers
            or not set(ordinary.resolved_providers.optional_decisions).issubset(
                resolved.optional_decisions
            )
            or not set(worker.resolved_providers.optional_decisions).issubset(
                resolved.optional_decisions
            )
            or compilation.resource_admissions
            != ordinary.product_composition.resource_admissions
            or compilation.catalog_admissions
            != ordinary.product_composition.catalog_admissions
            or compilation.consumer_requirements.entries != base_requirements.entries
        ):
            raise self._failure("ordinary_composition_selection_changed")
        self._validate_closure(compilation, resolved, workspace_binding)
        requests = tuple(
            sorted(
                (
                    replace(item, resolved=selected[item.capability_id])
                    for item in (
                        *ordinary.component_requests,
                        *worker.component_requests,
                    )
                ),
                key=lambda item: item.capability_id,
            )
        )
        return SessionCapabilityCompositionInputs(
            product_composition=compilation,
            resolved_providers=resolved,
            component_requests=requests,
            host_consumer_requirements=tuple(
                sorted(
                    (
                        *ordinary.host_consumer_requirements,
                        *worker.host_consumer_requirements,
                    ),
                    key=lambda item: item.capability,
                )
            ),
        )

    def validate(
        self,
        *,
        ordinary: SessionCapabilityCompositionInputs,
        combined: SessionCapabilityCompositionInputs,
        workspace_binding: CapabilityBundleProviderBinding,
    ) -> None:
        """Require one Worker addition while retaining every ordinary Product fact."""

        if (
            not isinstance(ordinary, SessionCapabilityCompositionInputs)
            or not isinstance(combined, SessionCapabilityCompositionInputs)
            or not isinstance(workspace_binding, CapabilityBundleProviderBinding)
        ):
            raise TypeError(self.invalid_session_inputs)
        base = ordinary.product_composition
        merged = combined.product_composition
        base_context = base.authority_context
        merged_context = merged.authority_context
        base_requirements = base.consumer_requirements
        merged_requirements = merged.consumer_requirements
        base_entries = ordinary.resolved_providers.entries
        merged_entries = combined.resolved_providers.entries
        worker_requests = tuple(
            item
            for item in combined.component_requests
            if isinstance(item, SessionCapabilityWorkerComponentRequest)
        )
        base_requests = tuple(
            item
            for item in combined.component_requests
            if not isinstance(item, SessionCapabilityWorkerComponentRequest)
        )
        worker_id = self.worker_requirement.capability
        expected_roots = tuple(sorted((*base_requirements.roots, worker_id)))
        expected_mandatory = tuple(
            sorted((*base_requirements.mandatory_roots, worker_id))
        )
        expected_provider_roots = tuple(
            sorted((*ordinary.resolved_providers.roots, worker_id))
        )
        merged_by_id = {item.capability_id: item for item in merged_entries}
        base_trust = {
            (item.plugin_id, item.package_source_identity): item
            for item in base_context.trust_snapshots
        }
        merged_trust = {
            (item.plugin_id, item.package_source_identity): item
            for item in merged_context.trust_snapshots
        }
        if (
            base_context.product_id != self.product_id
            or base_context.scope_id != merged_context.scope_id
            or base_context.product_policy_revision
            != merged_context.product_policy_revision
            or base_context.evaluated_at != merged_context.evaluated_at
            or base_context.owner_snapshots != merged_context.owner_snapshots
            or len(base_trust) != len(base_context.trust_snapshots)
            or len(merged_trust) != len(merged_context.trust_snapshots)
            or any(merged_trust.get(key) != value for key, value in base_trust.items())
            or len(worker_requests) != 1
            or worker_requests[0].capability_id != worker_id
            or any(
                isinstance(item, SessionCapabilityWorkerComponentRequest)
                for item in ordinary.component_requests
            )
            or len(merged_trust) > len(base_trust) + 1
            or merged_trust.get(
                (
                    worker_requests[0].trust_snapshot.plugin_id,
                    worker_requests[0].trust_snapshot.package_source_identity,
                )
            )
            != worker_requests[0].trust_snapshot
            or merged.resource_admissions != base.resource_admissions
            or merged.catalog_admissions != base.catalog_admissions
            or merged_requirements.entries != base_requirements.entries
            or merged_requirements.optional_choices
            != base_requirements.optional_choices
            or merged_requirements.roots != expected_roots
            or merged_requirements.mandatory_roots != expected_mandatory
            or combined.resolved_providers.product_id
            != ordinary.resolved_providers.product_id
            or combined.resolved_providers.product_policy_revision
            != ordinary.resolved_providers.product_policy_revision
            or combined.resolved_providers.evaluated_at
            != ordinary.resolved_providers.evaluated_at
            or combined.resolved_providers.roots != expected_provider_roots
            or len(merged_entries) != len(base_entries) + 1
            or any(
                merged_by_id.get(item.capability_id) != item for item in base_entries
            )
            or merged_by_id.get(worker_id) is not worker_requests[0].resolved
            or combined.resolved_providers.prebound_providers
            != ordinary.resolved_providers.prebound_providers
            or combined.resolved_providers.optional_decisions
            != ordinary.resolved_providers.optional_decisions
            or len(base_requests) != len(ordinary.component_requests)
            or any(
                request is not original
                and (request != original or request.package is not original.package)
                for request, original in zip(
                    base_requests, ordinary.component_requests, strict=True
                )
            )
            or combined.host_consumer_requirements
            != tuple(
                sorted(
                    (*ordinary.host_consumer_requirements, self.worker_requirement),
                    key=lambda item: item.capability,
                )
            )
        ):
            raise self._failure("ordinary_session_facts_changed")
        self._validate_closure(merged, combined.resolved_providers, workspace_binding)

    def _failure(self, suffix: str) -> RuntimeError:
        return self.error_type(f"{self.error_prefix}_{suffix}")

    @staticmethod
    def _validate_closure(
        compilation: ProductCompositionCompilation,
        resolved: ResolvedCapabilityProviderSet,
        workspace_binding: CapabilityBundleProviderBinding,
    ) -> None:
        validate_session_capability_composition_closure(
            compilation,
            resolved,
            host_capability_ids=_AGENT_HOST_CAPABILITY_IDS,
            host_providers=(workspace_binding.provider,),
        )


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

    def make_query_tool(self, plugin_id: str) -> WorkerSymbolQueryToolExecution:
        """Use the same query contract that admits this Worker into the graph."""
        from .agent_product import WorkerSymbolQueryToolExecution

        profile = self.session_inputs.query_profile
        return WorkerSymbolQueryToolExecution(
            plugin_id, product_label=self.product_label,
            name=self.turn_tool_name, description=self.turn_tool_description,
            query_profile=profile,
        )

    @property
    def composition(self) -> _WorkerSessionComposition:
        return self.session_inputs.worker_composition

    def bind_operator_query(
        self,
    ) -> SelectedWorkerOperatorQuery[ProductTranscriptSession[Any, Any], Any, Any]:
        """Use this Session preparation's Transcript and exact POSIX receipt owner."""
        from ._worker_operator_query import SelectedWorkerOperatorQuery

        receipt_owner = self.posix.receipt_owner_type
        return SelectedWorkerOperatorQuery(
            transcript_type=self.transcript_type,
            open_receipt_owner=lambda **inputs: receipt_owner._open_product_selected(**inputs),
            session_inputs=self.session_inputs,
            consumer_type=self.query_consumer_type,
        )

    def prepare(
        self,
        *,
        product_owner: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner,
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
            native_type not in (PosixLocalWheelProductSessionOwner, WindowsLocalWheelProductSessionOwner)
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
        platform = self.windows if native_type is WindowsLocalWheelProductSessionOwner else self.posix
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
            session_manager.get_entries(), extension_type=self.startup_type, label=self.startup_label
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
            platform.resume_settlement_type(receipt=receipt, context=resume_parent_context)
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
        pending = owner._plan_worker_launch(
            receipt, attempt_id=secrets.token_hex(16)
        )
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
            ordinary=self.ordinary, combined=self.combined,
            workspace_binding=self.workspace_binding,
        )
        selected, receipt = self.selected_worker_manifest, self.activation_receipt
        label = self._worker_session_label
        if (selected is None) != (receipt is None):
            raise ValueError(f"{label} Worker selection evidence is incomplete")
        if self.resume_settlement is not None and receipt is None:
            raise ValueError(f"{label} Worker Resume settlement lacks a receipt")
        if selected is not None and receipt is not None and (
            selected.snapshot.installation_key.plugin_id != receipt.policy.plugin_id
            or selected.snapshot.root_ref.artifact_digest != receipt.policy.plugin_revision_digest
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
            ordinary=worker.ordinary, combined=worker.combined,
            workspace_binding=cast(CapabilityBundleProviderBinding, workspace_binding),
        )


class ProductCompositionAssemblyError(RuntimeError):
    """Stable Product-visible failure before contribution admission completes."""

    def __init__(
        self,
        message: str,
        *,
        code: str,
        owner_keys: tuple[tuple[str, str, str], ...] = (),
        capability_ids: tuple[str, ...] = (),
    ) -> None:
        self.code = code
        self.owner_keys = tuple(sorted(owner_keys))
        self.capability_ids = tuple(sorted(capability_ids))
        super().__init__(message)


@dataclass(frozen=True, slots=True)
class ProductContributionOwnerBinding:
    """One explicitly supplied exact owner plus its bounded admission lifetime."""

    authority: OwnerContributionAuthority = field(repr=False, compare=False)
    admission_ttl_seconds: int = 300

    def __post_init__(self) -> None:
        if not isinstance(self.authority, OwnerContributionAuthority):
            raise TypeError("Product contribution owner authority is invalid")
        if isinstance(self.admission_ttl_seconds, bool) or not isinstance(
            self.admission_ttl_seconds,
            int,
        ):
            raise TypeError("Product contribution admission TTL must be an integer")
        if self.admission_ttl_seconds < 1:
            raise ValueError("Product contribution admission TTL must be positive")

    @property
    def owner_key(self) -> tuple[str, str, str]:
        policy = self.authority.policy
        return (policy.owner_id, policy.contribution_kind, policy.product_id)

    def admit(
        self,
        candidate: OwnerContributionCandidateEnvelope,
        *,
        evaluated_at: int,
    ) -> OwnerContributionAdmissionRecord:
        return self.authority.admit(
            candidate,
            issued_at=evaluated_at,
            expires_at=evaluated_at + self.admission_ttl_seconds * 1_000,
        )


@dataclass(frozen=True, slots=True)
class ProductCompositionAssemblyRequest:
    """Product-owned inert inputs for one exact contribution compilation."""

    selection: PluginSelection
    owner_bindings: tuple[ProductContributionOwnerBinding, ...]
    mandatory_roots: tuple[str, ...]
    definitions: tuple[CapabilityDefinition, ...]
    select_optional_requirements: ProductOptionalRequirementSelector = field(
        default=lambda _preview: (),
        repr=False,
        compare=False,
    )
    owner_candidates: tuple[OwnerContributionCandidateEnvelope, ...] | None = field(
        default=None,
        repr=False,
        compare=False,
    )

    @classmethod
    def for_agent_session(
        cls,
        seed: ProductPluginSelectionSeed,
        *,
        provider_definitions: tuple[CapabilityDefinition, ...] = (),
        owner_candidates: tuple[OwnerContributionCandidateEnvelope, ...] | None = None,
    ) -> ProductCompositionAssemblyRequest:
        """Compile an exact selection against the standard Agent host."""
        return cls(
            selection=seed.selection,
            owner_bindings=seed.owner_bindings,
            owner_candidates=owner_candidates,
            mandatory_roots=_AGENT_HOST_REQUIRED_ROOTS,
            definitions=(*_AGENT_HOST_DEFINITIONS, *provider_definitions),
        )

    def __post_init__(self) -> None:
        if not isinstance(self.selection, PluginSelection):
            raise TypeError("Product composition assembly requires PluginSelection")
        bindings = tuple(self.owner_bindings)
        if any(
            not isinstance(item, ProductContributionOwnerBinding) for item in bindings
        ):
            raise TypeError("Product composition owner bindings are invalid")
        if len({item.owner_key for item in bindings}) != len(bindings):
            raise ValueError("Product composition owner bindings must be unique")
        mandatory_roots = tuple(self.mandatory_roots)
        definitions = tuple(self.definitions)
        if any(not isinstance(item, str) for item in mandatory_roots):
            raise TypeError("Product composition mandatory roots are invalid")
        if any(not isinstance(item, CapabilityDefinition) for item in definitions):
            raise TypeError("Product composition Definitions are invalid")
        if not callable(self.select_optional_requirements):
            raise TypeError("Product optional requirement selector must be callable")
        if self.owner_candidates is not None:
            candidates = tuple(self.owner_candidates)
            if any(
                not isinstance(item, OwnerContributionCandidateEnvelope)
                for item in candidates
            ):
                raise TypeError("Product projected owner candidates are invalid")
            object.__setattr__(self, "owner_candidates", candidates)
        object.__setattr__(self, "owner_bindings", bindings)
        object.__setattr__(self, "mandatory_roots", mandatory_roots)
        object.__setattr__(self, "definitions", definitions)


@dataclass(frozen=True, slots=True)
class ProductPluginPlanSeed:
    """Inert Product plan plus exact package and owner evidence.

    This value deliberately carries no :class:`PluginSelection`. Products may
    merge plan fragments while packages are still being discovered, then run
    the declaration host exactly once after the complete package set is known.
    """

    plan: PluginSelectionPlanV2
    packages: tuple[PublishedPluginPackage, ...]
    bindings: tuple[PluginSourceBinding, ...]
    owner_bindings: tuple[ProductContributionOwnerBinding, ...]

    @staticmethod
    def _require_selected_source_trust(
        manifest: PackageProductSelectedPluginManifestV1, message: str,
    ) -> PluginSourceTrustSnapshotV1:
        trust = manifest.source_trust_snapshot
        if not isinstance(trust, PluginSourceTrustSnapshotV1):
            raise ValueError(message)
        return trust

    @classmethod
    def selected_source_trust_revision(
        cls,
        selected: tuple[PackageProductSelectedPluginManifestV1, ...],
        *,
        missing: str | None,
        changed: str,
    ) -> str:
        """Require one revision while honoring the route's missing-evidence policy."""
        trust = (
            (item.source_trust_snapshot for item in selected)
            if missing is None
            else (cls._require_selected_source_trust(item, missing) for item in selected)
        )
        revisions = {item.source_trust_policy_revision for item in trust if item is not None}
        if len(revisions) != 1:
            raise ValueError(changed)
        return next(iter(revisions))

    @classmethod
    def compile_selected_capability_plan(
        cls,
        runtime: PluginRuntimeResolution,
        selected: tuple[PackageProductSelectedPluginManifestV1, ...],
        *,
        product_id: str,
        product_label: str,
        scope_id: str,
        policy_revision: str,
        configured_plugin_ids: Collection[str],
        configure_capability: Callable[[str], Mapping[str, object]],
        allowed_authority_ceiling: tuple[str, ...],
        make_tool_authority: Callable[[frozenset[str]], OwnerContributionAuthority],
        base_plugin_id: str,
        base: ProductDataBaseSelection | None,
        base_resource_admissions: Iterable[OwnerContributionAdmissionRecord],
        resource_policy: ProductDataResourcePolicy[Any],
        missing_trust: str,
    ) -> tuple[
        ProductPluginPlanSeed,
        str,
        dict[str, PackageProductSelectedPluginManifestV1],
        OwnerContributionAuthority,
        frozenset[str],
    ]:
        """Prove captured selection and derive the plan using the same manifest table."""
        by_id = {item.manifest.name: item for item in selected}
        if base is not None and (
            by_id[base_plugin_id] != base.manifest
            or base.plan.selected_plugin_ids != (base_plugin_id,)
            or base.plan.context.scope_id != scope_id
        ):
            raise ValueError(f"{product_label} Product base selection changed")
        trust_revision = cls.selected_source_trust_revision(
            selected,
            missing=None if base is None else missing_trust,
            changed=(
                f"{product_label} Product Capability trust policy changed"
                if base is None else f"{product_label} Product trust policy changed"
            ),
        )
        configured_ids = frozenset(configured_plugin_ids)
        if base is not None:
            scope_id = base.plan.context.scope_id
            policy_revision = base.plan.context.policy_revision
        tool_authority = make_tool_authority(configured_ids)
        pairs = tuple(
            sorted(
                zip(runtime.packages, runtime.bindings, strict=True),
                key=lambda pair: pair[0].manifest.name,
            )
        )
        owners: tuple[ProductContributionOwnerBinding, ...] = ()
        data_ids: set[str] = set()
        if base is not None:
            from loushang.harness.package_product._selected_plugin_revisions import (
                select_external_resource_owners,
            )

            data_ids, trust = select_external_resource_owners(
                selected,
                trust_classes=frozenset(resource_policy.trust_classes),
                permits_owner=resource_policy.permits_owner,
                base_owner_ids=(
                    item.owner_id
                    for item in base_resource_admissions
                    if item.plugin_id == base_plugin_id
                ),
                base_trust_classes=base.trust_classes,
            )
            owners = resource_policy.bind_owners(base.owner_bindings, trust)
            product_id = base.plan.context.product_id
        plugin_ids = tuple(sorted(by_id))

        seed = cls.compile_capability_plan(
            pairs,
            product_id=product_id,
            scope_id=scope_id,
            policy_revision=policy_revision,
            plugin_ids=plugin_ids,
            instance_refs=tuple(
                by_id[plugin_id].snapshot.instance_revision_ref for plugin_id in plugin_ids
            ),
            source_trust=(
                cls._require_selected_source_trust(by_id[plugin_id], missing_trust)
                for plugin_id in plugin_ids
            ),
            configuration_packages=(
                package
                for package, _ in pairs
                if base is None
                or package.manifest.name in configured_plugin_ids
                or package.manifest.name in data_ids
            ),
            configure_capability=configure_capability,
            allowed_authority_ceiling=allowed_authority_ceiling,
            tool_authority=tool_authority,
            owner_bindings=owners,
            base=None if base is None else base.plan,
        )
        return seed, trust_revision, by_id, tool_authority, configured_ids

    @classmethod
    def compile_published_capability_plan(
        cls,
        runtime: PluginRuntimeResolution,
        *,
        product_id: str,
        scope_id: str,
        policy_revision: str,
        configured_plugin_ids: Collection[str],
        management_leases: Mapping[str, _PluginSessionLease],
        source_trust_class: str,
        source_trust_policy_revision: str,
        configure_capability: Callable[[str], Mapping[str, object]],
        allowed_authority_ceiling: tuple[str, ...],
        tool_authority: OwnerContributionAuthority,
        base: ProductPluginPlanSeed | None,
    ) -> ProductPluginPlanSeed:
        """Compile published package and instance evidence before Definition approval."""
        package_bindings = tuple(zip(runtime.packages, runtime.bindings, strict=True))
        plugin_ids = tuple(sorted(configured_plugin_ids))
        return cls.compile_capability_plan(
            package_bindings,
            product_id=product_id,
            scope_id=scope_id,
            policy_revision=policy_revision if base is None else base.plan.context.policy_revision,
            plugin_ids=plugin_ids,
            instance_refs=tuple(
                management_leases[plugin_id].instance_revision_ref
                if plugin_id in management_leases
                else PluginInstanceRevisionRef.initial_for_scope(plugin_id, scope_id)
                for plugin_id in plugin_ids
            ),
            source_trust=(
                PluginSourceTrustSnapshotV1.trusted_binding(
                    package.manifest.name, binding,
                    trust_class=source_trust_class,
                    policy_revision=source_trust_policy_revision,
                )
                for package, binding in sorted(
                    package_bindings, key=lambda pair: pair[0].manifest.name
                )
            ),
            configuration_packages=(package for package, _ in package_bindings),
            configure_capability=configure_capability,
            allowed_authority_ceiling=allowed_authority_ceiling,
            tool_authority=tool_authority,
            base=base,
        )

    @classmethod
    def compile_capability_plan(
        cls,
        package_bindings: tuple[tuple[PublishedPluginPackage, PluginSourceBinding], ...],
        *,
        product_id: str,
        scope_id: str,
        policy_revision: str,
        plugin_ids: tuple[str, ...],
        instance_refs: tuple[PluginInstanceRevisionRef, ...],
        source_trust: Iterable[PluginSourceTrustSnapshotV1],
        configuration_packages: Iterable[PublishedPluginPackage],
        configure_capability: Callable[[str], Mapping[str, object]],
        allowed_authority_ceiling: tuple[str, ...],
        tool_authority: OwnerContributionAuthority,
        owner_bindings: tuple[ProductContributionOwnerBinding, ...] = (),
        base: PluginSelectionPlanV2 | ProductPluginPlanSeed | None = None,
    ) -> ProductPluginPlanSeed:
        """Bind capability configuration, package evidence and Tool custody in one seed."""
        extend_seed = base if isinstance(base, ProductPluginPlanSeed) else None
        plan = build_product_plugin_selection_plan(
            product_id=product_id,
            scope_id=scope_id,
            policy_revision=policy_revision,
            plugin_ids=plugin_ids,
            instance_refs=instance_refs,
            source_trust=source_trust,
            additions=(
                PluginEffectiveConfigurationEntry(
                    plugin_id=package.manifest.name,
                    contribution_id=contribution.contribution_id,
                    configuration=(
                        configure_capability(package.manifest.name)
                        if contribution.kind == "capability_provider"
                        else {}
                    ),
                )
                for package in configuration_packages
                for contribution in package.contribution_index.items
            ),
            allowed_authority_ceiling=allowed_authority_ceiling,
            base=base.plan if isinstance(base, ProductPluginPlanSeed) else base,
            extend_base_selection=extend_seed is not None,
        )
        return cls.from_package_bindings(
            plan,
            package_bindings,
            owner_bindings=(*owner_bindings, ProductContributionOwnerBinding(authority=tool_authority)),
            extend_seed=extend_seed,
        )

    @classmethod
    def from_package_bindings(
        cls,
        plan: PluginSelectionPlanV2,
        package_bindings: Iterable[tuple[PublishedPluginPackage, PluginSourceBinding]],
        *,
        owner_bindings: tuple[ProductContributionOwnerBinding, ...],
        extend_seed: ProductPluginPlanSeed | None = None,
    ) -> ProductPluginPlanSeed:
        """Bind the plan to ordered exact package evidence and its Product owners."""
        if extend_seed is not None:
            package_bindings = chain(
                zip(extend_seed.packages, extend_seed.bindings, strict=True),
                package_bindings,
            )
            owner_bindings = (*extend_seed.owner_bindings, *owner_bindings)
        ordered = sorted(package_bindings, key=lambda pair: pair[0].manifest.name)
        return cls(
            plan=plan,
            packages=tuple(package for package, _ in ordered),
            bindings=tuple(binding for _, binding in ordered),
            owner_bindings=owner_bindings,
        )

    def select_resources(
        self, package: PublishedPluginPackage, *, plugin_id: str
    ) -> ProductPluginPlanSeed | None:
        """Retain exact package evidence but narrow the plan and owners to Resources."""
        resource_ids = {
            item.contribution_id
            for item in package.contribution_index.items
            if item.kind == "resource_item"
        }
        selected_resources = tuple(
            item
            for item in self.plan.selected_contributions
            if item.plugin_id == plugin_id and item.contribution_id in resource_ids
        )
        if not selected_resources:
            return None
        return ProductPluginPlanSeed(
            plan=replace(self.plan, selected_contributions=selected_resources),
            packages=self.packages,
            bindings=self.bindings,
            owner_bindings=tuple(
                item for item in self.owner_bindings if item.owner_key[1] == "resource_item"
            ),
        )

    def __post_init__(self) -> None:
        if not isinstance(self.plan, PluginSelectionPlanV2):
            raise TypeError("Product Plugin seed plan is invalid")
        packages, bindings, owners = _validate_product_plugin_seed_evidence(
            plugin_ids=self.plan.selected_plugin_ids,
            packages=self.packages,
            bindings=self.bindings,
            owner_bindings=self.owner_bindings,
        )
        object.__setattr__(self, "packages", packages)
        object.__setattr__(self, "bindings", bindings)
        object.__setattr__(self, "owner_bindings", owners)


_BaseChangeT = TypeVar("_BaseChangeT", covariant=True)


class _BaseSessionLease(_RuntimeClaimingBaseLease, Protocol[_BaseChangeT]):
    def _bind_local_registrations(
        self, owners: tuple[tuple[str, tuple[str, ...]], ...],
    ) -> None: ...

    @property
    def package_revision(self) -> PluginPackageRevisionRefV1: ...

    @property
    def instance_revision_ref(self) -> PluginInstanceRevisionRef: ...

    def close(self) -> None: ...
    def evaluate_management_change(self) -> _BaseChangeT: ...


class _BasePluginStartupOptions(TypedDict):
    include_tool_contribution: bool
    include_tool_claim_prompt: bool
    include_skill_contribution: bool
    include_command_contribution: bool


@dataclass(frozen=True, slots=True)
class BasePluginContributionSelection:
    """Project selected base contributions into the installed owner plan."""

    tools: bool
    tool_claim_prompt: bool
    skills: bool
    commands: bool

    _session_local_registrations: ClassVar[bool] = False
    _command: ClassVar[tuple[str, str]]
    _tool_claim: ClassVar[tuple[str, str]]
    _skill: ClassVar[tuple[str, str]]
    _tool: ClassVar[tuple[str, str]]
    _windows_tool: ClassVar[tuple[str, str]]

    _tool_profile: ClassVar[WorkspaceToolProfile]

    @staticmethod
    def startup_options(
        *, allow_base_tools: bool, profile: _BasePluginStartupProfile | None,
    ) -> _BasePluginStartupOptions:
        """Use the same base contribution selection for managed and fenced startup."""
        return _BasePluginStartupOptions(
            include_tool_contribution=allow_base_tools and (
                profile is None or profile.include_base_tool_contribution
            ),
            include_tool_claim_prompt=allow_base_tools and (
                profile is None or profile.include_base_tool_claim_prompt
            ),
            include_skill_contribution=profile is None or profile.include_base_skill_contribution,
            include_command_contribution=profile is None or profile.include_base_command_contribution,
        )

    def owner_contributions(self, os_family: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
        tool = self._windows_tool if os_family == "windows" else self._tool
        return tuple(
            (owner_id, (contribution_id,))
            for (owner_id, contribution_id), include in (
                (self._command, self.commands), (self._tool_claim, self.tool_claim_prompt),
                (self._skill, self.skills), (tool, self.tools),
            )
            if include
        )

    def tool_names(self, environment: HostEnvironment) -> tuple[str, ...] | None:
        if not self.tools:
            return None
        return tuple(sorted(platform_tool_profile(self._tool_profile, environment).builtin_tool_names))

    def policy_revision(self, base: str) -> str:
        if all((self.tools, self.tool_claim_prompt, self.skills, self.commands)):
            return base
        return (
            f"{base}:contributions="
            f"t{int(self.tools)}p{int(self.tool_claim_prompt)}"
            f"s{int(self.skills)}c{int(self.commands)}"
        )


@dataclass
class _PreparedBasePluginComposition(_PreparedCompositionCleanup, Generic[_BaseChangeT]):
    """Single-revision base held from selection through startup retirement."""

    # Concrete slotted Product records allocate these fields on their original type.
    __slots__ = ()
    runtime: PluginRuntimeResolution = field(repr=False)
    package: PublishedPluginPackage
    binding: PluginSourceBinding
    plan_seed: ProductPluginPlanSeed
    scope_id: str
    composition_set_fingerprint: str
    host_environment: HostEnvironment
    tool_contribution_id: str | None
    tool_names: tuple[str, ...]
    management_lease: _BaseSessionLease[_BaseChangeT] | None = field(
        default=None,
        repr=False,
    )
    state_cleanup: Callable[[], None] | None = field(
        default=None,
        repr=False,
    )
    _runtime_closed: bool = field(default=False, init=False, repr=False)
    _management_released: bool = field(default=False, init=False, repr=False)
    _state_cleaned: bool = field(default=False, init=False, repr=False)
    _closed: bool = field(default=False, init=False, repr=False)

    _transferred = False
    _private_state_cleaned = True

    @classmethod
    def from_published(
        cls, runtime: PluginRuntimeResolution, *, policy: ProductBasePluginPolicy,
        session_id: str, host_environment: HostEnvironment,
        revision: PluginInstanceRevisionRef,
        selected: BasePluginContributionSelection, composition: _CompositionSetPlanRecord,
        management_lease: _BaseSessionLease[_BaseChangeT],
        state_cleanup: Callable[[], None] | None,
    ) -> Self:
        """Pin the exact compiled package, binding and cleanup owners together."""
        scope_id = f"session:{session_id}"
        seed, tool_id, tools = policy.compile_published(
            runtime, scope_id=scope_id, revision=revision,
            select_owners=lambda: selected.owner_contributions(host_environment.os_family),
            select_tools=lambda: selected.tool_names(host_environment),
            policy_revision=lambda: policy.legacy_revision(composition),
            specialize_revision=selected.policy_revision,
        )
        if selected._session_local_registrations:
            management_lease._bind_local_registrations(
                selected.owner_contributions(host_environment.os_family)
            )
        return cls(
            runtime=runtime, package=seed.packages[0], binding=seed.bindings[0],
            plan_seed=seed, scope_id=scope_id, composition_set_fingerprint=composition.fingerprint,
            host_environment=host_environment, tool_contribution_id=tool_id, tool_names=tools,
            management_lease=management_lease, state_cleanup=state_cleanup,
        )

    @classmethod
    def prepare_managed_base(
        cls,
        composition_set: object,
        *,
        policy: ProductBasePluginPolicy,
        session_id: str,
        package_materializer: PackageMaterializer,
        lifecycle: _ManagedPluginLifecycle[_BaseSessionLease[_BaseChangeT]],
        lifecycle_type: type[object],
        host_environment: HostEnvironment | None = None,
        include_tool_contribution: bool = True,
        include_tool_claim_prompt: bool = True,
        include_skill_contribution: bool = True,
        include_command_contribution: bool = True,
        contribution_type: type[BasePluginContributionSelection],
        state_cleanup: Callable[[], None] | None = None,
        session_owner_id: str | None = None,
        legacy_disabled: bool = False,
        errors: _ManagedPluginErrors,
    ) -> Self | None:
        """Reopen the exact managed revision and hand its lease to the same compiled selection."""
        from loushang.harness.plugin_management.assembly import (
            _prepare_managed_plugin_runtime,
        )

        label = f"Managed {policy.product_label} base"
        plan = policy.require_composition(composition_set, f"{label} assembly requires a composition set")
        if not isinstance(package_materializer, policy.legacy_materializer_type):
            raise TypeError(f"{label} assembly requires a materializer")
        if not isinstance(lifecycle, lifecycle_type):
            raise TypeError(f"{label} assembly requires a lifecycle")
        if state_cleanup is not None and not callable(state_cleanup):
            raise TypeError(f"{label} state cleanup must be callable")
        if not isinstance(legacy_disabled, bool):
            raise TypeError(f"{label} legacy selection must be boolean")
        selected = contribution_type(
            include_tool_contribution, include_tool_claim_prompt,
            include_skill_contribution, include_command_contribution,
        )
        policy.require_boolean_flags(
            ("Skill selection", selected.skills), ("Command selection", selected.commands),
        )
        policy.require_requested_base(plan)
        normalized = policy.require_session_id(session_id)
        environment = host_environment or policy.detect_legacy_host()

        return _prepare_managed_plugin_runtime(
            lifecycle=lifecycle,
            package_materializer=package_materializer,
            plugin_id=policy.plugin_id,
            session_id=normalized,
            session_owner_id=session_owner_id,
            legacy_disabled=legacy_disabled,
            source_root=policy.legacy_source_root,
            owner_contributions=lambda: (
                () if selected._session_local_registrations
                else selected.owner_contributions(environment.os_family if selected.tools else "")
            ),
            finish=lambda runtime, revision, lease: cls.from_published(
                runtime, policy=policy, session_id=normalized,
                host_environment=environment, revision=revision, selected=selected,
                composition=plan,
                management_lease=lease, state_cleanup=state_cleanup,
            ),
            errors=errors,
            state_cleanup=state_cleanup,
        )

    def selected_package_inputs(self) -> tuple[SelectedPluginPackageInput, ...]:
        return (SelectedPluginPackageInput(self.package, self.binding),)

    def prepare_agent_session_composition(
        self,
        selection_seed: ProductPluginSelectionSeed,
        *,
        evaluated_at: int,
        plugin_id: str,
        product_label: str,
    ) -> ProductPluginCompositionPreparation:
        """Compile the pinned base selection for one Agent Session."""
        if not isinstance(selection_seed, ProductPluginSelectionSeed):
            raise TypeError(f"{product_label} base Session selection seed is invalid")
        if plugin_id not in selection_seed.selection.plan.selected_plugin_ids:
            raise ValueError(f"{product_label} base Session selection omits {plugin_id}")
        return prepare_product_plugin_composition(
            ProductPluginCompositionAssemblyRequest.for_agent_session(selection_seed),
            evaluated_at=evaluated_at,
        )

    def resource_plan_seed(self) -> ProductPluginPlanSeed | None:
        """Use the pinned package again when refreshing its Resource Catalog."""
        return self.plan_seed.select_resources(self.package, plugin_id=self.package.manifest.name)

    def evaluate_management_change(self) -> _BaseChangeT | None:
        if self.management_lease is None:
            return None
        return self.management_lease.evaluate_management_change()

    def _release_management_leases(self) -> None:
        if self.management_lease is not None:
            self.management_lease.close()
        state: _CleanupFlags = self
        state._management_released = True


@dataclass(frozen=True, slots=True)
class BoundBasePluginSession:
    """One compiled base Plugin with its Session workspace Provider bound."""

    plugin_assembly: ProductPluginCompositionAssembly
    session_inputs: SessionCapabilityCompositionInputs


_PreparedBaseT = TypeVar("_PreparedBaseT", bound=_PreparedBasePluginComposition[Any])
_BoundBaseSessionT = TypeVar("_BoundBaseSessionT", bound=BoundBasePluginSession)


@dataclass(frozen=True, slots=True)
class PreparedBasePluginSession(Generic[_PreparedBaseT, _BoundBaseSessionT]):
    """Keep a compiled base and its source together until the workspace is bound."""

    base: _PreparedBaseT = field(repr=False, compare=False)
    product: ProductPluginCompositionPreparation
    _workspace_label: ClassVar[str]
    _bound_type: ClassVar[type[_BoundBaseSessionT]]
    _base_type: ClassVar[type[_PreparedBaseT]]
    _base_policy: ClassVar[ProductBasePluginPolicy]

    @classmethod
    def prepare(
        cls,
        assembly: _PreparedBaseT,
        *,
        evaluated_at: int,
        selection_seed: ProductPluginSelectionSeed,
    ) -> Self:
        """Compile the admitted base before creating its Session workspace binding."""
        policy = cls._base_policy
        if not isinstance(assembly, cls._base_type):
            raise TypeError(f"{policy.product_label} base Session preparation requires base assembly")
        return cls(
            base=assembly,
            product=assembly.prepare_agent_session_composition(
                selection_seed, evaluated_at=evaluated_at,
                plugin_id=policy.plugin_id, product_label=policy.product_label,
            ),
        )

    @property
    def product_composition(self) -> ProductCompositionCompilation:
        return self.product.product_composition

    def bind_workspace(
        self, workspace_binding: CapabilityBundleProviderBinding,
    ) -> _BoundBaseSessionT:
        plugin_assembly, session_inputs = self.product.bind_workspace_session(
            workspace_binding, label=self._workspace_label,
        )
        return self._bound_type(plugin_assembly=plugin_assembly, session_inputs=session_inputs)


@dataclass(frozen=True, slots=True)
class ProductBasePluginPolicy:
    """Bind a single data Plugin's selected contributions to their Session owners."""

    product_id: str
    product_label: str
    plugin_id: str
    trust_class: str
    trust_revision: str
    owner_specs: tuple[tuple[str, OwnerContributionKind, str], ...]
    owner_revision: Callable[[str], str]
    admission_ttl_seconds: int
    tool_owner_id: str
    composition_type: type[_CompositionSetPlanRecord]
    missing_request: Callable[[], Exception]
    invalid_request: Callable[[], Exception]
    legacy_materializer_type: type[PackageMaterializer]
    legacy_source_root: Callable[[], Path]
    detect_legacy_host: Callable[[], HostEnvironment]
    legacy_revision_namespace: str
    selected_store_revision_namespace: str

    def legacy_revision(self, composition: _CompositionSetPlanRecord) -> str:
        return f"{self.legacy_revision_namespace}:{composition.set_id}:{composition.fingerprint}"

    def require_composition(self, value: object, message: str) -> _CompositionSetPlanRecord:
        if not isinstance(value, self.composition_type):
            raise TypeError(message)
        return value

    def require_requested_base(self, composition: _CompositionSetPlanRecord) -> None:
        requests = {item.plugin_id: item for item in composition.plugin_requests}
        base_request = requests.get(self.plugin_id)
        if base_request is None:
            raise self.missing_request()
        if (
            base_request.plugin_kind != "resource"
            or not base_request.required
            or base_request.capability_id is not None
            or base_request.mount_mode is not None
        ):
            raise self.invalid_request()

    def require_session_id(self, value: str) -> str:
        label = f"{self.product_label} Session id"
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{label} must be a non-empty string")
        normalized = value.strip()
        if normalized != value:
            raise ValueError(f"{label} must be normalized")
        return normalized

    def require_boolean_flags(self, *flags: tuple[str, bool]) -> None:
        for name, value in flags:
            if not isinstance(value, bool):
                raise TypeError(f"{self.product_label} base {name} flag must be a boolean")

    def compile_store_plan(
        self,
        selected: PackageProductSelectedPluginManifestV1,
        composition_set: object,
        *,
        installation_key: PluginInstallationKeyV1,
        session_id: str,
        host_environment: HostEnvironment,
        include_tool_contribution: bool = True,
        include_tool_claim_prompt: bool = True,
        include_skill_contribution: bool = True,
        include_command_contribution: bool = True,
        contribution_type: type[BasePluginContributionSelection],
        untrusted: Callable[[], Exception],
        mismatch: Callable[[], Exception],
        incomplete: Callable[[], Exception],
    ) -> tuple[PluginSelectionPlanV2, str | None, tuple[str, ...]]:
        """Admit the selected Store revision and compile the base contribution plan."""
        from loushang.harness.package_product._selected_plugin_revisions import (
            capture_data_only_base_contributions,
        )
        from loushang.harness.package_product.product_local_wheel_runtime import (
            PackageProductSelectedPluginManifestV1,
        )
        from loushang.harness.plugin_management.records import PluginInstallationKeyV1

        label = f"{self.product_label} base"
        if not isinstance(selected, PackageProductSelectedPluginManifestV1):
            raise TypeError(f"{label} requires Product-selected Plugin evidence")
        plan = self.require_composition(composition_set, f"{label} requires a composition-set plan")
        if not isinstance(host_environment, HostEnvironment):
            raise TypeError(f"{label} requires a host environment")
        if not isinstance(installation_key, PluginInstallationKeyV1):
            raise TypeError(f"{label} requires an exact Product installation key")
        source_trust, reservations = capture_data_only_base_contributions(
            selected,
            installation_key=installation_key,
            product_id=self.product_id,
            plugin_id=self.plugin_id,
            trust_class=self.trust_class,
            require_requested_base=partial(self.require_requested_base, plan),
            untrusted=untrusted,
            mismatch=mismatch,
        )
        scope_id = f"session:{self.require_session_id(session_id)}"
        base_revision = (
            f"{self.selected_store_revision_namespace}:{plan.set_id}:{plan.fingerprint}:"
            f"{selected.snapshot.committed_record.committed_set.set_id}"
        )
        contributions = contribution_type(
            include_tool_contribution, include_tool_claim_prompt,
            include_skill_contribution, include_command_contribution,
        )
        return self.compile_plan(
            reservations, source_trust, selected.snapshot.instance_revision_ref,
            scope_id=scope_id,
            selected_owners=contributions.owner_contributions(host_environment.os_family),
            select_tools=lambda: contributions.tool_names(host_environment),
            policy_revision=lambda: contributions.policy_revision(base_revision),
            incomplete=incomplete,
        )

    def bind_owners(self, owner_ids: Collection[str]) -> tuple[ProductContributionOwnerBinding, ...]:
        return tuple(
            ProductContributionOwnerBinding(
                authority=OwnerContributionAuthority.for_direct_session(
                    owner_id=owner, contribution_kind=kind, product_id=self.product_id,
                    policy_revision=self.owner_revision(owner), trust_classes=(self.trust_class,),
                    collection_ids=(collection,),
                ),
                admission_ttl_seconds=self.admission_ttl_seconds,
            )
            for owner, kind, collection in self.owner_specs if owner in owner_ids
        )

    def bind_registration_packs(
        self, base: _PreparedBasePluginComposition[Any] | StoreBaseSessionCompilation[Any],
        *, published: ProductPluginCompositionAssembly | None = None,
        clock: Callable[[], int], tool_options: ToolsOptions,
        command_key: tuple[str, OwnerContributionKind, str], label: str,
        tool_factory: Callable[..., _ToolPackOwnerT], command_factory: Callable[..., _CommandPackOwnerT],
        make_owners: Callable[[_ToolPackOwnerT | None, _CommandPackOwnerT | None], _RegistrationOwnersT],
    ) -> _RegistrationOwnersT:
        """Build both registration owners against the same verified admission gate."""
        if isinstance(base, StoreBaseSessionCompilation):
            plan = base.plan
            product_composition = base.product_composition
            owner_bindings = base.owner_bindings
            scope_id = plan.context.scope_id
        else:
            if published is None:
                raise TypeError("Prepared base registration requires a published Product composition")
            plan = base.plan_seed.plan
            product_composition = published.product_composition
            owner_bindings = published.contribution_request.owner_bindings
            scope_id = base.scope_id
        tool_contribution_id = base.tool_contribution_id
        tool, command, gate = prepare_compiled_registration_packs(
            plan, product_composition, owner_bindings=owner_bindings, scope_id=scope_id,
            clock=clock, tool_options=tool_options, plugin_id=self.plugin_id, label=label,
            tool_key=(self.tool_owner_id, "tool_pack", tool_contribution_id) if tool_contribution_id is not None else None,
            command_key=command_key,
        )
        return make_owners(
            tool_factory(admission=tool, authority_gate=gate, options=tool_options, scope_id=scope_id)
            if tool is not None else None,
            command_factory(admission=command, authority_gate=gate, scope_id=scope_id)
            if command is not None else None,
        )

    def compile_plan(
        self,
        contributions: tuple[PluginContributionReservation, ...],
        trust: PluginSourceTrustSnapshotV1,
        revision: PluginInstanceRevisionRef,
        *,
        scope_id: str,
        selected_owners: tuple[tuple[str, tuple[str, ...]], ...],
        select_tools: Callable[[], tuple[str, ...] | None],
        policy_revision: Callable[[], str],
        incomplete: Callable[[], Exception] | None = None,
    ) -> tuple[PluginSelectionPlanV2, str | None, tuple[str, ...]]:
        owners = dict(selected_owners)
        selected_ids = {(self.plugin_id, item) for ids in owners.values() for item in ids}
        tools = select_tools()
        plan = build_product_data_selection_plan(
            ((self.plugin_id, item) for item in contributions),
            product_id=self.product_id, scope_id=scope_id, policy_revision=policy_revision(),
            plugin_ids=(self.plugin_id,), instance_refs=(revision,), source_trust=(trust,),
            selected_ids=selected_ids, incomplete=incomplete,
        )
        return plan, owners[self.tool_owner_id][0] if tools is not None else None, tools or ()

    def compile_store_resources(
        self,
        selected: PackageProductSelectedPluginManifestV1,
        plan: PluginSelectionPlanV2,
        *,
        evaluated_at: int,
        prepare_candidate: SelectedProductDataCandidatePreparer,
        incomplete: Callable[[], Exception],
        capture_bodies: _CaptureResourceBodies[_BodyT],
    ) -> tuple[ProductCompositionCompilation, tuple[ProductContributionOwnerBinding, ...], tuple[_BodyT, ...]]:
        """Recheck Store declarations, bind their owners and capture only admitted bodies."""
        compilation, owners = assemble_agent_data_composition(
            plan,
            selected_data_declarations(selected),
            prepare=prepare_candidate,
            bind_owners=lambda candidates: self.bind_owners({item.owner_id for item in candidates}),
            evaluated_at=evaluated_at,
            incomplete=incomplete,
        )
        bodies = capture_bodies(selected, compilation, external_selected=())
        return compilation, owners, bodies

    def compile_published(
        self,
        runtime: PluginRuntimeResolution,
        *,
        scope_id: str,
        revision: PluginInstanceRevisionRef,
        select_owners: Callable[[], tuple[tuple[str, tuple[str, ...]], ...]],
        select_tools: Callable[[], tuple[str, ...] | None],
        policy_revision: Callable[[], str],
        specialize_revision: Callable[[str], str] | None = None,
    ) -> tuple[ProductPluginPlanSeed, str | None, tuple[str, ...]]:
        """Use the exact published pair and managed revision."""
        [package] = runtime.packages
        [binding] = runtime.bindings
        owners = select_owners()
        plan, tool_id, tools = self.compile_plan(
            package.contribution_index.items,
            PluginSourceTrustSnapshotV1.trusted_binding(
                self.plugin_id, binding, trust_class=self.trust_class, policy_revision=self.trust_revision,
            ),
            revision,
            scope_id=scope_id, selected_owners=owners,
            select_tools=select_tools,
            # Capture the base revision after trust admission and before Tool discovery.
            policy_revision=(
                partial(specialize_revision, policy_revision())
                if specialize_revision is not None else policy_revision
            ),
        )
        seed = ProductPluginPlanSeed.from_package_bindings(
            plan, ((package, binding),), owner_bindings=self.bind_owners({owner for owner, _ in owners}),
        )
        return seed, tool_id, tools


@dataclass(frozen=True, slots=True)
class ProductPluginSelectionSeed:
    """One finalized selection plus its exact package and owner evidence."""

    selection: PluginSelection
    packages: tuple[PublishedPluginPackage, ...]
    bindings: tuple[PluginSourceBinding, ...]
    owner_bindings: tuple[ProductContributionOwnerBinding, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.selection, PluginSelection):
            raise TypeError("Product Plugin seed selection is invalid")
        packages, bindings, owners = _validate_product_plugin_seed_evidence(
            plugin_ids=self.selection.plan.selected_plugin_ids,
            packages=self.packages,
            bindings=self.bindings,
            owner_bindings=self.owner_bindings,
        )
        object.__setattr__(self, "packages", packages)
        object.__setattr__(self, "bindings", bindings)
        object.__setattr__(self, "owner_bindings", owners)


@dataclass(frozen=True, slots=True)
class CatalogContributionOwnerPolicy:
    """Product policy for a default owner of configured Catalog resources."""

    product_id: str
    configured_trust_class: str
    policy_revision: Callable[[str, OwnerContributionKind], str]


@dataclass(frozen=True, slots=True)
class CatalogPackageCompiler:
    """Compile loader-selected packages under one Product admission policy."""

    owners: CatalogContributionOwnerPolicy
    product_label: str
    product_policy_revision: str
    trust_policy_revision: str
    reject: Callable[[Sequence[str]], Exception]

    def prepare(
        self, receipt: ResourceCatalogInputReceipt, *, product_scope_id: str | None,
        evaluated_at: int, product_selection: PluginSelection | None = None,
        plan_seed: ProductPluginPlanSeed | None = None,
        include_configured_resource_plugins: bool = True,
    ) -> ProductPluginPlanSeed | None:
        return _prepare_catalog_plugin_plan_seed(
            receipt, product_scope_id=product_scope_id, evaluated_at=evaluated_at,
            product_selection=product_selection, plan_seed=plan_seed,
            include_configured_resource_plugins=include_configured_resource_plugins,
            product_id=self.owners.product_id,
            product_policy_revision=self.product_policy_revision,
            configured_trust_class=self.owners.configured_trust_class,
            configured_trust_policy_revision=self.trust_policy_revision,
            reject=self.reject, product_label=self.product_label,
        )

    def finalize(
        self, seed: ProductPluginPlanSeed, *,
        resolve: Callable[[ProductPluginPlanSeed], PluginSelection] | None = None,
    ) -> ProductPluginSelectionSeed:
        return _finalize_catalog_plugin_plan_seed(
            seed, resolve=resolve, owner_policy=self.owners,
            reject=self.reject, product_label=self.product_label,
        )

    def complete(
        self, seed: ProductPluginPlanSeed, *, selection: PluginSelection,
    ) -> ProductPluginSelectionSeed:
        return _complete_catalog_plugin_selection_seed(
            seed, selection=selection, owner_policy=self.owners,
            reject=self.reject, product_label=self.product_label,
        )

    def compile(
        self, receipt: ResourceCatalogInputReceipt, product_scope_id: str | None,
        evaluated_at: int, product_selection: PluginSelection | None,
    ) -> ProductCompositionCompilation | None:
        plan = self.prepare(
            receipt, product_scope_id=product_scope_id, evaluated_at=evaluated_at,
            product_selection=product_selection,
        )
        if plan is None:
            return None
        return assemble_product_composition(
            ProductCompositionAssemblyRequest.for_agent_session(self.finalize(plan)),
            evaluated_at=evaluated_at,
        )


def _complete_catalog_plugin_selection_seed(
    seed: ProductPluginPlanSeed,
    *,
    selection: PluginSelection,
    owner_policy: CatalogContributionOwnerPolicy,
    reject: Callable[[Sequence[str]], Exception],
    product_label: str,
) -> ProductPluginSelectionSeed:
    """Attach exact contribution owners to one already-finalized Catalog selection."""
    if not isinstance(seed, ProductPluginPlanSeed):
        raise TypeError(f"{product_label} package Product plan seed is invalid")
    if not isinstance(selection, PluginSelection) or selection.plan != seed.plan:
        raise ValueError(
            f"{product_label} package Product selection does not match its plan"
        )

    owner_collections: dict[tuple[str, OwnerContributionKind], set[str]] = {}
    owner_trust_classes: dict[tuple[str, OwnerContributionKind], set[str]] = {}
    for candidate in project_product_owner_candidates(selection):
        contribution = candidate.contribution
        if not isinstance(
            contribution,
            ResourceContributionSpec | CatalogConsumerContributionSpec,
        ):
            raise reject(("invalid_package_resource_declaration",))
        owner_key = (candidate.owner_id, candidate.contribution_kind)
        owner_collections.setdefault(owner_key, set()).add(contribution.collection_id)
        owner_trust_classes.setdefault(owner_key, set()).add(
            candidate.source_trust_class
        )
    supplied: dict[
        tuple[str, OwnerContributionKind], ProductContributionOwnerBinding
    ] = {}
    for supplied_binding in seed.owner_bindings:
        owner_id, raw_contribution_kind, _ = supplied_binding.owner_key
        if raw_contribution_kind not in PLUGIN_OWNER_CONTRIBUTION_KINDS:
            raise reject(("invalid_product_owner_binding_kind",))
        contribution_kind = cast(OwnerContributionKind, raw_contribution_kind)
        owner_key = (owner_id, contribution_kind)
        if owner_key in supplied:
            raise reject(("duplicate_product_owner_binding",))
        supplied[owner_key] = supplied_binding

    if set(supplied) - set(owner_collections):
        raise reject(("product_owner_binding_extra",))

    owner_bindings: list[ProductContributionOwnerBinding] = []
    for owner_key, collection_ids in sorted(owner_collections.items()):
        owner_id, contribution_kind = owner_key
        trust_classes = owner_trust_classes[owner_key]
        binding = supplied.get(owner_key)
        if binding is not None:
            if not binding.authority.policy.covers_direct_session(
                owner_id=owner_id,
                contribution_kind=contribution_kind,
                product_id=owner_policy.product_id,
                trust_classes=trust_classes,
                collection_ids=collection_ids,
            ):
                raise reject(("product_owner_binding_boundary_mismatch",))
        else:
            if contribution_kind != "resource_item" or trust_classes != {
                owner_policy.configured_trust_class
            }:
                raise reject(("product_owner_binding_missing",))
            binding = ProductContributionOwnerBinding(
                authority=OwnerContributionAuthority.for_direct_session(
                    owner_id=owner_id,
                    contribution_kind=contribution_kind,
                    product_id=owner_policy.product_id,
                    policy_revision=owner_policy.policy_revision(owner_id, contribution_kind),
                    trust_classes=tuple(sorted(trust_classes)),
                    collection_ids=tuple(sorted(collection_ids)),
                )
            )
        owner_bindings.append(binding)
    return ProductPluginSelectionSeed(
        selection=selection,
        packages=seed.packages,
        bindings=seed.bindings,
        owner_bindings=tuple(owner_bindings),
    )


def _validate_product_plugin_seed_evidence(
    *,
    plugin_ids: tuple[str, ...],
    packages: tuple[PublishedPluginPackage, ...],
    bindings: tuple[PluginSourceBinding, ...],
    owner_bindings: tuple[ProductContributionOwnerBinding, ...],
) -> tuple[
    tuple[PublishedPluginPackage, ...],
    tuple[PluginSourceBinding, ...],
    tuple[ProductContributionOwnerBinding, ...],
]:
    """Validate lineage shared by inert and finalized Product seeds."""

    packages = tuple(packages)
    bindings = tuple(bindings)
    owners = tuple(owner_bindings)
    if not packages or any(
        not isinstance(item, PublishedPluginPackage) for item in packages
    ):
        raise TypeError("Product Plugin seed packages are invalid")
    if len(packages) != len(bindings) or any(
        not isinstance(item, PluginSourceBinding) for item in bindings
    ):
        raise TypeError("Product Plugin seed bindings are invalid")
    if tuple(item.manifest.name for item in packages) != plugin_ids:
        raise ValueError("Product Plugin seed packages do not match plan")
    if tuple(item.plugin_id for item in bindings) != plugin_ids:
        raise ValueError("Product Plugin seed bindings do not match plan")
    for package, binding in zip(packages, bindings, strict=True):
        if (
            binding.content_digest != package.content_digest
            or binding.manifest_digest != package.manifest_digest
            or binding.dependency_lock != package.dependency_lock
        ):
            raise ValueError("Product Plugin seed binding lineage is invalid")
    if any(not isinstance(item, ProductContributionOwnerBinding) for item in owners):
        raise TypeError("Product Plugin seed contribution owners are invalid")
    owner_keys = tuple(item.owner_key for item in owners)
    if len(owner_keys) != len(set(owner_keys)):
        raise ValueError("Product Plugin seed contribution owners repeat")
    return packages, bindings, owners


@dataclass(frozen=True, slots=True)
class ProductCapabilityProviderOwnerBinding:
    """One exact Capability owner plus bounded eligibility/admission lifetimes."""

    authority: CapabilityProviderOwnerAuthority = field(repr=False, compare=False)
    eligibility_ttl_seconds: int = 300
    admission_ttl_seconds: int = 300

    def __post_init__(self) -> None:
        if not isinstance(self.authority, CapabilityProviderOwnerAuthority):
            raise TypeError("Product Capability Provider owner authority is invalid")
        for name, value in (
            ("eligibility", self.eligibility_ttl_seconds),
            ("admission", self.admission_ttl_seconds),
        ):
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"Product Provider {name} TTL must be an integer")
            if value < 1:
                raise ValueError(f"Product Provider {name} TTL must be positive")
        if self.admission_ttl_seconds > self.eligibility_ttl_seconds:
            raise ValueError(
                "Product Provider admission TTL cannot exceed eligibility TTL"
            )

    @property
    def capability_id(self) -> str:
        return self.authority.policy.capability_id

    def admit(
        self,
        candidate: CapabilityProviderCandidateEnvelope,
        *,
        evaluated_at: int,
    ) -> CapabilityProviderAdmissionRecord:
        eligibility = self.authority.grant_eligibility(
            candidate,
            issued_at=evaluated_at,
            expires_at=evaluated_at + self.eligibility_ttl_seconds * 1_000,
        )
        return self.authority.admit(
            candidate,
            eligibility=eligibility,
            issued_at=evaluated_at,
            expires_at=evaluated_at + self.admission_ttl_seconds * 1_000,
        )


@dataclass(frozen=True, slots=True)
class ProductPluginCompositionAssemblyRequest:
    """Product-owned exact Provider and external-contribution assembly inputs."""

    contribution_request: ProductCompositionAssemblyRequest
    provider_owner_bindings: tuple[ProductCapabilityProviderOwnerBinding, ...]
    provider_roots: tuple[str, ...]
    host_capability_ids: tuple[str, ...]
    select_capability_providers: ProductCapabilityProviderSelector = field(
        repr=False,
        compare=False,
    )
    prebound_providers: tuple[CapabilityBundleProvider, ...] = ()

    @classmethod
    def for_agent_session(
        cls,
        seed: ProductPluginSelectionSeed,
        *,
        provider_definitions: tuple[CapabilityDefinition, ...] = (),
        provider_owner_bindings: tuple[ProductCapabilityProviderOwnerBinding, ...] = (),
        select_capability_providers: ProductCapabilityProviderSelector = lambda _: (),
        owner_candidates: tuple[OwnerContributionCandidateEnvelope, ...] | None = None,
    ) -> ProductPluginCompositionAssemblyRequest:
        """Compile Plugin contributions against the standard Agent host capabilities."""

        return cls(
            contribution_request=ProductCompositionAssemblyRequest.for_agent_session(
                seed,
                provider_definitions=provider_definitions,
                owner_candidates=owner_candidates,
            ),
            provider_owner_bindings=provider_owner_bindings,
            provider_roots=tuple(
                sorted(item.capability_id for item in provider_owner_bindings)
            ),
            host_capability_ids=_AGENT_HOST_CAPABILITY_IDS,
            select_capability_providers=select_capability_providers,
        )

    def __post_init__(self) -> None:
        if not isinstance(
            self.contribution_request,
            ProductCompositionAssemblyRequest,
        ):
            raise TypeError("Product Plugin composition request is invalid")
        bindings = tuple(self.provider_owner_bindings)
        if any(
            not isinstance(item, ProductCapabilityProviderOwnerBinding)
            for item in bindings
        ):
            raise TypeError("Product Capability Provider owner bindings are invalid")
        if len({item.capability_id for item in bindings}) != len(bindings):
            raise ValueError(
                "Product Capability Provider owner bindings must be unique"
            )
        roots = tuple(self.provider_roots)
        if any(not isinstance(item, str) for item in roots):
            raise TypeError("Product Capability Provider roots are invalid")
        host_ids = tuple(self.host_capability_ids)
        if any(not isinstance(item, str) for item in host_ids):
            raise TypeError("Product host Capability ids are invalid")
        host_ids = tuple(sorted(item.strip() for item in host_ids))
        if any(not item for item in host_ids):
            raise ValueError("Product host Capability ids must not be empty")
        if len(host_ids) != len(set(host_ids)):
            raise ValueError("Product host Capability ids must be unique")
        prebound = tuple(self.prebound_providers)
        if any(not isinstance(item, CapabilityBundleProvider) for item in prebound):
            raise TypeError("Product prebound Capability Providers are invalid")
        if not callable(self.select_capability_providers):
            raise TypeError("Product Capability Provider selector must be callable")
        object.__setattr__(self, "provider_owner_bindings", bindings)
        object.__setattr__(self, "provider_roots", roots)
        object.__setattr__(self, "host_capability_ids", host_ids)
        object.__setattr__(self, "prebound_providers", prebound)


@dataclass(frozen=True, slots=True)
class ProductCapabilityComponentCandidate:
    """Resolved Provider facts awaiting one Approval-owner activation decision."""

    resolved: ResolvedCapabilityProvider
    package: PublishedPluginPackage = field(repr=False, compare=False)
    owner_snapshot: CapabilityProviderOwnerSnapshot
    trust_snapshot: PluginSourceTrustSnapshotV1

    def __post_init__(self) -> None:
        if not isinstance(self.resolved, ResolvedCapabilityProvider):
            raise TypeError("Product component candidate requires a Provider")
        if not isinstance(self.package, PublishedPluginPackage):
            raise TypeError("Product component candidate requires a package")
        if not isinstance(self.owner_snapshot, CapabilityProviderOwnerSnapshot):
            raise TypeError("Product component candidate owner snapshot is invalid")
        if not isinstance(self.trust_snapshot, PluginSourceTrustSnapshotV1):
            raise TypeError("Product component candidate trust snapshot is invalid")

    @property
    def capability_id(self) -> str:
        return self.resolved.capability_id

    def bind_activation(self, decision_id: str) -> SessionCapabilityComponentRequest:
        return SessionCapabilityComponentRequest(
            resolved=self.resolved,
            package=self.package,
            owner_snapshot=self.owner_snapshot,
            trust_snapshot=self.trust_snapshot,
            activation_decision_id=decision_id,
        )


@dataclass(frozen=True, slots=True)
class ProductPluginCompositionAssembly:
    """Compiled Product closure awaiting exact activation-decision binding."""

    product_composition: ProductCompositionCompilation
    resolved_providers: ResolvedCapabilityProviderSet
    component_candidates: tuple[ProductCapabilityComponentCandidate, ...]
    contribution_request: ProductCompositionAssemblyRequest = field(
        repr=False,
        compare=False,
    )

    def __post_init__(self) -> None:
        if not isinstance(self.product_composition, ProductCompositionCompilation):
            raise TypeError("Product Plugin composition compilation is invalid")
        if not isinstance(self.resolved_providers, ResolvedCapabilityProviderSet):
            raise TypeError("Product Plugin resolved Providers are invalid")
        if not isinstance(self.contribution_request, ProductCompositionAssemblyRequest):
            raise TypeError("Product Plugin contribution request is invalid")
        selection_context = self.contribution_request.selection.plan.context
        authority_context = self.product_composition.authority_context
        if (
            selection_context.product_id != authority_context.product_id
            or selection_context.scope_id != authority_context.scope_id
            or selection_context.policy_revision
            != authority_context.product_policy_revision
        ):
            raise ValueError("Product Plugin request does not match compilation")
        candidates = tuple(self.component_candidates)
        if any(
            not isinstance(item, ProductCapabilityComponentCandidate)
            for item in candidates
        ):
            raise TypeError("Product Capability component candidates are invalid")
        if tuple(item.resolved for item in candidates) != (
            self.resolved_providers.entries
        ):
            raise ValueError(
                "Product component candidates must retain exact resolved Providers"
            )
        object.__setattr__(self, "component_candidates", candidates)

    def bind_session_inputs(
        self,
        activation_decision_ids: Mapping[str, str],
    ) -> SessionCapabilityCompositionInputs:
        """Bind exact Approval-owner decisions without issuing or inferring them."""

        if not isinstance(activation_decision_ids, Mapping):
            raise TypeError("Product activation decisions must be a mapping")
        if any(not isinstance(item, str) for item in activation_decision_ids):
            raise TypeError("Product activation decision Capability ids are invalid")
        supplied = set(activation_decision_ids)
        required = {item.capability_id for item in self.component_candidates}
        if missing := required - supplied:
            raise ProductCompositionAssemblyError(
                "Product composition is missing a Provider activation decision.",
                code="product_provider_activation_missing",
                capability_ids=tuple(missing),
            )
        if extra := supplied - required:
            raise ProductCompositionAssemblyError(
                "Product composition supplied an unused Provider activation decision.",
                code="product_provider_activation_extra",
                capability_ids=tuple(extra),
            )
        return SessionCapabilityCompositionInputs(
            product_composition=self.product_composition,
            resolved_providers=self.resolved_providers,
            component_requests=tuple(
                item.bind_activation(activation_decision_ids[item.capability_id])
                for item in self.component_candidates
            ),
        )

    def approve_and_bind_session_inputs(
        self,
        selection: PluginSelection,
        *,
        provider_authorities: Mapping[str, CapabilityProviderOwnerAuthority],
        journal_path: Path,
        scope_id: str,
        host_boot_id: str,
        clock: Callable[[], int],
        expected_product_id: str,
        product_label: str,
        approval_owner: Callable[[], CapabilityActivationApprovalIssuer],
        error_code_prefix: str,
        error_factory: Callable[[str, str], RuntimeError],
        distribution_evidence_resolver: Callable[
            [], InstalledPythonDistributionEvidenceResolver
        ],
        resume_parents: _PluginResumeParentMethods | None,
    ) -> tuple[CapabilityComponentHost, SessionCapabilityCompositionInputs]:
        """Open the activation journal and bind its exact session inputs."""
        host = CapabilityComponentHost.from_product_selection(
            selection,
            provider_authorities=provider_authorities,
            journal_path=journal_path,
            scope_id=scope_id,
            host_boot_id=host_boot_id,
            clock=clock,
            expected_product_id=expected_product_id,
            product_label=product_label,
            required_writer_capabilities=(
                frozenset({"harness.plugin-activation.resume-context/v1"})
                if resume_parents is not None
                else frozenset()
            ),
            distribution_evidence_resolver=distribution_evidence_resolver,
            resume_parent_context=lambda: (
                resume_parents.activation if resume_parents is not None else None
            ),
        )
        decision_ids: dict[str, str] = {}
        for candidate in self.component_candidates:
            decision_ids[candidate.capability_id] = (
                host.approve_selected_activation(
                    candidate.resolved,
                    owner_snapshot=candidate.owner_snapshot,
                    trust_snapshot=candidate.trust_snapshot,
                    approval_owner=approval_owner,
                    product_label=product_label,
                    error_code_prefix=error_code_prefix,
                    error_factory=error_factory,
                )
            )
        return host, self.bind_session_inputs(decision_ids)

    def bind_tool_pack_owners(
        self,
        selection: PluginSelection,
        specs: Iterable[tuple[str, str, str, Callable[..., _ToolPackOwnerT]]],
        *,
        authority: OwnerContributionAuthority,
        owner_id: str,
        product_id: str,
        scope_id: str,
        clock: Callable[[], int],
        tool_modes: Mapping[str, CapabilityMountMode],
        label: str,
    ) -> dict[str, _ToolPackOwnerT]:
        """Construct the requested Tool owners from one exact compilation."""
        gate = bind_selected_registration_authority(
            selection,
            self,
            authority=authority,
            product_id=product_id,
            scope_id=scope_id,
            clock=clock,
            label=label,
        )
        selected = frozenset(selection.plan.selected_plugin_ids)
        owners: dict[str, _ToolPackOwnerT] = {}
        for plugin_id, contribution_id, capability_id, build_owner in specs:
            if plugin_id not in selected:
                continue
            matches = tuple(
                admission
                for admission in self.product_composition.catalog_admissions
                if admission.plugin_id == plugin_id
                and admission.contribution_id == contribution_id
                and admission.owner_id == owner_id
                and admission.contribution_kind == "tool_pack"
            )
            if len(matches) != 1:
                raise ValueError(f"{label} requires one exact admission for {plugin_id}")
            owners[plugin_id] = build_owner(
                admission=matches[0],
                authority_gate=gate,
                mode=tool_modes[capability_id],
                scope_id=scope_id,
            )
        return owners


@dataclass(frozen=True, slots=True)
class _PreparedCapabilityProviderCandidate:
    candidate: CapabilityProviderCandidateEnvelope
    package: PublishedPluginPackage = field(repr=False, compare=False)
    trust_snapshot: PluginSourceTrustSnapshotV1


@dataclass(frozen=True, slots=True)
class ProductPluginCompositionPreparation:
    """One compiled Product closure awaiting only host Provider bindings.

    Product contribution admission and compilation happen exactly once.  A
    Product may then construct its host-owned Provider values and bind them to
    the already compiled closure without rebuilding or merging composition
    evidence.
    """

    request: ProductPluginCompositionAssemblyRequest = field(
        repr=False,
        compare=False,
    )
    product_composition: ProductCompositionCompilation
    provider_admissions: tuple[CapabilityProviderAdmissionRecord, ...]
    provider_candidates: tuple[_PreparedCapabilityProviderCandidate, ...] = field(
        repr=False,
        compare=False,
    )
    provider_choices: tuple[ProductCapabilityProviderChoice, ...]
    evaluated_at: int

    def bind_workspace_session(
        self,
        workspace_binding: CapabilityBundleProviderBinding,
        *,
        label: str,
    ) -> tuple[ProductPluginCompositionAssembly, SessionCapabilityCompositionInputs]:
        """Bind the prepared closure and project its exact Session inputs."""
        if not isinstance(workspace_binding, CapabilityBundleProviderBinding):
            raise TypeError(f"{label} requires a workspace binding")
        assembly = self.bind_host_providers((workspace_binding.provider,))
        return assembly, assembly.bind_session_inputs({})

    def bind_host_providers(
        self,
        prebound_providers: tuple[CapabilityBundleProvider, ...] | None = None,
    ) -> ProductPluginCompositionAssembly:
        """Resolve the exact prepared closure against Product host Providers."""

        request = self.request
        supplied_prebound = (
            request.prebound_providers
            if prebound_providers is None
            else tuple(prebound_providers)
        )
        if any(
            not isinstance(item, CapabilityBundleProvider) for item in supplied_prebound
        ):
            raise TypeError("Product prebound Capability Providers are invalid")
        contribution_request = request.contribution_request
        selection = contribution_request.selection
        resolved = ProductCapabilityProviderResolver().resolve(
            ProductCapabilityProviderSelectionPlanV1(
                product_id=selection.plan.context.product_id,
                roots=request.provider_roots,
                choices=self.provider_choices,
                policy_revision=selection.plan.context.policy_revision,
            ),
            definitions=contribution_request.definitions,
            admissions=self.provider_admissions,
            owner_snapshots=tuple(
                item.authority.snapshot() for item in request.provider_owner_bindings
            ),
            evaluated_at=self.evaluated_at,
            prebound_providers=supplied_prebound,
        )
        validate_session_capability_composition_closure(
            self.product_composition,
            resolved,
            host_capability_ids=request.host_capability_ids,
            host_providers=supplied_prebound,
        )
        bindings_by_capability = {
            item.capability_id: item for item in request.provider_owner_bindings
        }
        component_facts = {
            admission.candidate_fingerprint: (
                prepared.package,
                bindings_by_capability[admission.capability_id].authority.snapshot(),
                prepared.trust_snapshot,
            )
            for admission, prepared in zip(
                self.provider_admissions,
                self.provider_candidates,
                strict=True,
            )
        }
        return ProductPluginCompositionAssembly(
            product_composition=self.product_composition,
            resolved_providers=resolved,
            component_candidates=tuple(
                ProductCapabilityComponentCandidate(
                    resolved=item,
                    package=component_facts[item.admission.candidate_fingerprint][0],
                    owner_snapshot=component_facts[
                        item.admission.candidate_fingerprint
                    ][1],
                    trust_snapshot=component_facts[
                        item.admission.candidate_fingerprint
                    ][2],
                )
                for item in resolved.entries
            ),
            contribution_request=contribution_request,
        )


_WorkspaceBindingResultT = TypeVar("_WorkspaceBindingResultT")


_CapabilityAssemblyT = TypeVar("_CapabilityAssemblyT", bound=_PublishedCapabilityComposition)


class _WorkspaceApprovalRequest(Protocol):
    @property
    def approval_owner(self) -> _WorkspaceApprovalIssuer: ...


if TYPE_CHECKING:
    class _WorkspaceApprovalIssuer(PluginDefinitionApprovalIssuer, CapabilityActivationApprovalIssuer, Protocol):
        pass

    class _WorkspaceCapabilitySpec(_ManagedCapabilitySpec, Protocol):
        @property
        def provider_id(self) -> str: ...

        @property
        def provider_owner_policy_revision(self) -> str: ...

        @property
        def tool_catalog_id(self) -> str: ...

        @property
        def configuration_type(self) -> type[object]: ...

        @property
        def tool_pack(self) -> SessionCapabilityToolPack[_ReservedToolPackOwner]: ...


_WorkspaceRequestT = TypeVar("_WorkspaceRequestT", bound=_WorkspaceApprovalRequest)
_PlanParentsT = TypeVar("_PlanParentsT", bound="_PluginResumeParentMethods")
_StoreApprovalRequestT = TypeVar("_StoreApprovalRequestT", bound=_WorkspaceApprovalRequest, covariant=True)


class _StoreApprovalRequest(Protocol[_StoreApprovalRequestT]):
    def __call__(
        self, *, clock: Callable[[], int], plugin_ids: frozenset[str],
        product_policy_revision: str, source_trust_policy_revision: str,
    ) -> _StoreApprovalRequestT: ...


@dataclass(frozen=True, slots=True)
class CapabilityWorkspacePolicy(Generic[_CapabilityAssemblyT]):
    """Product inputs to activation and Tool binding for one prepared workspace."""

    product_id: str
    product_label: str
    definition_journal: str
    definition_label: str
    activation_journal: str
    error_prefix: str
    error_factory: Callable[[str, str], RuntimeError]
    distribution_evidence: Callable[[], InstalledPythonDistributionEvidenceResolver]
    tool_owner_id: str
    tool_label: str
    assembly_type: type[_CapabilityAssemblyT]
    specs: tuple[_WorkspaceCapabilitySpec, ...]

    @property
    def capability_bindings(self) -> tuple[tuple[str, str], ...]:
        return tuple((spec.plugin_id, spec.capability.capability_id) for spec in self.specs)

    @property
    def session_tool_packs(self) -> Mapping[str, SessionCapabilityToolPack[_ReservedToolPackOwner]]:
        return {spec.plugin_id: spec.tool_pack for spec in self.specs}

    def tool_specs(self) -> Iterable[tuple[str, str, str, Callable[..., _ReservedToolPackOwner]]]:
        return (
            (spec.plugin_id, spec.tool_contribution_id, spec.capability.capability_id, spec.tool_pack.owner_type)
            for spec in self.specs
        )

    def resolve_definitions(
        self, seed: ProductPluginPlanSeed, *, host: type[PluginDeclarationHost],
        approval_owner: PluginDefinitionApprovalIssuer, scope_id: str, state_root: Path,
        clock: Callable[[], int], resume_parents: _PluginResumeParentMethods | None,
        initial_recovery: tuple[PluginApprovalAuthorizationV1, frozenset[str]] | None,
    ) -> PluginSelection:
        """Resolve the workspace declarations against the selected approval journal."""
        return host.resolve_for_product(
            seed.packages, bindings=seed.bindings, plan=seed.plan,
            journal_path=state_root / self.definition_journal, scope_kind="workspace",
            scope_id=scope_id, clock=clock,
            required_writer_capabilities=(
                frozenset({"harness.plugin-execution.resume-context/v1"})
                if resume_parents is not None else frozenset()
            ),
            approval_owner=lambda: approval_owner,
            distribution_evidence_resolver=self.distribution_evidence,
            resume_parent_context=lambda: resume_parents.definition if resume_parents is not None else None,
            approval_label=self.definition_label, error_code_prefix=self.error_prefix,
            error_factory=self.error_factory, windows_initial_approval_recovery=initial_recovery,
        )

    def approve_inputs(
        self, selection: PluginSelection, plugin_assembly: ProductPluginCompositionAssembly, *,
        request: _WorkspaceApprovalRequest,
        provider_authorities: Mapping[str, CapabilityProviderOwnerAuthority],
        scope_id: str, state_root: Path, host_boot_id: str, clock: Callable[[], int],
        resume_parents: _PluginResumeParentMethods | None = None,
    ) -> tuple[CapabilityComponentHost, SessionCapabilityCompositionInputs]:
        return plugin_assembly.approve_and_bind_session_inputs(
            selection, provider_authorities=provider_authorities,
            journal_path=state_root / self.activation_journal, scope_id=scope_id,
            host_boot_id=host_boot_id, clock=clock, expected_product_id=self.product_id,
            product_label=self.product_label, approval_owner=lambda: request.approval_owner,
            error_code_prefix=self.error_prefix, error_factory=self.error_factory,
            distribution_evidence_resolver=self.distribution_evidence, resume_parents=resume_parents,
        )


@dataclass(init=False)
class _PreparedCapabilityComposition(
    _PreparedCompositionCleanup, Generic[_CapabilityAssemblyT]
):
    """Bind a prepared Capability closure and transfer its cleanup authority."""

    # The concrete dataclass allocates these slots in its historical field order.
    __slots__ = ()
    request: _WorkspaceApprovalRequest = field(repr=False)
    runtime: PluginRuntimeResolution = field(repr=False)
    selection: PluginSelection
    product: ProductPluginCompositionPreparation
    provider_owner_authorities: Mapping[str, CapabilityProviderOwnerAuthority] = field(
        repr=False
    )
    tool_owner_authority: OwnerContributionAuthority = field(repr=False)
    scope_id: str
    state_root: Path
    management_leases: Mapping[str, _PluginSessionLease] = field(
        default_factory=dict,
        repr=False,
    )
    management_state_cleanup: Callable[[], None] | None = field(default=None, repr=False, compare=False)
    state_cleanup: Callable[[], None] | None = field(default=None, repr=False, compare=False)
    private_state_cleanup: Callable[[], None] | None = field(default=None, repr=False, compare=False)
    selection_recheck: Callable[[], None] | None = field(default=None, repr=False, compare=False)
    resume_parents: _PluginResumeParentMethods | None = field(default=None, repr=False)
    _runtime_closed: bool = field(default=False, init=False, repr=False)
    _management_released: bool = field(default=False, init=False, repr=False)
    _state_cleaned: bool = field(default=False, init=False, repr=False)
    _private_state_cleaned: bool = field(default=False, init=False, repr=False)
    _closed: bool = field(default=False, init=False, repr=False)
    _transferred: bool = field(default=False, init=False, repr=False)

    @property
    def product_composition(self) -> ProductCompositionCompilation:
        return self.product.product_composition

    def bind_workspace(
        self,
        workspace_binding: CapabilityBundleProviderBinding,
        *,
        host_boot_id: str,
        tool_modes: Mapping[str, CapabilityMountMode],
        clock: Callable[[], int],
    ) -> _CapabilityAssemblyT:
        return self._bind_workspace_provider(
            workspace_binding,
            host_boot_id=host_boot_id,
            tool_modes=tool_modes,
            clock=clock,
            complete=lambda assembly: assembly,
        )

    @property
    def _workspace_policy(self) -> CapabilityWorkspacePolicy[_CapabilityAssemblyT]:
        raise NotImplementedError

    def _assemble_workspace(
        self, plugin_assembly: ProductPluginCompositionAssembly, *,
        host_boot_id: str, tool_modes: Mapping[str, CapabilityMountMode], clock: Callable[[], int],
    ) -> _CapabilityAssemblyT:
        """Approve Providers, bind Tool owners, and hand off this preparation's cleanup."""
        policy = self._workspace_policy
        component_host, session_inputs = policy.approve_inputs(
            self.selection, plugin_assembly, request=self.request,
            provider_authorities=self.provider_owner_authorities, scope_id=self.scope_id,
            state_root=self.state_root, host_boot_id=host_boot_id, clock=clock,
            resume_parents=self.resume_parents,
        )
        tool_owners = plugin_assembly.bind_tool_pack_owners(
            self.selection, policy.tool_specs(), authority=self.tool_owner_authority,
            owner_id=policy.tool_owner_id, product_id=policy.product_id, scope_id=self.scope_id,
            clock=clock, tool_modes=tool_modes, label=policy.tool_label,
        )
        return policy.assembly_type(
            runtime=self.runtime, selection=self.selection, plugin_assembly=plugin_assembly,
            component_host=component_host, session_inputs=session_inputs, tool_owners=tool_owners,
            provider_owner_authorities=self.provider_owner_authorities,
            tool_owner_authority=self.tool_owner_authority, scope_id=self.scope_id,
            state_root=self.state_root, management_leases=self.management_leases,
            management_state_cleanup=self.management_state_cleanup, state_cleanup=self.state_cleanup,
            private_state_cleanup=self.private_state_cleanup,
        )

    def _bind_workspace_provider(
        self,
        workspace_binding: CapabilityBundleProviderBinding,
        *,
        host_boot_id: str,
        tool_modes: Mapping[str, CapabilityMountMode],
        clock: Callable[[], int],
        complete: Callable[[_CapabilityAssemblyT], _WorkspaceBindingResultT],
    ) -> _WorkspaceBindingResultT:
        if self._closed or self._transferred:
            raise RuntimeError(
                f"{self._cleanup_label} Plugin preparation is no longer available"
            )
        selected_capability_ids = frozenset(self.provider_owner_authorities.keys())
        label = self._cleanup_label
        provider = require_session_workspace_provider(
            workspace_binding,
            invalid_binding=f"{label} Plugin workspace binding is invalid",
            wrong_provider=f"{label} Plugins require harness.workspace",
        )
        if not isinstance(host_boot_id, str):
            raise TypeError(f"{label} Plugin Host boot id is invalid")
        if len(host_boot_id) != 32 or any(
            item not in "0123456789abcdefABCDEF" for item in host_boot_id
        ):
            raise ValueError(f"{label} Plugin Host boot id must be 32 hex digits")
        if frozenset(tool_modes) != selected_capability_ids or any(
            mode not in {"on_demand", "always"} for mode in tool_modes.values()
        ):
            raise ValueError(f"{label} Plugins require enabled Tool modes")
        if not callable(clock):
            raise TypeError(f"{label} Plugin clock is invalid")
        try:
            if self.selection_recheck is not None:
                self.selection_recheck()
            assembly = self.product.bind_host_providers((provider,))
            result = complete(self._assemble_workspace(
                assembly, host_boot_id=host_boot_id, tool_modes=tool_modes, clock=clock,
            ))
        except BaseException as error:
            run_cleanup_steps(
                error, ((f"{self._cleanup_label} Plugin preparation cleanup", self.close),)
            )
            raise
        setattr(self, "_transferred", True)
        return result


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
        cls, compilation: _WorkspaceBaseT, workspace_binding: CapabilityBundleProviderBinding,
        *, label: str,
    ) -> Self:
        provider = require_session_workspace_provider(
            workspace_binding, invalid_binding=f"{label} requires a workspace binding",
            wrong_provider=f"{label} host Provider is not workspace",
        )
        return cls(
            compilation=compilation, workspace_binding=workspace_binding,
            session_inputs=bind_agent_host_session_inputs(compilation.product_composition, provider),
        )

    @classmethod
    def bind_with_capabilities(
        cls, capability: _PreparedCapabilityComposition[_CapabilityAssemblyT],
        workspace_binding: CapabilityBundleProviderBinding, *,
        base: _WorkspaceBaseT, host_boot_id: str,
        tool_modes: Mapping[str, CapabilityMountMode], clock: Callable[[], int],
    ) -> tuple[Self, _CapabilityAssemblyT]:
        def complete(assembly: _CapabilityAssemblyT) -> tuple[Self, _CapabilityAssemblyT]:
            base_session = cls(
                compilation=base, workspace_binding=workspace_binding,
                session_inputs=assembly.session_inputs,
            )
            return base_session, assembly

        return capability._bind_workspace_provider(
            workspace_binding, host_boot_id=host_boot_id, tool_modes=tool_modes,
            clock=clock, complete=complete,
        )


def project_product_owner_candidates(
    selection: PluginSelection,
    *,
    selected_manifests: tuple[PackageProductSelectedPluginManifestV1, ...] = (),
    selection_changed: str = "Product owner changed Store selection",
) -> tuple[OwnerContributionCandidateEnvelope, ...]:
    """Project exact owner candidates and preserve available Product Store locks."""
    snapshots = {item.manifest.name: item.snapshot for item in selected_manifests}
    candidates = tuple(
        prepare_owner_contribution_candidate(selection, item)
        for item in selection.candidates
        if item.declaration.kind in PLUGIN_OWNER_CONTRIBUTION_KINDS
    )
    if not snapshots:
        return candidates
    projected: list[OwnerContributionCandidateEnvelope] = []
    for candidate in candidates:
        snapshot = snapshots.get(candidate.plugin_id)
        if snapshot is not None:
            if (
                candidate.product_id != snapshot.installation_key.product_id
                or candidate.instance_revision_ref != snapshot.instance_revision_ref
                or candidate.package_content_digest
                != snapshot.package_revision.package_content_digest
                or candidate.package_source_identity
                != snapshot.package_revision.package_source_identity
            ):
                raise ValueError(selection_changed)
            candidate = replace(
                candidate,
                dependency_lock_digest=snapshot.package_revision.dependency_lock_digest,
            )
        projected.append(candidate)
    return tuple(projected)


def assemble_product_composition(
    request: ProductCompositionAssemblyRequest,
    *,
    evaluated_at: int,
) -> ProductCompositionCompilation:
    """Admit one finalized selection through exact owners, then compile once."""

    if not isinstance(request, ProductCompositionAssemblyRequest):
        raise TypeError("Product composition assembly request is invalid")
    if isinstance(evaluated_at, bool) or not isinstance(evaluated_at, int):
        raise TypeError("Product composition evaluation time must be an integer")
    if evaluated_at < 0:
        raise ValueError("Product composition evaluation time cannot be negative")

    selection = request.selection
    candidates = project_product_owner_candidates(selection)
    if request.owner_candidates is not None:
        projected = request.owner_candidates
        if len(projected) != len(candidates) or any(
            actual
            != replace(
                expected,
                dependency_lock_digest=actual.dependency_lock_digest,
            )
            for expected, actual in zip(candidates, projected, strict=True)
        ):
            raise ProductCompositionAssemblyError(
                "Product owner projection changed Plugin selection facts.",
                code="product_contribution_candidate_projection_mismatch",
            )
        candidates = projected
    return _assemble_product_contribution_candidates(
        plan=selection.plan,
        candidates=candidates,
        owner_bindings=request.owner_bindings,
        mandatory_roots=request.mandatory_roots,
        definitions=request.definitions,
        select_optional_requirements=request.select_optional_requirements,
        evaluated_at=evaluated_at,
    )


def _assemble_product_contribution_candidates(
    *,
    plan: PluginSelectionPlanV2,
    candidates: tuple[OwnerContributionCandidateEnvelope, ...],
    owner_bindings: tuple[ProductContributionOwnerBinding, ...],
    mandatory_roots: tuple[str, ...],
    definitions: tuple[CapabilityDefinition, ...],
    select_optional_requirements: ProductOptionalRequirementSelector,
    evaluated_at: int,
) -> ProductCompositionCompilation:
    """Compile exact owner candidates without requiring a legacy package handle."""

    if not isinstance(plan, PluginSelectionPlanV2):
        raise TypeError("Product contribution plan is invalid")
    if any(
        not isinstance(item, OwnerContributionCandidateEnvelope) for item in candidates
    ):
        raise TypeError("Product contribution candidates are invalid")
    if any(
        not isinstance(item, ProductContributionOwnerBinding) for item in owner_bindings
    ):
        raise TypeError("Product contribution owner bindings are invalid")
    if not callable(select_optional_requirements):
        raise TypeError("Product optional requirement selector must be callable")
    if isinstance(evaluated_at, bool) or not isinstance(evaluated_at, int):
        raise TypeError("Product composition evaluation time must be an integer")
    if evaluated_at < 0:
        raise ValueError("Product composition evaluation time cannot be negative")
    context = plan.context
    selected_refs = set(plan.selected_contributions)
    candidate_refs = tuple(
        PluginContributionRef(item.plugin_id, item.contribution_id)
        for item in candidates
    )
    trust_by_id = {item.plugin_id: item for item in plan.source_trust_snapshots}
    instance_by_id = context.instance_revisions_by_plugin()
    if len(candidate_refs) != len(set(candidate_refs)) or any(
        ref not in selected_refs
        or candidate.product_id != context.product_id
        or candidate.scope_id != context.scope_id
        or candidate.product_policy_revision != context.policy_revision
        or candidate.instance_revision_ref != instance_by_id.get(candidate.plugin_id)
        or (trust := trust_by_id.get(candidate.plugin_id)) is None
        or candidate.package_source_identity != trust.package_source_identity
        or candidate.source_trust_class != trust.source_trust_class
        or candidate.source_trust_policy_revision != trust.source_trust_policy_revision
        or candidate.source_trusted != trust.trusted
        for ref, candidate in zip(candidate_refs, candidates, strict=True)
    ):
        raise ProductCompositionAssemblyError(
            "Product contribution candidates changed their selection provenance.",
            code="product_contribution_candidate_mismatch",
        )
    bindings_by_key = {item.owner_key: item for item in owner_bindings}
    if len(bindings_by_key) != len(owner_bindings):
        raise ValueError("Product contribution owner bindings must be unique")
    required_keys = {
        (item.owner_id, item.contribution_kind, item.product_id) for item in candidates
    }
    supplied_keys = set(bindings_by_key)
    if missing := required_keys - supplied_keys:
        raise ProductCompositionAssemblyError(
            "Product composition is missing an exact contribution owner.",
            code="product_contribution_owner_missing",
            owner_keys=tuple(missing),
        )
    if extra := supplied_keys - required_keys:
        raise ProductCompositionAssemblyError(
            "Product composition supplied an unused contribution owner.",
            code="product_contribution_owner_extra",
            owner_keys=tuple(extra),
        )

    admissions = tuple(
        bindings_by_key[
            (candidate.owner_id, candidate.contribution_kind, candidate.product_id)
        ].admit(candidate, evaluated_at=evaluated_at)
        for candidate in candidates
    )
    owner_snapshots = tuple(item.authority.snapshot() for item in owner_bindings)
    authority_context = ProductCompositionAuthorityContext(
        product_id=context.product_id,
        scope_id=context.scope_id,
        product_policy_revision=context.policy_revision,
        evaluated_at=evaluated_at,
        owner_snapshots=owner_snapshots,
        trust_snapshots=plan.source_trust_snapshots,
    )
    compiler = ProductCompositionCompiler()
    preview = compiler.preview_optional_choices(
        authority_context=authority_context,
        mandatory_roots=mandatory_roots,
        admissions=admissions,
        definitions=definitions,
    )
    optional_choices = tuple(select_optional_requirements(preview))
    return compiler.compile(
        authority_context=authority_context,
        mandatory_roots=mandatory_roots,
        admissions=admissions,
        definitions=definitions,
        optional_choices=optional_choices,
    )


def prepare_compiled_registration_packs(
    plan: PluginSelectionPlanV2,
    compilation: ProductCompositionCompilation,
    *,
    owner_bindings: tuple[ProductContributionOwnerBinding, ...],
    scope_id: str,
    clock: Callable[[], int],
    tool_options: ToolsOptions,
    plugin_id: str,
    tool_key: tuple[str, OwnerContributionKind, str] | None,
    command_key: tuple[str, OwnerContributionKind, str],
    label: str,
) -> tuple[
    OwnerContributionAdmissionRecord | None,
    OwnerContributionAdmissionRecord | None,
    SessionCapabilityOwnerAuthorityGate,
]:
    """Join selected registration packs to the authority of their compilation."""
    if not isinstance(plan, PluginSelectionPlanV2):
        raise TypeError(f"{label} owner plan is invalid")
    if not isinstance(compilation, ProductCompositionCompilation):
        raise TypeError(f"{label} owner Product composition is invalid")
    if plan.context.scope_id != scope_id:
        raise ValueError(f"{label} owner scope changed Product selection")
    if not callable(clock):
        raise TypeError(f"{label} owner clock is invalid")
    if not isinstance(tool_options, ToolsOptions):
        raise TypeError(f"{label} Tool options are invalid")

    admissions = {
        (item.owner_id, item.contribution_kind, item.contribution_id): item
        for item in compilation.catalog_admissions
        if item.plugin_id == plugin_id
    }
    tool = admissions.get(tool_key) if tool_key is not None else None
    command = admissions.get(command_key)
    selected_ids = {
        item.contribution_id
        for item in plan.selected_contributions
        if item.plugin_id == plugin_id
    }
    expected = {tool_key} if tool_key is not None else set()
    if command_key[2] in selected_ids:
        expected.add(command_key)
    if admissions.keys() != expected:
        raise ValueError(f"{label} requires exact Tool and Command admissions")
    authorities = {item.owner_key: item.authority for item in owner_bindings}
    context = compilation.authority_context
    if tuple(item.authority.snapshot() for item in owner_bindings) != (
        context.owner_snapshots
    ):
        raise ValueError(f"{label} owner authority changed Product compilation")

    def read_policy(product_id: str, scope_id: str) -> str:
        if product_id != context.product_id or scope_id != context.scope_id:
            raise ValueError(f"{label} owner received another Product scope")
        return context.product_policy_revision

    return tool, command, _bind_authority(
        context,
        context,
        authorities.get,
        read_policy,
        clock=clock,
        label=f"{label} owner",
    )


def bind_selected_registration_authority(
    selection: PluginSelection,
    assembly: ProductPluginCompositionAssembly,
    *,
    authority: OwnerContributionAuthority,
    product_id: str,
    scope_id: str,
    clock: Callable[[], int],
    label: str,
) -> SessionCapabilityOwnerAuthorityGate:
    """Read the selected plan and match the single live contribution owner."""
    trust_snapshots = selection.plan.source_trust_snapshots

    def select_owner(key: tuple[str, str, str]) -> OwnerContributionAuthority | None:
        owner_id, contribution_kind, requested_product_id = key
        policy = authority.policy
        if (
            owner_id != policy.owner_id
            or contribution_kind != policy.contribution_kind
            or requested_product_id != policy.product_id
        ):
            return None
        return authority

    def read_policy(requested_product_id: str, requested_scope_id: str) -> str:
        if requested_product_id != product_id or requested_scope_id != scope_id:
            raise ValueError(f"{label} received another Product scope")
        return selection.plan.context.policy_revision

    return _bind_authority(
        assembly.product_composition.authority_context,
        trust_snapshots,
        select_owner,
        read_policy,
        clock=clock,
        label=label,
    )


def _bind_authority(
    context: ProductCompositionAuthorityContext,
    trust_source: ProductCompositionAuthorityContext
    | tuple[PluginSourceTrustSnapshotV1, ...],
    select_owner: Callable[[tuple[str, str, str]], OwnerContributionAuthority | None],
    read_policy: Callable[[str, str], str],
    *,
    clock: Callable[[], int],
    label: str,
) -> SessionCapabilityOwnerAuthorityGate:
    def read_owner(
        owner_id: str, contribution_kind: str, product_id: str
    ) -> OwnerContributionSnapshot:
        authority = select_owner((owner_id, contribution_kind, product_id))
        if authority is None:
            raise ValueError(f"{label} reader received another owner")
        return authority.snapshot()

    def read_trust(plugin_id: str, source_identity: str) -> PluginSourceTrustSnapshotV1:
        # The compiled route reads its context; the selected route pins its plan snapshots.
        snapshots = (
            trust_source.trust_snapshots
            if isinstance(trust_source, ProductCompositionAuthorityContext)
            else trust_source
        )
        matches = tuple(
            item
            for item in snapshots
            if item.plugin_id == plugin_id
            and item.package_source_identity == source_identity
        )
        if len(matches) != 1:
            raise ValueError(f"{label} requires one trust snapshot")
        return matches[0]

    return SessionCapabilityOwnerAuthorityGate(
        authority_context=context,
        owner_snapshot_reader=read_owner,
        trust_snapshot_reader=read_trust,
        product_policy_revision_reader=read_policy,
        clock=clock,
    )


_BodyCo = TypeVar("_BodyCo", bound="CapturedProductResourceBody", covariant=True)
_BodyT = TypeVar("_BodyT", bound="CapturedProductResourceBody")
_DataCompilationT = TypeVar("_DataCompilationT")


@dataclass(frozen=True, repr=False, eq=False)
class StoreBaseSessionCompilation(ABC, Generic[_BodyT]):
    """The compiled Store base, its host selection and its admitted Tool and Resource inputs."""

    __slots__ = ()
    _base_resource_plugin_id: ClassVar[str]
    _base_resource_changed_authority: ClassVar[str]
    _maximum_resource_read_bytes: ClassVar[int]
    plan: PluginSelectionPlanV2
    product_composition: ProductCompositionCompilation
    owner_bindings: tuple[ProductContributionOwnerBinding, ...] = field(
        repr=False, compare=False
    )
    host_environment: HostEnvironment
    selected_manifest: PackageProductSelectedPluginManifestV1 = field(
        repr=False, compare=False
    )
    tool_contribution_id: str | None
    tool_names: tuple[str, ...]
    resource_bodies: tuple[_BodyT, ...] = field(repr=False)
    selected_capability_manifests: tuple[
        PackageProductSelectedPluginManifestV1, ...
    ] = field(default=(), repr=False, compare=False)
    selected_external_data_manifests: tuple[
        PackageProductSelectedPluginManifestV1, ...
    ] = field(default=(), repr=False, compare=False)

    _base_resource_trust_classes: ClassVar[tuple[str, ...]]

    def _data_base_selection(self) -> ProductDataBaseSelection:
        """Reuse the original Store plan and owner facts when adding resources."""
        return ProductDataBaseSelection(
            self.plan, self.selected_manifest, self.owner_bindings, self._base_resource_trust_classes,
        )

    @classmethod
    def from_selected_store(
        cls, selected: PackageProductSelectedPluginManifestV1, composition_set: object,
        *, installation_key: PluginInstallationKeyV1, session_id: str,
        host_environment: HostEnvironment, evaluated_at: int,
        include_tool_contribution: bool = True, include_tool_claim_prompt: bool = True,
        include_skill_contribution: bool = True, include_command_contribution: bool = True,
        policy: ProductBasePluginPolicy,
        prepare_plan: Callable[..., tuple[PluginSelectionPlanV2, str | None, tuple[str, ...]]],
        resources: ProductDataResourcePolicy[_BodyT],
        incomplete: Callable[[], Exception],
    ) -> Self:
        """Keep the admitted plan and its captured resources in one Store compilation."""
        plan, tool_contribution_id, tool_names = prepare_plan(
            selected, composition_set, installation_key=installation_key, session_id=session_id,
            host_environment=host_environment, include_tool_contribution=include_tool_contribution,
            include_tool_claim_prompt=include_tool_claim_prompt,
            include_skill_contribution=include_skill_contribution,
            include_command_contribution=include_command_contribution,
        )
        composition, owners, bodies = policy.compile_store_resources(
            selected, plan, evaluated_at=evaluated_at, prepare_candidate=resources.prepare_candidate,
            incomplete=incomplete, capture_bodies=resources.capture_bodies,
        )
        return cls(
            plan=plan, product_composition=composition, owner_bindings=owners,
            host_environment=host_environment, selected_manifest=selected,
            tool_contribution_id=tool_contribution_id, tool_names=tool_names, resource_bodies=bodies,
        )

    def __post_init__(self) -> None:
        validate_base_resource_selection(
            self, (binding.authority for binding in self.owner_bindings), self.resource_bodies,
            base_plugin_id=self._base_resource_plugin_id,
            changed_authority=self._base_resource_changed_authority,
        )

    @staticmethod
    @abstractmethod
    def _resource_body_unavailable() -> Exception:
        """Return the Product-specific error for an absent or oversized admission."""

    def read_resource_body(self, admission_fingerprint: str, *, max_bytes: int) -> bytes:
        """Read only one admitted body from the immutable Product root capture."""
        return read_captured_resource_body(
            self.resource_bodies, admission_fingerprint, max_bytes=max_bytes,
            maximum_bytes=self._maximum_resource_read_bytes,
            unavailable=self._resource_body_unavailable,
        )

    def product_resource_inputs(self) -> tuple[ProductSelectedResourceInput, ...]:
        """Pair captured bytes with their exact Product owner admissions."""
        return project_base_resource_inputs(self, self.resource_bodies)


class _CaptureResourceBodies(Protocol[_BodyCo]):
    def __call__(
        self, selected: PackageProductSelectedPluginManifestV1 | None,
        compilation: ProductCompositionCompilation, /, *,
        external_selected: tuple[PackageProductSelectedPluginManifestV1, ...],
    ) -> tuple[_BodyCo, ...]: ...


class _FencedBaseCompilation(Protocol):
    __dataclass_fields__: ClassVar[dict[str, Field[Any]]]

    @property
    def plan(self) -> PluginSelectionPlanV2: ...
    @property
    def selected_manifest(self) -> PackageProductSelectedPluginManifestV1: ...

    @property
    def product_composition(self) -> ProductCompositionCompilation: ...
    def _data_base_selection(self) -> ProductDataBaseSelection: ...


_FencedBaseT = TypeVar("_FencedBaseT", bound=_FencedBaseCompilation)
_PreparationT = TypeVar("_PreparationT", bound=_PreparedCapabilityComposition[Any])


class _SelectedPluginConfiguration(Protocol):
    def to_dict(self) -> Mapping[str, object]: ...


@dataclass(frozen=True, slots=True)
class CapabilityWorkspacePlanPolicy(
    CapabilityWorkspacePolicy[_CapabilityAssemblyT],
    Generic[_CapabilityAssemblyT, _WorkspaceRequestT, _PlanParentsT, _PreparationT],
):
    """Product policy for preparing a workspace from published or Store-selected Plugins."""

    managed_errors: _ManagedPluginErrors
    make_request: type[_WorkspaceRequestT]
    base_plugin_id: str
    default_policy_revision: str
    declaration_host: Callable[[], type[PluginDeclarationHost]]
    resume_parent_type: type[_PlanParentsT]
    invalid_resume_parents: str
    initial_approval_recovery: Callable[
        [_WorkspaceApprovalIssuer], tuple[PluginApprovalAuthorizationV1, frozenset[str]] | None
    ]
    catalog_policy: CatalogContributionOwnerPolicy
    reject_catalog: Callable[[Sequence[str]], Exception]
    authority_source_trust_class: str
    tool_owner_policy_revision: str
    read_clock: Callable[[Callable[[], int]], int]
    preparation: Callable[..., _PreparationT]
    allowed_authority_ceiling: tuple[str, ...]

    def select_specs(self, plugin_ids: Iterable[str]) -> tuple[_WorkspaceCapabilitySpec, ...]:
        """Select the same declared Plugin order for managed and Store startup."""
        selected = frozenset(plugin_ids)
        unknown = selected.difference(spec.plugin_id for spec in self.specs)
        if unknown:
            raise ValueError(
                f"Unknown {self.product_label} Capability Plugin ids: " + ", ".join(sorted(unknown))
            )
        return tuple(spec for spec in self.specs if spec.plugin_id in selected)

    def select_plugin_ids(self, plugin_ids: Iterable[str]) -> tuple[str, ...]:
        return tuple(spec.plugin_id for spec in self.select_specs(plugin_ids))

    @property
    def configuration_types(self) -> dict[str, type[object]]:
        return {spec.plugin_id: spec.configuration_type for spec in self.specs}

    @property
    def _management_disabled_code(self) -> str:
        return f"{self.error_prefix}s_management_disabled"

    def is_management_disabled(
        self, error: Exception, *, error_type: type[RuntimeError],
    ) -> bool:
        return (
            isinstance(error, error_type)
            and getattr(error, "code", None) == self._management_disabled_code
        )

    def provider_authorities(
        self, plugin_ids: frozenset[str],
    ) -> dict[str, CapabilityProviderOwnerAuthority]:
        return {
            spec.capability.capability_id: CapabilityProviderOwnerAuthority(
                CapabilityProviderOwnerPolicy(
                    capability_id=spec.capability.capability_id,
                    owner_id=spec.capability.owner_id,
                    policy_revision=spec.provider_owner_policy_revision,
                    revocation_epoch=0,
                    allowed_provider_ids=(spec.provider_id,),
                    allowed_source_trust_classes=(self.authority_source_trust_class,),
                    authority_ceiling=tuple(sorted(spec.capability.authority_ceiling)),
                )
            )
            for spec in self.select_specs(plugin_ids)
        }

    def provider_definitions(self, selected_ids: frozenset[str]) -> Iterable[CapabilityDefinition]:
        return (
            spec.capability
            for spec in self.select_specs(selected_ids & self.configuration_types.keys())
        )

    def make_tool_authority(self, plugin_ids: frozenset[str]) -> OwnerContributionAuthority:
        return OwnerContributionAuthority.for_direct_session(
            owner_id=self.tool_owner_id,
            contribution_kind="tool_pack",
            product_id=self.product_id,
            policy_revision=self.tool_owner_policy_revision,
            trust_classes=(self.authority_source_trust_class,),
            collection_ids=tuple(sorted(spec.tool_catalog_id for spec in self.select_specs(plugin_ids))),
        )

    def finalize_selection(
        self, seed: ProductPluginPlanSeed, *, request: _WorkspaceRequestT,
        scope_id: str, state_root: Path, clock: Callable[[], int], resume_parents: _PlanParentsT | None = None,
    ) -> PluginSelection:
        if resume_parents is not None:
            if type(resume_parents) is not self.resume_parent_type:
                raise TypeError(self.invalid_resume_parents)
            resume_parents.require_open(
                session_id=seed.plan.context.scope_id.removeprefix("session:"),
                state_root=state_root, clock=clock,
            )
        issuer = request.approval_owner
        recovery = self.initial_approval_recovery(issuer) if resume_parents is None else None
        return self.resolve_definitions(
            seed, host=self.declaration_host(), approval_owner=issuer, scope_id=scope_id,
            state_root=state_root, clock=clock, resume_parents=resume_parents, initial_recovery=recovery,
        )

    def bind_approval_request(
        self, request: _WorkspaceRequestT, seed: ProductPluginPlanSeed,
    ) -> _WorkspaceRequestT:
        bind_instances = getattr(request.approval_owner, "bind_selected_instances", None)
        if callable(bind_instances):
            return cast(Callable[..., _WorkspaceRequestT], self.make_request)(
                approval_owner=bind_instances(
                    selected_plugin_ids=frozenset(seed.plan.selected_plugin_ids),
                    instance_revision_refs=seed.plan.context.instance_revisions_by_plugin(),
                )
            )
        return request

    def prepare_plan(
        self,
        request: _WorkspaceRequestT,
        seed: ProductPluginPlanSeed,
        *,
        runtime: PluginRuntimeResolution,
        plugin_ids: frozenset[str],
        tool_authority: OwnerContributionAuthority,
        state_root: Path,
        clock: Callable[[], int],
        resume_parents: _PlanParentsT | None = None,
        fenced_owner_manifests: tuple[PackageProductSelectedPluginManifestV1, ...] | None = None,
    ) -> _PreparationT:
        """Deliver a prepared workspace from the approved plan and its exact owners."""
        request = self.bind_approval_request(request, seed)
        scope_id = seed.plan.context.scope_id
        selection = self.finalize_selection(
            seed, request=request, scope_id=scope_id, state_root=state_root,
            clock=clock, resume_parents=resume_parents,
        )
        product, authorities = prepare_selected_agent_capabilities(
            seed, selection, catalog_policy=self.catalog_policy, reject_catalog=self.reject_catalog,
            product_label=self.product_label, provider_authorities=lambda: self.provider_authorities(plugin_ids),
            provider_definitions=self.provider_definitions, evaluated_at=lambda: self.read_clock(clock),
            fenced_owner_manifests=fenced_owner_manifests,
        )
        return self.preparation(
            request=request, runtime=runtime, selection=selection, product=product,
            provider_owner_authorities=authorities, tool_owner_authority=tool_authority,
            scope_id=scope_id, state_root=state_root, resume_parents=resume_parents,
        )

    def _configured_capability_ids(
        self, configurations: Mapping[str, _SelectedPluginConfiguration], *, published: bool,
    ) -> tuple[str, ...]:
        if published:
            label = f"{self.product_label} Capability Plugin"
            invalid = f"{label} configurations are invalid"
        else:
            label = f"{self.product_label} Product Capability"
            invalid = f"{label} configuration is invalid"
        if not isinstance(configurations, Mapping):
            if published:
                raise TypeError(invalid)
            raise ValueError(invalid)
        if not published and not configurations:
            raise ValueError(invalid)
        plugin_ids = frozenset(configurations)
        configuration_types = self.configuration_types
        unknown = plugin_ids - configuration_types.keys()
        if published and (not plugin_ids or unknown):
            raise ValueError(invalid)
        ordered_ids = self.select_plugin_ids(plugin_ids)
        if any(
            not isinstance(configurations[item], configuration_types[item])
            for item in ordered_ids
        ):
            raise TypeError(f"{label} configuration type is invalid")
        return ordered_ids

    def prepare_managed(
        self,
        request: _WorkspaceRequestT,
        *,
        session_id: str,
        configurations: Mapping[str, _SelectedPluginConfiguration],
        materializer: PackageMaterializer,
        materializer_type: type[object],
        lifecycle: _ManagedPluginLifecycle[_PluginSessionLease] | None,
        lifecycle_type: type[_ManagedPluginLifecycle[_PluginSessionLease]],
        session_owner_id: str | None,
        base: _PreparedBasePluginComposition[Any] | None,
        base_type: type[_PreparedBasePluginComposition[Any]],
        plan_seed: ProductPluginPlanSeed | None,
        state_root: str | Path,
        clock: Callable[[], int],
        source_trust_policy_revision: str,
        legacy_disabled_plugin_ids: frozenset[str],
        cleanup_custodian: type[_PreparationFailureCleanup],
        management_state_cleanup: Callable[[], None] | None,
        state_cleanup: Callable[[], None] | None,
        private_state_cleanup: Callable[[], None] | None,
    ) -> _PreparationT:
        """Admit the published group before taking its lease and cleanup custody."""
        from loushang.harness.plugin_management.assembly import (
            _resolve_managed_plugin_runtimes,
        )

        label = f"{self.product_label} Capability Plugin"
        if not isinstance(request, self.make_request):
            raise TypeError(f"{label} composition request is invalid")
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError(f"{label} Session id must not be empty")
        self._configured_capability_ids(configurations, published=True)
        if not isinstance(materializer, materializer_type):
            raise TypeError(f"{label}s require {self.product_label} materialization")
        if base is not None:
            if not isinstance(base, base_type):
                raise TypeError(f"{label} base assembly is invalid")
            if base.scope_id != f"session:{session_id.strip()}":
                raise ValueError(f"{self.product_label} base and Capability Plugin scopes do not match")
            if base.package.revision_handle.closed:
                raise RuntimeError(f"{self.product_label} base Plugin revision is unavailable")
        if plan_seed is not None:
            if not isinstance(plan_seed, ProductPluginPlanSeed):
                raise TypeError(f"{self.product_label} Capability Product plan seed is invalid")
            if base is not None and self.base_plugin_id not in plan_seed.plan.selected_plugin_ids:
                raise ValueError(f"{self.product_label} Capability Product seed omits {self.base_plugin_id}")
        if not callable(clock):
            raise TypeError(f"{label} clock is invalid")

        self.read_clock(clock)
        for name, cleanup in (
            ("state", state_cleanup),
            ("private-state", private_state_cleanup),
            ("management", management_state_cleanup),
        ):
            if cleanup is not None and not callable(cleanup):
                raise TypeError(f"{label} {name} cleanup is invalid")
        if not isinstance(legacy_disabled_plugin_ids, frozenset) or any(
            not isinstance(item, str) or not item for item in legacy_disabled_plugin_ids
        ):
            raise TypeError(f"{label} legacy selection is invalid")
        if lifecycle is not None and not isinstance(lifecycle, lifecycle_type):
            raise TypeError(f"{label}s require a common lifecycle")
        root = Path(state_root).expanduser().resolve()
        scope_id = f"session:{session_id.strip()}"

        def resolve() -> tuple[
            PluginRuntimeResolution,
            Mapping[str, _SelectedPluginConfiguration],
            Mapping[str, _PluginSessionLease],
        ]:
            return _resolve_managed_plugin_runtimes(
                configurations, self.select_specs(configurations),
                session_id=session_id, package_materializer=materializer,
                lifecycle=lifecycle, session_owner_id=session_owner_id,
                legacy_disabled_plugin_ids=legacy_disabled_plugin_ids,
                owner_contributions=lambda spec: (
                    (f"capability.{spec.capability.capability_id}", (spec.provider_contribution_id,)),
                    (f"tools.{spec.capability.capability_id}", (spec.tool_contribution_id,)),
                ),
                errors=self.managed_errors,
                attach_failure=cleanup_custodian.retain_acquired,
            )

        return cleanup_custodian.prepare_managed_group(
            root,
            resolve=resolve,
            compile_selected=partial(
                self.prepare_published, request=request, scope_id=scope_id,
                state_root=root, clock=clock, policy_revision=self.default_policy_revision,
                source_trust_class=self.authority_source_trust_class,
                source_trust_policy_revision=source_trust_policy_revision,
                read_base=lambda: plan_seed or (base.plan_seed if base is not None else None),
            ),
            no_selection=lambda: self.error_factory(
                f"No requested {label} is management-enabled.",
                self._management_disabled_code,
            ),
            cleanup_note_prefix=f"{label} preparation cleanup also failed: ",
            management_state_cleanup=management_state_cleanup,
            state_cleanup=state_cleanup,
            private_state_cleanup=private_state_cleanup,
        )

    def prepare_published(
        self,
        runtime: PluginRuntimeResolution,
        selected: Mapping[str, _SelectedPluginConfiguration],
        leases: Mapping[str, _PluginSessionLease],
        *,
        request: _WorkspaceRequestT,
        read_base: Callable[[], ProductPluginPlanSeed | None],
        scope_id: str,
        state_root: Path,
        clock: Callable[[], int],
        policy_revision: str,
        source_trust_class: str,
        source_trust_policy_revision: str,
    ) -> _PreparationT:
        """Prepare the published selection while its original lease custodian holds it."""
        base = read_base()
        authority = self.make_tool_authority(frozenset(selected))
        seed = ProductPluginPlanSeed.compile_published_capability_plan(
            runtime, product_id=self.product_id, scope_id=scope_id, policy_revision=policy_revision,
            configured_plugin_ids=selected, management_leases=leases, source_trust_class=source_trust_class,
            source_trust_policy_revision=source_trust_policy_revision,
            configure_capability=lambda plugin_id: selected[plugin_id].to_dict(),
            allowed_authority_ceiling=self.allowed_authority_ceiling, tool_authority=authority, base=base,
        )
        return self.prepare_plan(
            request, seed, runtime=runtime, plugin_ids=frozenset(selected), tool_authority=authority,
            state_root=state_root, clock=clock,
        )

    def prepare_store(
        self,
        product_runtime: PackageProductRuntimeBindingV1,
        base_compilation: _FencedBaseT | None,
        state_root: Path,
        configurations: Mapping[str, _SelectedPluginConfiguration],
        external_ids: tuple[str, ...],
        /,
        *,
        base_type: type[_FencedBaseT],
        prepare_state_root: Callable[[Path], Path],
        session_id: str,
        clock: Callable[[], int],
        resume_parents: _PlanParentsT | None = None,
        revisions: ProductSelectedRevisions,
        resource_policy: ProductDataResourcePolicy[Any],
        missing_trust: str,
        approval_request: _StoreApprovalRequest[_WorkspaceRequestT],
        policy_revision: str | None = None,
    ) -> tuple[_FencedBaseT | None, _PreparationT]:
        """Keep selected revisions in custody until the complete preparation can be delivered."""
        from loushang.harness.package_product._selected_plugin_revisions import (
            SelectedProductPreparationScope,
            selected_runtime_recheck,
        )

        label = f"{self.product_label} Product"
        if base_compilation is not None and not isinstance(base_compilation, base_type):
            raise TypeError(f"{label} base compilation is invalid")
        if not isinstance(session_id, str) or not session_id.strip():
            capability = " Capability" if base_compilation is None else ""
            raise ValueError(f"{label}{capability} Session id is invalid")
        ordered_ids = self._configured_capability_ids(configurations, published=False)
        if policy_revision is None:
            policy_revision = self.default_policy_revision
        if base_compilation is None and (
            not isinstance(policy_revision, str) or not policy_revision
        ):
            raise ValueError(f"{label} Capability policy revision is invalid")
        self.read_clock(clock)
        prepared_state_root = prepare_state_root(state_root)

        with SelectedProductPreparationScope(
            product_runtime=product_runtime,
            open_runtime=partial(
                revisions.open_composition, product_runtime, ordered_ids,
                include_base=base_compilation is not None, external_ids=external_ids,
            ),
            plugin_ids=ordered_ids if base_compilation is None else None,
            label=f"{self.product_label} Product Capability",
        ) as (runtime, selected):
            seed, trust_revision, by_id, authority, plugin_ids = ProductPluginPlanSeed.compile_selected_capability_plan(
                runtime, selected, scope_id=f"session:{session_id.strip()}",
                base=base_compilation._data_base_selection() if base_compilation is not None else None,
                base_resource_admissions=(
                    base_compilation.product_composition.resource_admissions
                    if base_compilation is not None else ()
                ),
                product_id=self.product_id, product_label=self.product_label,
                policy_revision=policy_revision, configured_plugin_ids=configurations,
                configure_capability=lambda plugin_id: configurations[plugin_id].to_dict(),
                allowed_authority_ceiling=self.allowed_authority_ceiling,
                make_tool_authority=self.make_tool_authority, base_plugin_id=self.base_plugin_id,
                resource_policy=resource_policy, missing_trust=missing_trust,
            )
            request = approval_request(
                clock=clock, plugin_ids=plugin_ids,
                product_policy_revision=seed.plan.context.policy_revision,
                source_trust_policy_revision=trust_revision,
            )
            base = by_id[self.base_plugin_id] if base_compilation is not None else None
            external = tuple(by_id[item] for item in external_ids) if base is not None else ()
            prepared = self.prepare_plan(
                request, seed, runtime=runtime, plugin_ids=plugin_ids, tool_authority=authority,
                state_root=prepared_state_root, clock=clock, resume_parents=resume_parents,
                fenced_owner_manifests=() if base is None else (base, *external),
            )
            prepared.selection_recheck = selected_runtime_recheck(runtime)
            if base_compilation is None:
                return None, prepared
            assert base is not None
            product = prepared.product
            combined_base = _complete_product_base_compilation(
                base_compilation, base, external, plan=prepared.selection.plan,
                compilation=product.product_composition,
                owners=product.request.contribution_request.owner_bindings,
                capture_bodies=resource_policy.capture_bodies,
                read_capabilities=lambda: tuple(by_id[plugin_id] for plugin_id in sorted(plugin_ids)),
            )
            return combined_base, prepared


def prepare_selected_agent_capabilities(
    seed: ProductPluginPlanSeed,
    selection: PluginSelection,
    *,
    catalog_policy: CatalogContributionOwnerPolicy,
    reject_catalog: Callable[[Sequence[str]], Exception],
    product_label: str,
    provider_authorities: Callable[[], Mapping[str, CapabilityProviderOwnerAuthority]],
    provider_definitions: Callable[[frozenset[str]], Iterable[CapabilityDefinition]],
    evaluated_at: Callable[[], int],
    fenced_owner_manifests: tuple[PackageProductSelectedPluginManifestV1, ...] | None = None,
) -> tuple[
    ProductPluginCompositionPreparation, Mapping[str, CapabilityProviderOwnerAuthority]
]:
    """Join an approved selection to Catalog owners and declared primary Providers."""
    # An empty tuple is a fenced selection without pinned base or data owners.
    authorities = provider_authorities() if fenced_owner_manifests is not None else None
    selected_seed = _complete_catalog_plugin_selection_seed(
        seed, selection=selection, owner_policy=catalog_policy,
        reject=reject_catalog, product_label=product_label,
    )
    if authorities is None:
        authorities = provider_authorities()
    owner_candidates = (
        project_product_owner_candidates(
            selection,
            selected_manifests=fenced_owner_manifests,
            selection_changed=f"{product_label} Product base owner changed Store selection",
        )
        if fenced_owner_manifests else None
    )
    selected_authorities = authorities

    def select_primary(
        admissions: tuple[CapabilityProviderAdmissionRecord, ...],
    ) -> tuple[ProductCapabilityProviderChoice, ...]:
        return tuple(
            ProductCapabilityProviderChoice(
                capability_id=item.capability_id,
                provider_id=item.provider.provider_id,
                candidate_fingerprint=item.candidate_fingerprint,
            )
            for item in admissions
            if item.capability_id in selected_authorities
            and item.provider.provider_id
            == selected_authorities[item.capability_id].policy.allowed_provider_ids[0]
        )

    request = ProductPluginCompositionAssemblyRequest.for_agent_session(
        selected_seed,
        provider_definitions=tuple(
            definition
            for definition in provider_definitions(
                frozenset(selected_seed.selection.plan.selected_plugin_ids)
            )
            if definition.capability_id in selected_authorities
        ),
        provider_owner_bindings=tuple(
            ProductCapabilityProviderOwnerBinding(authority=authority)
            for _, authority in sorted(selected_authorities.items())
        ),
        select_capability_providers=select_primary,
        owner_candidates=owner_candidates,
    )
    return prepare_product_plugin_composition(request, evaluated_at=evaluated_at()), authorities


def prepare_product_plugin_composition(
    request: ProductPluginCompositionAssemblyRequest,
    *,
    evaluated_at: int,
) -> ProductPluginCompositionPreparation:
    """Compile and admit once before Product host Providers are constructed."""

    if not isinstance(request, ProductPluginCompositionAssemblyRequest):
        raise TypeError("Product Plugin composition assembly request is invalid")
    if isinstance(evaluated_at, bool) or not isinstance(evaluated_at, int):
        raise TypeError("Product Plugin composition time must be an integer")
    if evaluated_at < 0:
        raise ValueError("Product Plugin composition time cannot be negative")

    contribution_request = request.contribution_request
    selection = contribution_request.selection
    definitions_by_id = {
        item.capability_id: item for item in contribution_request.definitions
    }
    if len(definitions_by_id) != len(contribution_request.definitions):
        raise ValueError("Product Plugin Capability definitions must be unique")
    trust_by_plugin = {
        item.plugin_id: item for item in selection.plan.source_trust_snapshots
    }
    provider_candidates: list[
        tuple[
            CapabilityProviderCandidateEnvelope,
            PublishedPluginPackage,
            PluginSourceTrustSnapshotV1,
        ]
    ] = []
    for selected in selection.candidates:
        if selected.declaration.kind != "capability_provider":
            continue
        capability_id = selected.declaration.owner
        definition = definitions_by_id.get(capability_id)
        if definition is None:
            raise ProductCompositionAssemblyError(
                "Product composition has no Definition for a selected Provider.",
                code="product_provider_definition_missing",
                capability_ids=(capability_id,),
            )
        candidate = prepare_capability_provider_candidate(
            selection,
            selected,
            definition=definition,
        )
        trust = trust_by_plugin.get(candidate.binding_spec.plugin_id)
        if trust is None:
            raise ProductCompositionAssemblyError(
                "Product composition Provider trust provenance is missing.",
                code="product_provider_trust_missing",
                capability_ids=(candidate.provider.capability_id,),
            )
        provider_candidates.append((candidate, selected.package, trust))

    bindings_by_capability = {
        item.capability_id: item for item in request.provider_owner_bindings
    }
    required_capabilities = {
        item.provider.capability_id for item, _package, _trust in provider_candidates
    }
    supplied_capabilities = set(bindings_by_capability)
    if missing := required_capabilities - supplied_capabilities:
        raise ProductCompositionAssemblyError(
            "Product composition is missing an exact Capability Provider owner.",
            code="product_provider_owner_missing",
            capability_ids=tuple(missing),
        )
    if extra := supplied_capabilities - required_capabilities:
        raise ProductCompositionAssemblyError(
            "Product composition supplied an unused Capability Provider owner.",
            code="product_provider_owner_extra",
            capability_ids=tuple(extra),
        )

    product_composition = assemble_product_composition(
        contribution_request,
        evaluated_at=evaluated_at,
    )
    provider_admissions = tuple(
        bindings_by_capability[candidate.provider.capability_id].admit(
            candidate,
            evaluated_at=evaluated_at,
        )
        for candidate, _package, _trust in provider_candidates
    )
    return ProductPluginCompositionPreparation(
        request=request,
        product_composition=product_composition,
        provider_admissions=provider_admissions,
        provider_candidates=tuple(
            _PreparedCapabilityProviderCandidate(
                candidate=candidate,
                package=package,
                trust_snapshot=trust,
            )
            for candidate, package, trust in provider_candidates
        ),
        provider_choices=tuple(
            request.select_capability_providers(provider_admissions)
        ),
        evaluated_at=evaluated_at,
    )


def assemble_product_plugin_composition(
    request: ProductPluginCompositionAssemblyRequest,
    *,
    evaluated_at: int,
) -> ProductPluginCompositionAssembly:
    """Compile external Consumers and bind Product host Providers atomically."""

    return prepare_product_plugin_composition(
        request,
        evaluated_at=evaluated_at,
    ).bind_host_providers()


__all__: list[str] = []


def _prepare_catalog_plugin_plan_seed(
    receipt: ResourceCatalogInputReceipt,
    *,
    product_scope_id: str | None,
    evaluated_at: int,
    product_selection: PluginSelection | None = None,
    plan_seed: ProductPluginPlanSeed | None = None,
    include_configured_resource_plugins: bool = True,
    product_id: str,
    product_policy_revision: str,
    configured_trust_class: str,
    configured_trust_policy_revision: str,
    reject: Callable[[Sequence[str]], Exception],
    product_label: str,
) -> ProductPluginPlanSeed | None:
    """Merge package facts into an inert plan without finalizing selection."""
    seed_plan: PluginSelectionPlanV2 | None
    if plan_seed is not None:
        if not isinstance(plan_seed, ProductPluginPlanSeed):
            raise TypeError(f"{product_label} package Product plan seed is invalid")
        if product_selection is not None:
            raise ValueError(
                f"{product_label} package selection received two Product seeds"
            )
        seed_plan = plan_seed.plan
    else:
        seed_plan = product_selection.plan if product_selection is not None else None
    package_inputs = receipt.catalog_plugin_package_inputs
    if not package_inputs:
        return None
    if isinstance(evaluated_at, bool) or not isinstance(evaluated_at, int):
        raise TypeError(
            f"{product_label} package Resource admission time must be an integer"
        )
    if not isinstance(include_configured_resource_plugins, bool):
        raise TypeError("Configured Resource Plugin selection flag must be a boolean")
    seed_plugin_ids = (
        tuple(seed_plan.selected_plugin_ids) if seed_plan is not None else ()
    )
    selected_inputs = tuple(
        sorted(
            (
                item
                for item in package_inputs
                if item.package.manifest.name in seed_plugin_ids
                or (
                    include_configured_resource_plugins
                    and any(
                        (
                            reservation.kind == "resource_item"
                            for reservation in item.package.contribution_index.items
                        )
                    )
                )
            ),
            key=lambda item: item.package.manifest.name,
        )
    )
    if not selected_inputs:
        return None
    selected_input_by_id = {
        item.package.manifest.name: item for item in selected_inputs
    }
    seed_selected_contributions = (
        {
            (item.plugin_id, item.contribution_id)
            for item in seed_plan.selected_contributions
        }
        if seed_plan is not None
        else set()
    )
    seed_configuration_by_ref = (
        {
            (item.plugin_id, item.contribution_id): item.configuration
            for item in seed_plan.effective_configuration_set.entries
        }
        if seed_plan is not None
        else {}
    )

    def selected_reservation(plugin_id: str, contribution_id: str, kind: str) -> bool:
        if plugin_id in seed_plugin_ids:
            return (plugin_id, contribution_id) in seed_selected_contributions
        return kind == "resource_item"

    selected_source_fingerprints = {
        item.package.manifest.name: {
            reservation.source_descriptor_fingerprint
            for reservation in item.package.contribution_index.items
            if selected_reservation(
                item.package.manifest.name,
                reservation.contribution_id,
                reservation.kind,
            )
        }
        for item in selected_inputs
    }
    missing_seed_plugins = sorted(set(seed_plugin_ids) - set(selected_input_by_id))
    if missing_seed_plugins:
        raise reject(("product_selected_package_missing",))
    if seed_plan is not None:
        if plan_seed is not None:
            selected_seed_digests = {
                package.manifest.name: package.content_digest
                for package in plan_seed.packages
            }
        else:
            assert product_selection is not None
            selected_seed_digests = {
                candidate.package.manifest.name: candidate.package.content_digest
                for candidate in product_selection.candidates
            }
        if any(
            (
                selected_input_by_id[plugin_id].package.content_digest
                != selected_seed_digests.get(plugin_id)
                for plugin_id in seed_plugin_ids
            )
        ):
            raise reject(("product_selected_package_revision_mismatch",))
    scope_id = (
        seed_plan.context.scope_id
        if seed_plan is not None
        else product_scope_id.strip()
        if product_scope_id
        else f"session:{receipt.cwd}"
    )
    seed_instance_refs = (
        seed_plan.context.instance_revisions_by_plugin()
        if seed_plan is not None
        else {}
    )
    seed_trust = (
        {item.plugin_id: item for item in seed_plan.source_trust_snapshots}
        if seed_plan is not None
        else {}
    )
    instance_revision_refs = tuple(
        seed_instance_refs.get(item.package.manifest.name)
        or PluginInstanceRevisionRef.initial_for_scope(item.package.manifest.name, scope_id)
        for item in selected_inputs
    )
    context = (
        replace(seed_plan.context, instance_revision_refs=instance_revision_refs)
        if seed_plan is not None
        else PluginPreflightContextV1(
            product_id=product_id,
            scope_id=scope_id,
            policy_revision=product_policy_revision,
            instance_revision_refs=instance_revision_refs,
        )
    )
    plan = PluginSelectionPlanV2(
        context=context,
        selected_plugin_ids=tuple(
            (item.package.manifest.name for item in selected_inputs)
        ),
        selected_contributions=tuple(
            (
                PluginContributionRef(
                    item.package.manifest.name, reservation.contribution_id
                )
                for item in selected_inputs
                for reservation in item.package.contribution_index.items
                if selected_reservation(
                    item.package.manifest.name,
                    reservation.contribution_id,
                    reservation.kind,
                )
            )
        ),
        source_trust_snapshots=tuple(
            (
                seed_trust.get(item.package.manifest.name)
                or PluginSourceTrustSnapshotV1(
                    plugin_id=item.package.manifest.name,
                    package_source_identity=item.binding.source_identity,
                    source_trust_class=configured_trust_class,
                    source_trust_policy_revision=configured_trust_policy_revision,
                    trusted=True,
                )
                for item in selected_inputs
            )
        ),
        effective_configuration_set=PluginEffectiveConfigurationSetV1(
            entries=tuple(
                (
                    PluginEffectiveConfigurationEntry(
                        plugin_id=item.package.manifest.name,
                        contribution_id=reservation.contribution_id,
                        configuration=seed_configuration_by_ref.get(
                            (item.package.manifest.name, reservation.contribution_id),
                            reservation.configuration,
                        ),
                    )
                    for item in selected_inputs
                    for reservation in item.package.contribution_index.items
                    if reservation.source_descriptor_fingerprint
                    in selected_source_fingerprints[item.package.manifest.name]
                )
            )
        ),
        allowed_authority_ceiling=seed_plan.allowed_authority_ceiling
        if seed_plan is not None
        else (),
    )
    configured_resource_owners = {
        reservation.owner
        for item in selected_inputs
        if item.package.manifest.name not in seed_plugin_ids
        for reservation in item.package.contribution_index.items
        if reservation.kind == "resource_item"
    }
    owner_bindings = tuple(
        (
            _extend_configured_resource_owner_binding(
                item, configured_trust_class=configured_trust_class
            )
            if item.owner_key[0] in configured_resource_owners
            and item.owner_key[1] == "resource_item"
            else item
            for item in (plan_seed.owner_bindings if plan_seed is not None else ())
        )
    )
    return ProductPluginPlanSeed(
        plan=plan,
        packages=tuple((item.package for item in selected_inputs)),
        bindings=tuple((item.binding for item in selected_inputs)),
        owner_bindings=owner_bindings,
    )


SelectedProductDataDeclaration = tuple[
    "PackageProductSelectedPluginManifestV1",
    PluginContributionReservation,
    PluginDeclaration,
]


SelectedProductDataCandidatePreparer = Callable[
    [
        "PackageProductSelectedPluginManifestV1",
        PluginSelectionPlanV2,
        PluginContributionReservation,
        PluginDeclaration,
    ],
    OwnerContributionCandidateEnvelope,
]


def selected_data_declarations(
    manifest: PackageProductSelectedPluginManifestV1,
) -> Iterable[SelectedProductDataDeclaration]:
    return (
        (manifest, reservation, declaration)
        for reservation, declaration in manifest.verified_data_only_declarations()
    )


def assemble_agent_data_composition(
    plan: PluginSelectionPlanV2,
    declarations: Iterable[SelectedProductDataDeclaration],
    *,
    prepare: SelectedProductDataCandidatePreparer,
    bind_owners: Callable[
        [tuple[OwnerContributionCandidateEnvelope, ...]],
        tuple[ProductContributionOwnerBinding, ...],
    ],
    evaluated_at: int,
    incomplete: Callable[[], Exception] | None = None,
) -> tuple[ProductCompositionCompilation, tuple[ProductContributionOwnerBinding, ...]]:
    """Compile exact Store declarations and their owners against the Agent host."""
    selected_refs = set(plan.selected_contributions)
    candidates = tuple(
        prepare(item, plan, reservation, declaration)
        for item, reservation, declaration in declarations
        if PluginContributionRef(item.manifest.name, reservation.contribution_id)
        in selected_refs
    )
    if incomplete is not None and {
        PluginContributionRef(item.plugin_id, item.contribution_id)
        for item in candidates
    } != selected_refs:
        raise incomplete()
    owners = bind_owners(candidates)
    compilation = _assemble_product_contribution_candidates(
        plan=plan,
        candidates=candidates,
        owner_bindings=owners,
        mandatory_roots=_AGENT_HOST_REQUIRED_ROOTS,
        definitions=_AGENT_HOST_DEFINITIONS,
        select_optional_requirements=lambda _: (),
        evaluated_at=evaluated_at,
    )
    return compilation, owners


@dataclass(frozen=True, slots=True)
class ProductDataBaseSelection:
    """Existing facts for extending a base-only plan with external resources."""

    plan: PluginSelectionPlanV2
    manifest: PackageProductSelectedPluginManifestV1
    owner_bindings: tuple[ProductContributionOwnerBinding, ...]
    trust_classes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class StandaloneProductDataSelection:
    """Product context for Resources compiled without a base Plugin."""

    product_id: str
    scope_id: str
    policy_revision_prefix: str


def _complete_product_base_compilation(
    base: _FencedBaseT,
    selected: PackageProductSelectedPluginManifestV1,
    external: tuple[PackageProductSelectedPluginManifestV1, ...],
    *,
    plan: PluginSelectionPlanV2,
    compilation: ProductCompositionCompilation,
    owners: tuple[ProductContributionOwnerBinding, ...],
    capture_bodies: _CaptureResourceBodies[CapturedProductResourceBody],
    read_capabilities: Callable[[], tuple[PackageProductSelectedPluginManifestV1, ...]] | None = None,
) -> _FencedBaseT:
    """Capture admitted bytes before delivering the new immutable base selection."""
    bodies = capture_bodies(selected, compilation, external_selected=external)
    changes = {"selected_capability_manifests": read_capabilities()} if read_capabilities is not None else {}
    return replace(
        base, plan=plan, product_composition=compilation, owner_bindings=owners,
        resource_bodies=bodies, **changes, selected_external_data_manifests=external,
    )


@dataclass(frozen=True, slots=True)
class ProductDataResourcePolicy(Generic[_BodyT]):
    """Compile captured external Resources using their Product's trust policy."""

    trust_classes: tuple[str, ...]
    resource_owners: frozenset[str]
    permits_owner: Callable[[str, str], bool]
    prepare_candidate: SelectedProductDataCandidatePreparer
    make_resource_owners: Callable[[set[str]], tuple[ProductContributionOwnerBinding, ...]]
    capture_bodies: _CaptureResourceBodies[_BodyT]

    def bind_owners(
        self,
        bindings: tuple[ProductContributionOwnerBinding, ...],
        trust_by_owner: Mapping[str, tuple[str, ...]],
    ) -> tuple[ProductContributionOwnerBinding, ...]:
        missing = trust_by_owner.keys() - {item.owner_key[0] for item in bindings}
        if missing:
            bindings = (*bindings, *self.make_resource_owners(missing & self.resource_owners))
        return tuple(
            _rebind_resource_owner_trust(binding, trust_by_owner[binding.owner_key[0]])
            if binding.owner_key[0] in trust_by_owner
            else binding
            for binding in bindings
        )

    def extend_base(
        self, base: _FencedBaseT, external: tuple[PackageProductSelectedPluginManifestV1, ...],
        *, base_id: str, evaluated_at: int,
    ) -> _FencedBaseT:
        if not external:
            return base
        if base.plan.selected_plugin_ids != (base_id,):
            raise ValueError("External data extension requires the base-only plan")
        if tuple(sorted(item.manifest.name for item in external)) != tuple(
            item.manifest.name for item in external
        ):
            raise ValueError("External data selections must be sorted and unique")
        plan, compilation, owners = self.compile(external, base._data_base_selection, evaluated_at=evaluated_at)
        return _complete_product_base_compilation(
            base, base.selected_manifest, external, plan=plan, compilation=compilation,
            owners=owners, capture_bodies=self.capture_bodies,
        )

    def compile_standalone(
        self, selected: tuple[PackageProductSelectedPluginManifestV1, ...],
        *,
        composition_set: object,
        base_policy: ProductBasePluginPolicy,
        policy_revision_prefix: str,
        session_id: str,
        evaluated_at: int,
        make_result: Callable[
            [ProductCompositionCompilation, tuple[PackageProductSelectedPluginManifestV1, ...], tuple[_BodyT, ...]],
            _DataCompilationT,
        ],
    ) -> _DataCompilationT:
        if not selected or tuple(sorted(item.manifest.name for item in selected)) != tuple(
            item.manifest.name for item in selected
        ):
            raise ValueError("Product external data selections must be sorted and nonempty")
        if len({item.manifest.name for item in selected}) != len(selected):
            raise ValueError("Product external data Plugin identity is duplicated")
        label = base_policy.product_label
        composition = base_policy.require_composition(composition_set, f"{label} composition set is required")
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError(f"{label} Product Session id is invalid")
        if type(evaluated_at) is not int or evaluated_at < 0:
            raise ValueError(f"{label} Product evaluation time is invalid")
        context = StandaloneProductDataSelection(
            product_id=base_policy.product_id, scope_id=f"session:{session_id.strip()}",
            policy_revision_prefix=f"{policy_revision_prefix}:{composition.set_id}:{composition.fingerprint}",
        )
        _, compilation, _ = self.compile(
            selected, lambda: context,
            standalone=True, evaluated_at=evaluated_at,
        )
        bodies = self.capture_bodies(None, compilation, external_selected=selected)
        return make_result(compilation, selected, bodies)

    def compile(
        self,
        external: tuple[PackageProductSelectedPluginManifestV1, ...],
        read_context: Callable[[], ProductDataBaseSelection | StandaloneProductDataSelection],
        *,
        standalone: bool = False,
        evaluated_at: int,
    ) -> tuple[
        PluginSelectionPlanV2,
        ProductCompositionCompilation,
        tuple[ProductContributionOwnerBinding, ...],
    ]:
        """Capture typed declarations before compiling or binding their owners."""
        from loushang.harness.package_product._selected_plugin_revisions import (
            capture_external_data_declaration,
            fingerprint_external_data_selection,
        )

        invalid = (
            "Product external data Resource selection changed"
            if standalone
            else "External Product data Resource selection changed"
        )
        trust_classes = frozenset(self.trust_classes)
        declarations = tuple(
            (
                item,
                *capture_external_data_declaration(
                    item,
                    trust_classes=trust_classes,
                    resource_owners=self.resource_owners,
                    permits_owner=self.permits_owner,
                    invalid=invalid,
                    standalone=standalone,
                ),
            )
            for item in external
        )
        base: ProductDataBaseSelection | None = None
        if standalone:
            digest = fingerprint_external_data_selection(external)
            context = read_context()
            assert isinstance(context, StandaloneProductDataSelection)
            product_id, scope_id = context.product_id, context.scope_id
            policy_revision = f"{context.policy_revision_prefix}:{digest}"
        else:
            context = read_context()
            assert isinstance(context, ProductDataBaseSelection)
            base = context
            base_context = base.plan.context
            product_id, scope_id = base_context.product_id, base_context.scope_id
            policy_revision = base_context.policy_revision
        plan = build_product_data_selection_plan(
            ((item.manifest.name, reservation) for item, reservation, _ in declarations),
            product_id=product_id,
            scope_id=scope_id,
            policy_revision=policy_revision,
            plugin_ids=tuple(item.manifest.name for item in external),
            instance_refs=tuple(item.snapshot.instance_revision_ref for item in external),
            source_trust=(
                item.source_trust_snapshot
                for item in external
                if item.source_trust_snapshot is not None
            ),
            base=base.plan if base is not None else None,
        )
        inputs: Iterable[SelectedProductDataDeclaration] = declarations
        if base is not None:
            inputs = chain(selected_data_declarations(base.manifest), declarations)

        def bind_owners(
            candidates: tuple[OwnerContributionCandidateEnvelope, ...],
        ) -> tuple[ProductContributionOwnerBinding, ...]:
            trust_by_owner = {
                reservation.owner: self.trust_classes for _, reservation, _ in declarations
            }
            if base is not None:
                base_plugin_id = base.plan.selected_plugin_ids[0]
                for owner in {
                    candidate.owner_id
                    for candidate in candidates
                    if candidate.plugin_id == base_plugin_id
                } & trust_by_owner.keys():
                    trust_by_owner[owner] = (*base.trust_classes, *self.trust_classes)
            owners = self.bind_owners(
                base.owner_bindings if base is not None else (), trust_by_owner
            )
            return tuple(sorted(owners, key=lambda binding: binding.owner_key)) if base is not None else owners

        compilation, owners = assemble_agent_data_composition(
            plan, inputs, prepare=self.prepare_candidate, bind_owners=bind_owners,
            evaluated_at=evaluated_at,
        )
        return plan, compilation, owners


def _extend_configured_resource_owner_binding(
    binding: ProductContributionOwnerBinding, *, configured_trust_class: str
) -> ProductContributionOwnerBinding:
    """Make configured-package trust explicit while the plan is still inert."""
    policy = binding.authority.policy
    if configured_trust_class in policy.allowed_source_trust_classes:
        return binding
    return _rebind_resource_owner_trust(
        binding,
        tuple(sorted((*policy.allowed_source_trust_classes, configured_trust_class))),
        policy_revision=f"{policy.policy_revision}+configured-resources",
    )


def _rebind_resource_owner_trust(
    binding: ProductContributionOwnerBinding,
    trust_classes: tuple[str, ...],
    *,
    policy_revision: str | None = None,
) -> ProductContributionOwnerBinding:
    policy = binding.authority.policy
    return ProductContributionOwnerBinding(
        authority=OwnerContributionAuthority(
            replace(
                policy,
                policy_revision=(
                    policy.policy_revision if policy_revision is None else policy_revision
                ),
                allowed_source_trust_classes=trust_classes,
            )
        ),
        admission_ttl_seconds=binding.admission_ttl_seconds,
    )


def _finalize_catalog_plugin_plan_seed(
    seed: ProductPluginPlanSeed,
    *,
    resolve: Callable[[ProductPluginPlanSeed], PluginSelection] | None = None,
    owner_policy: CatalogContributionOwnerPolicy,
    reject: Callable[[Sequence[str]], Exception],
    product_label: str,
) -> ProductPluginSelectionSeed:
    """Finalize a complete package plan exactly once, then bind its owners."""
    if not isinstance(seed, ProductPluginPlanSeed):
        raise TypeError(f"{product_label} package Product plan seed is invalid")
    if resolve is None:
        outcome = PluginDeclarationHost().resolve(
            seed.packages,
            bindings=seed.bindings,
            plan=seed.plan,
            decision_lookup=PendingOnlyPluginExecutionDecisionLookup(),
        )
        if not isinstance(outcome, PluginSelection):
            raise reject(("package_declaration_selection_incomplete",))
        selection = outcome
    else:
        if not callable(resolve):
            raise TypeError(
                f"{product_label} package Product selection resolver is invalid"
            )
        selection = resolve(seed)
        if not isinstance(selection, PluginSelection) or selection.plan != seed.plan:
            raise reject(("package_declaration_selection_mismatch",))
    return _complete_catalog_plugin_selection_seed(
        seed,
        selection=selection,
        owner_policy=owner_policy,
        reject=reject,
        product_label=product_label,
    )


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
