"""Product trust and declaration policy for the two shipped scenarios."""

from __future__ import annotations

from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from time import time_ns

from loushang.harness.approval._plugin_issuance import PluginApprovalWindow
from loushang.harness.approval.plugin_execution import (
    PluginApprovalAuthorizationV1,
    PluginExecutionDecisionJournal,
)
from loushang.harness.capabilities.consumer_requirements import (
    ProductCompositionAuthorityContext,
)
from loushang.harness.capabilities.contracts import (
    CapabilityContractRange,
    CapabilityDefinition,
    CapabilityRequirement,
)
from loushang.harness.capabilities.provider_admission import (
    CapabilityProviderAdmissionRecord,
    CapabilityProviderBindingSpec,
    CapabilityProviderOwnerAuthority,
    CapabilityProviderOwnerPolicy,
)
from loushang.harness.capabilities.providers import CapabilityBundleProvider
from loushang.harness.plugin_authoring.capability_provider import (
    PLUGIN_PROVIDER_SELECTION_RULE,
)
from loushang.harness.plugin_authoring.coordinator import PluginDeclarationCoordinator
from loushang.harness.plugin_authoring.evaluator import PluginDefinitionEvaluator
from loushang.harness.plugin_authoring.provider_admission import (
    prepare_capability_provider_candidate,
)
from loushang.harness.resources.packages.materializer import PackageMaterializer
from loushang.harness.resources.plugins.authority import (
    PluginResolutionAuthority,
    PluginRuntimeResolution,
)
from loushang.harness.resources.plugins.import_realm import PluginImportRealm
from loushang.harness.resources.plugins.selection import (
    PluginContributionRef,
    PluginEffectiveConfigurationEntry,
    PluginInstanceRevisionRef,
    PluginPreflightAcceptedOutcome,
    PluginPreflightPendingApprovalOutcome,
    PluginSelection,
    PluginSelectionResolver,
    PluginSourceTrustSnapshotV1,
    build_product_plugin_selection_plan,
)
from loushang.harness.resources.plugins.types import (
    PluginSource,
    PublishedPluginPackage,
)

PINS = {
    "echo": "eaced6960d89389a7f0d2bd3e595e2de9bba0a348e8c171912f3fcf0a537484e",
    "upper": "7e22db3e07e8eddda8cdb165347db90bd53bffea650e28e081028c4560c96468",
}
DEFINITION = CapabilityDefinition(
    capability_id="coding.workflow",
    owner_id="coding",
    contract_version=1,
    facets=("factory",),
    scope="session",
    refresh_boundary="sealed",
    phase="final",
)
REQUIREMENT = CapabilityRequirement(
    capability=DEFINITION.capability_id,
    facets=DEFINITION.facets,
    compatible_contract=CapabilityContractRange.exact(1),
)


def now() -> int:
    return time_ns() // 1_000_000


@dataclass(frozen=True)
class ApprovedWorkflow:
    storage: Path
    window: PluginApprovalWindow
    package: PublishedPluginPackage
    trust: PluginSourceTrustSnapshotV1
    owner: CapabilityProviderOwnerAuthority
    admission: CapabilityProviderAdmissionRecord


def expected_provider(name: str) -> CapabilityBundleProvider:
    return CapabilityBundleProvider.for_definition(
        DEFINITION,
        provider_id="org.loushang.workflow/" + name,
        implementation_version=1,
        source_id="plugin:workflow-" + name,
        selection_rule=PLUGIN_PROVIDER_SELECTION_RULE,
    )


def _publish(
    name: str, root: Path, custody: ExitStack
) -> tuple[PluginRuntimeResolution, PluginSourceTrustSnapshotV1]:
    pin = PINS[name]
    plugin_id = "workflow-" + name
    source = root / plugin_id
    source.mkdir()
    # Normalize checkout line endings before the revision digest check.
    for file in (Path(__file__).parent / "packages" / name).iterdir():
        if file.name == "__pycache__":
            continue
        if file.is_symlink() or not file.is_file():
            raise ValueError("Unexpected workflow package entry")
        (source / file.name).write_bytes(file.read_text(encoding="utf-8").encode())
    authority = PluginResolutionAuthority()
    runtime = authority.publish_runtime(
        (authority.inspect(PluginSource(path=source)),),
        binding_store=PackageMaterializer(
            install_root=root / "installed", plugin_revision_root=root / "revisions"
        ),
    )
    custody.callback(runtime.close)
    [package] = runtime.packages
    [binding] = runtime.bindings
    if (
        package.content_digest != pin
        or package.manifest.name != plugin_id
        or package.dependency_lock.python_distributions
    ):
        raise ValueError("Unapproved workflow package")
    trust = PluginSourceTrustSnapshotV1(
        plugin_id=plugin_id,
        package_source_identity=binding.source_identity,
        source_trust_class="host-equivalent-local",
        source_trust_policy_revision="workflow-1",
        trusted=True,
    )
    return runtime, trust


