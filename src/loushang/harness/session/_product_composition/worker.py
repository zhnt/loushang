"""Admitted Worker composition joined into the Product Session capability graph."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, fields, replace
from typing import TYPE_CHECKING, Self

from loushang.harness.capabilities import (
    MODEL_INPUT_CAPABILITY_DEFINITION,
    WORKSPACE_CAPABILITY_DEFINITION,
)
from loushang.harness.capabilities.consumer_requirements import (
    ProductCompositionCompilation,
    ProductCompositionCompiler,
)
from loushang.harness.capabilities.contracts import (
    CapabilityDefinition,
    CapabilityRequirement,
)
from loushang.harness.capabilities.provider_admission import (
    CapabilityProviderCandidateEnvelope,
    CapabilityProviderOwnerAuthority,
    _admit_provider_for_duration,
)
from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleProviderBinding,
)
from loushang.harness.capabilities.provider_selection import (
    ProductCapabilityProviderChoice,
    ProductCapabilityProviderResolver,
    ProductCapabilityProviderSelectionPlanV1,
    ResolvedCapabilityProviderSet,
)
from loushang.harness.capabilities.providers import CapabilityBundleProvider
from loushang.harness.session._product_composition._constants import (
    _AGENT_HOST_CAPABILITY_IDS,
    _AGENT_HOST_DEFINITIONS,
)
from loushang.harness.session.capability_composition_inputs import (
    SessionCapabilityCompositionInputs,
    SessionCapabilityWorkerComponentRequest,
    validate_session_capability_composition_closure,
)

if TYPE_CHECKING:
    from loushang.harness.package_product._worker_product_authority import (
        _ProductWorkerBasePolicyGuard,
    )
    from loushang.harness.worker.facet_owner import WorkerSymbolQueryProfile
    from loushang.harness.worker.product_activation import (
        ProductWorkerActivationReceiptV1,
    )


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
            product_id=product_id,
            worker_requirement=profile.requirement,
            worker_definition=profile.definition,
            make_provider=profile.provider,
            make_provider_owner=profile.owner_authority,
            read_candidate=read_candidate,
            error_type=error_type,
            error_prefix=error_prefix,
            invalid_composition_inputs=invalid_composition_inputs,
            invalid_session_inputs=invalid_session_inputs,
        )

    def __getstate__(self) -> list[object]:
        # Saved compose/validate methods may have only the original slots.
        return [
            getattr(self, item.name)
            for item in fields(self)
            if hasattr(self, item.name)
        ]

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
            ordinary=ordinary,
            worker=worker,
            definitions=tuple(definitions.values()),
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
