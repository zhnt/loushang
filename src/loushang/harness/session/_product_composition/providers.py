"""Resolve and approve providers for an already selected product."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, TypeVar

from loushang.harness.capabilities.component_host import (
    CapabilityActivationApprovalIssuer,
    CapabilityComponentHost,
)
from loushang.harness.capabilities.consumer_requirements import (
    ProductCompositionCompilation,
)
from loushang.harness.capabilities.contracts import CapabilityDefinition
from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionAuthority,
    OwnerContributionCandidateEnvelope,
)
from loushang.harness.capabilities.provider_admission import (
    CapabilityProviderAdmissionRecord,
    CapabilityProviderCandidateEnvelope,
    CapabilityProviderOwnerAuthority,
    CapabilityProviderOwnerSnapshot,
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
from loushang.harness.plugin_authoring.provider_admission import (
    prepare_capability_provider_candidate,
)
from loushang.harness.resources.plugins.selection import (
    PluginSelection,
    PluginSourceTrustSnapshotV1,
)
from loushang.harness.resources.plugins.types import PublishedPluginPackage
from loushang.harness.session._product_composition._constants import (
    _AGENT_HOST_CAPABILITY_IDS,
)
from loushang.harness.session._product_composition.contributions import (
    ProductCompositionAssemblyError,
    ProductCompositionAssemblyRequest,
    ProductPluginSelectionSeed,
    _bind_authority,
    assemble_product_composition,
)
from loushang.harness.session.capability_composition_inputs import (
    SessionCapabilityComponentRequest,
    SessionCapabilityCompositionInputs,
    SessionCapabilityOwnerAuthorityGate,
    validate_session_capability_composition_closure,
)

if TYPE_CHECKING:
    from loushang.harness.approval._plugin_resume_parents import (
        _PluginResumeParentMethods,
    )
    from loushang.harness.config.agent import CapabilityMountMode
    from loushang.harness.resources.plugins.distribution_evidence import (
        InstalledPythonDistributionEvidenceResolver,
    )


ProductCapabilityProviderSelector = Callable[
    [tuple[CapabilityProviderAdmissionRecord, ...]],
    tuple[ProductCapabilityProviderChoice, ...],
]
_ToolPackOwnerT = TypeVar("_ToolPackOwnerT")


@dataclass(frozen=True, slots=True)
class BoundBasePluginSession:
    """One compiled base Plugin with its Session workspace Provider bound."""

    plugin_assembly: ProductPluginCompositionAssembly
    session_inputs: SessionCapabilityCompositionInputs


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
            decision_ids[candidate.capability_id] = host.approve_selected_activation(
                candidate.resolved,
                owner_snapshot=candidate.owner_snapshot,
                trust_snapshot=candidate.trust_snapshot,
                approval_owner=approval_owner,
                product_label=product_label,
                error_code_prefix=error_code_prefix,
                error_factory=error_factory,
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
                raise ValueError(
                    f"{label} requires one exact admission for {plugin_id}"
                )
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
