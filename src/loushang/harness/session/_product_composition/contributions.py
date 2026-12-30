"""Exact contribution ownership, seed lineage and registration authority."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, TypeVar

from loushang.harness.capabilities.consumer_requirements import (
    ProductCapabilityConsumerRequirementPreview,
    ProductCapabilityOptionalRequirementChoice,
    ProductCompositionAuthorityContext,
    ProductCompositionCompilation,
    ProductCompositionCompiler,
)
from loushang.harness.capabilities.contracts import CapabilityDefinition
from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionAdmissionRecord,
    OwnerContributionAuthority,
    OwnerContributionCandidateEnvelope,
    OwnerContributionKind,
    OwnerContributionSnapshot,
)
from loushang.harness.plugin_authoring.contribution_admission import (
    prepare_owner_contribution_candidate,
)
from loushang.harness.resources.plugins.contribution_types import (
    PLUGIN_OWNER_CONTRIBUTION_KINDS,
)
from loushang.harness.resources.plugins.selection import (
    PluginContributionRef,
    PluginSelection,
    PluginSelectionPlanV2,
    PluginSourceTrustSnapshotV1,
)
from loushang.harness.resources.plugins.types import (
    PluginSourceBinding,
    PublishedPluginPackage,
)
from loushang.harness.session._product_composition._constants import (
    _AGENT_HOST_DEFINITIONS,
    _AGENT_HOST_REQUIRED_ROOTS,
)
from loushang.harness.session.capability_composition_inputs import (
    SessionCapabilityOwnerAuthorityGate,
)
from loushang.harness.tools.workspace.factory import ToolsOptions

if TYPE_CHECKING:
    from loushang.harness.package_product.product_local_wheel_runtime import (
        PackageProductSelectedPluginManifestV1,
    )


ProductOptionalRequirementSelector = Callable[
    [ProductCapabilityConsumerRequirementPreview],
    tuple[ProductCapabilityOptionalRequirementChoice, ...],
]
_ToolPackOwnerT = TypeVar("_ToolPackOwnerT")
_CommandPackOwnerT = TypeVar("_CommandPackOwnerT")
_RegistrationOwnersT = TypeVar("_RegistrationOwnersT")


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

    return (
        tool,
        command,
        _bind_authority(
            context,
            context,
            authorities.get,
            read_policy,
            clock=clock,
            label=f"{label} owner",
        ),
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
                    policy.policy_revision
                    if policy_revision is None
                    else policy_revision
                ),
                allowed_source_trust_classes=trust_classes,
            )
        ),
        admission_ttl_seconds=binding.admission_ttl_seconds,
    )