def _declare(
    root: Path,
    context: ProductCompositionAuthorityContext,
    runtime: PluginRuntimeResolution,
    trust: PluginSourceTrustSnapshotV1,
    window: PluginApprovalWindow,
) -> PluginSelection:
    plugin_id = trust.plugin_id
    contribution = "workflow-provider"
    plan = build_product_plugin_selection_plan(
        product_id=context.product_id,
        scope_id=context.scope_id,
        policy_revision=context.product_policy_revision,
        plugin_ids=(plugin_id,),
        instance_refs=(
            PluginInstanceRevisionRef(
                instance_id=f"{plugin_id}@{context.scope_id}",
                plugin_id=plugin_id,
                revision=1,
            ),
        ),
        source_trust=(trust,),
        allowed_authority_ceiling=(),
        selected_contributions=(PluginContributionRef(plugin_id, contribution),),
        additions=(
            PluginEffectiveConfigurationEntry(
                plugin_id=plugin_id, contribution_id=contribution, configuration={}
            ),
        ),
    )
    journal = PluginExecutionDecisionJournal(
        root / "execution.jsonl", scope_kind="workspace", scope_id=context.scope_id
    )
    resolver = PluginSelectionResolver()
    pending = resolver.preflight(
        runtime.packages, bindings=runtime.bindings, plan=plan, decision_lookup=journal
    )
    if not isinstance(pending, PluginPreflightPendingApprovalOutcome):
        raise ValueError("Workflow declaration not eligible")
    [subject] = pending.subjects
    window.issue_definition(journal, subject, revocation_epoch=0)
    accepted = resolver.preflight(
        runtime.packages, bindings=runtime.bindings, plan=plan, decision_lookup=journal
    )
    if not isinstance(accepted, PluginPreflightAcceptedOutcome):
        raise ValueError("Workflow declaration not approved")
    return PluginDeclarationCoordinator(
        resolver,
        execution_evaluator=PluginDefinitionEvaluator(
            decision_journal=journal,
            import_realm=PluginImportRealm(),
            clock=now,
        ),
    ).finalize(accepted.accepted)


def approve(
    name: str, context: ProductCompositionAuthorityContext, custody: ExitStack
) -> ApprovedWorkflow:
    root = Path(custody.enter_context(TemporaryDirectory(prefix="loushang-workflow-")))
    runtime, trust = _publish(name, root, custody)
    [package] = runtime.packages
    window = PluginApprovalWindow(
        issued_at=context.evaluated_at,
        ttl_ms=3_600_000,
        authorization=lambda: PluginApprovalAuthorizationV1.direct(
            actor_id="operator:cli", source="workflow-provider-" + name
        ),
    )
    selection = _declare(root, context, runtime, trust, window)
    [selected] = selection.candidates
    candidate = prepare_capability_provider_candidate(
        selection, selected, definition=DEFINITION
    )
    provider = expected_provider(name)
    if (
        candidate.provider != provider
        or not isinstance(candidate.binding_spec, CapabilityProviderBindingSpec)
        or candidate.binding_spec.disposer is None
    ):
        raise ValueError("Incompatible workflow provider")
    owner = CapabilityProviderOwnerAuthority(
        CapabilityProviderOwnerPolicy(
            capability_id=DEFINITION.capability_id,
            owner_id=DEFINITION.owner_id,
            policy_revision="workflow-1",
            revocation_epoch=0,
            allowed_provider_ids=(provider.provider_id,),
            allowed_source_trust_classes=(trust.source_trust_class,),
            authority_ceiling=(),
        )
    )
    start = window.issued_at
    end = start + window.ttl_ms
    eligibility = owner.grant_eligibility(candidate, issued_at=start, expires_at=end)
    admission = owner.admit(
        candidate, eligibility=eligibility, issued_at=start, expires_at=end
    )
    return ApprovedWorkflow(root, window, package, trust, owner, admission)
