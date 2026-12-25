"""Add one approved, tool-free provider to an ordinary Coding Session."""

from dataclasses import replace
from secrets import token_hex

from loushang.harness.approval.plugin_activation import PluginActivationDecisionJournal
from loushang.harness.capabilities import (
    MODEL_INPUT_CAPABILITY_DEFINITION,
    WORKSPACE_CAPABILITY_DEFINITION,
)
from loushang.harness.capabilities.component_host import CapabilityComponentHost
from loushang.harness.capabilities.consumer_requirements import (
    ProductCompositionCompiler,
)
from loushang.harness.capabilities.provider_selection import (
    ProductCapabilityProviderChoice,
    ProductCapabilityProviderResolver,
    ProductCapabilityProviderSelectionPlanV1,
)
from loushang.harness.resources.plugins.import_realm import PluginImportRealm
from loushang.harness.session.capability_composition_inputs import (
    SessionCapabilityComponentRequest,
    SessionCapabilityCompositionInputs,
)

from .policy import DEFINITION, REQUIREMENT, ApprovedWorkflow, now


def join(
    ordinary: SessionCapabilityCompositionInputs, approved: ApprovedWorkflow
) -> tuple[SessionCapabilityCompositionInputs, CapabilityComponentHost]:
    base = ordinary.product_composition
    context = base.authority_context
    roots = base.consumer_requirements
    previous = ordinary.resolved_providers
    key = DEFINITION.capability_id
    if (
        key in roots.roots
        or key in previous.roots
        or any(
            item.plugin_id == approved.trust.plugin_id
            for item in context.trust_snapshots
        )
    ):
        raise ValueError("Overlapping workflow selection")
    definitions = (
        MODEL_INPUT_CAPABILITY_DEFINITION,
        WORKSPACE_CAPABILITY_DEFINITION,
        *(item.definition for item in previous.entries),
        DEFINITION,
    )
    compilation = ProductCompositionCompiler().compile(
        authority_context=replace(
            context, trust_snapshots=(*context.trust_snapshots, approved.trust)
        ),
        mandatory_roots=tuple(sorted((*roots.mandatory_roots, key))),
        admissions=(*base.resource_admissions, *base.catalog_admissions),
        definitions=definitions,
        optional_choices=roots.optional_choices,
    )
    owner = approved.owner.snapshot()
    choice = ProductCapabilityProviderChoice(
        capability_id=key,
        provider_id=approved.admission.candidate.provider.provider_id,
        candidate_fingerprint=approved.admission.candidate_fingerprint,
    )
    resolved = ProductCapabilityProviderResolver().resolve(
        ProductCapabilityProviderSelectionPlanV1(
            product_id=context.product_id,
            policy_revision=context.product_policy_revision,
            roots=tuple(sorted((*previous.roots, key))),
            choices=tuple(
                sorted(
                    (*(item.choice for item in previous.entries), choice),
                    key=lambda item: item.capability_id,
                )
            ),
        ),
        definitions=definitions,
        admissions=(*(item.admission for item in previous.entries), approved.admission),
        owner_snapshots=(
            *(item.owner_snapshot for item in ordinary.component_requests),
            owner,
        ),
        evaluated_at=context.evaluated_at,
        prebound_providers=previous.prebound_providers,
    )
    selected = {item.capability_id: item for item in resolved.entries}
    if (
        any(selected.get(item.capability_id) != item for item in previous.entries)
        or resolved.prebound_providers != previous.prebound_providers
        or not set(previous.optional_decisions).issubset(resolved.optional_decisions)
        or compilation.resource_admissions != base.resource_admissions
        or compilation.catalog_admissions != base.catalog_admissions
        or compilation.consumer_requirements.entries != roots.entries
    ):
        raise ValueError("Workflow changed existing composition")
    journal = PluginActivationDecisionJournal(
        approved.storage / "activation.jsonl", scope_id=context.scope_id
    )
    host = CapabilityComponentHost(
        decision_journal=journal,
        import_realm=PluginImportRealm(),
        host_boot_id=token_hex(16),
        clock=now,
        owner_snapshot_reader=lambda _: approved.owner.snapshot(),
        trust_snapshot_reader=lambda *_: approved.trust,
        product_policy_revision_reader=lambda *_: context.product_policy_revision,
    )
    subject = host.activation_subject(
        selected[key], owner_snapshot=owner, trust_snapshot=approved.trust
    )
    decision = approved.window.issue_activation(journal, subject)
    request = SessionCapabilityComponentRequest(
        resolved=selected[key],
        package=approved.package,
        owner_snapshot=owner,
        trust_snapshot=approved.trust,
        activation_decision_id=decision.decision_id,
        component_host=host,
    )
    requests = [
        replace(item, resolved=selected[item.capability_id])
        for item in ordinary.component_requests
    ]
    requests.append(request)
    return SessionCapabilityCompositionInputs(
        product_composition=compilation,
        resolved_providers=resolved,
        component_requests=tuple(sorted(requests, key=lambda item: item.capability_id)),
        host_consumer_requirements=tuple(
            sorted(
                (*ordinary.host_consumer_requirements, REQUIREMENT),
                key=lambda item: item.capability,
            )
        ),
    ), host
