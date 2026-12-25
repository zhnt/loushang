"""Catalog package compiler and selection-seed completion for Product composition."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, cast

from loushang.harness.capabilities.contribution_admission import (
    CatalogConsumerContributionSpec,
    OwnerContributionAuthority,
    OwnerContributionKind,
    ResourceContributionSpec,
)
from loushang.harness.plugin_authoring.host import PluginDeclarationHost
from loushang.harness.resources._catalog_input_receipt import (
    ResourceCatalogInputReceipt,
)
from loushang.harness.resources.plugins.contribution_types import (
    PLUGIN_OWNER_CONTRIBUTION_KINDS,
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
)

if TYPE_CHECKING:
    from loushang.harness.capabilities.consumer_requirements import (
        ProductCompositionCompilation,
    )
    from loushang.harness.resources.plugins.selection import (
        PluginSelection,
    )
    from loushang.harness.session.product_composition_assembly import (
        ProductContributionOwnerBinding,
        ProductPluginPlanSeed,
        ProductPluginSelectionSeed,
    )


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
        self,
        receipt: ResourceCatalogInputReceipt,
        *,
        product_scope_id: str | None,
        evaluated_at: int,
        product_selection: PluginSelection | None = None,
        plan_seed: ProductPluginPlanSeed | None = None,
        include_configured_resource_plugins: bool = True,
    ) -> ProductPluginPlanSeed | None:
        from loushang.harness.session import product_composition_assembly as assembly

        return assembly._prepare_catalog_plugin_plan_seed(
            receipt,
            product_scope_id=product_scope_id,
            evaluated_at=evaluated_at,
            product_selection=product_selection,
            plan_seed=plan_seed,
            include_configured_resource_plugins=include_configured_resource_plugins,
            product_id=self.owners.product_id,
            product_policy_revision=self.product_policy_revision,
            configured_trust_class=self.owners.configured_trust_class,
            configured_trust_policy_revision=self.trust_policy_revision,
            reject=self.reject,
            product_label=self.product_label,
        )

    def finalize(
        self,
        seed: ProductPluginPlanSeed,
        *,
        resolve: Callable[[ProductPluginPlanSeed], PluginSelection] | None = None,
    ) -> ProductPluginSelectionSeed:
        from loushang.harness.session import product_composition_assembly as assembly

        return assembly._finalize_catalog_plugin_plan_seed(
            seed,
            resolve=resolve,
            owner_policy=self.owners,
            reject=self.reject,
            product_label=self.product_label,
        )

    def complete(
        self,
        seed: ProductPluginPlanSeed,
        *,
        selection: PluginSelection,
    ) -> ProductPluginSelectionSeed:
        return _complete_catalog_plugin_selection_seed(
            seed,
            selection=selection,
            owner_policy=self.owners,
            reject=self.reject,
            product_label=self.product_label,
        )

    def compile(
        self,
        receipt: ResourceCatalogInputReceipt,
        product_scope_id: str | None,
        evaluated_at: int,
        product_selection: PluginSelection | None,
    ) -> ProductCompositionCompilation | None:
        from loushang.harness.session import product_composition_assembly as assembly

        plan = self.prepare(
            receipt,
            product_scope_id=product_scope_id,
            evaluated_at=evaluated_at,
            product_selection=product_selection,
        )
        if plan is None:
            return None
        return assembly.assemble_product_composition(
            assembly.ProductCompositionAssemblyRequest.for_agent_session(
                self.finalize(plan)
            ),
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
    from loushang.harness.session import product_composition_assembly as assembly

    if not isinstance(seed, assembly.ProductPluginPlanSeed):
        raise TypeError(f"{product_label} package Product plan seed is invalid")
    if not isinstance(selection, PluginSelection) or selection.plan != seed.plan:
        raise ValueError(
            f"{product_label} package Product selection does not match its plan"
        )

    owner_collections: dict[tuple[str, OwnerContributionKind], set[str]] = {}
    owner_trust_classes: dict[tuple[str, OwnerContributionKind], set[str]] = {}
    for candidate in assembly.project_product_owner_candidates(selection):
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
            binding = assembly.ProductContributionOwnerBinding(
                authority=OwnerContributionAuthority.for_direct_session(
                    owner_id=owner_id,
                    contribution_kind=contribution_kind,
                    product_id=owner_policy.product_id,
                    policy_revision=owner_policy.policy_revision(
                        owner_id, contribution_kind
                    ),
                    trust_classes=tuple(sorted(trust_classes)),
                    collection_ids=tuple(sorted(collection_ids)),
                )
            )
        owner_bindings.append(binding)
    return assembly.ProductPluginSelectionSeed(
        selection=selection,
        packages=seed.packages,
        bindings=seed.bindings,
        owner_bindings=tuple(owner_bindings),
    )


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
    from loushang.harness.session import product_composition_assembly as assembly

    seed_plan: PluginSelectionPlanV2 | None
    if plan_seed is not None:
        if not isinstance(plan_seed, assembly.ProductPluginPlanSeed):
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
        or PluginInstanceRevisionRef.initial_for_scope(
            item.package.manifest.name, scope_id
        )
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
            assembly._extend_configured_resource_owner_binding(
                item, configured_trust_class=configured_trust_class
            )
            if item.owner_key[0] in configured_resource_owners
            and item.owner_key[1] == "resource_item"
            else item
            for item in (plan_seed.owner_bindings if plan_seed is not None else ())
        )
    )
    return assembly.ProductPluginPlanSeed(
        plan=plan,
        packages=tuple((item.package for item in selected_inputs)),
        bindings=tuple((item.binding for item in selected_inputs)),
        owner_bindings=owner_bindings,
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
    from loushang.harness.session import product_composition_assembly as assembly

    if not isinstance(seed, assembly.ProductPluginPlanSeed):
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
    return assembly._complete_catalog_plugin_selection_seed(
        seed,
        selection=selection,
        owner_policy=owner_policy,
        reject=reject,
        product_label=product_label,
    )
