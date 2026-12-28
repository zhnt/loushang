"""Inert Product Plugin plan seed and lineage validation."""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass, replace
from itertools import chain
from typing import TYPE_CHECKING, Any

from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionAdmissionRecord,
    OwnerContributionAuthority,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PackageProductSelectedPluginManifestV1,
)
from loushang.harness.resources.plugins.authority import PluginRuntimeResolution
from loushang.harness.resources.plugins.selection import (
    PluginEffectiveConfigurationEntry,
    PluginInstanceRevisionRef,
    PluginSelectionPlanV2,
    PluginSourceTrustSnapshotV1,
    build_product_plugin_selection_plan,
)
from loushang.harness.resources.plugins.types import (
    PluginSourceBinding,
    PublishedPluginPackage,
)

if TYPE_CHECKING:
    from loushang.harness.session._product_composition.data import (
        ProductDataBaseSelection,
        ProductDataResourcePolicy,
    )
    from loushang.harness.session.product_composition_assembly import (
        ProductContributionOwnerBinding,
        _PluginSessionLease,
    )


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
        manifest: PackageProductSelectedPluginManifestV1,
        message: str,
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
            else (
                cls._require_selected_source_trust(item, missing) for item in selected
            )
        )
        revisions = {
            item.source_trust_policy_revision for item in trust if item is not None
        }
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
                if base is None
                else f"{product_label} Product trust policy changed"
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
                by_id[plugin_id].snapshot.instance_revision_ref
                for plugin_id in plugin_ids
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
            policy_revision=policy_revision
            if base is None
            else base.plan.context.policy_revision,
            plugin_ids=plugin_ids,
            instance_refs=tuple(
                management_leases[plugin_id].instance_revision_ref
                if plugin_id in management_leases
                else PluginInstanceRevisionRef.initial_for_scope(plugin_id, scope_id)
                for plugin_id in plugin_ids
            ),
            source_trust=(
                PluginSourceTrustSnapshotV1.trusted_binding(
                    package.manifest.name,
                    binding,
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
        package_bindings: tuple[
            tuple[PublishedPluginPackage, PluginSourceBinding], ...
        ],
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
        import loushang.harness.session.product_composition_assembly as assembly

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
            owner_bindings=(
                *owner_bindings,
                assembly.ProductContributionOwnerBinding(authority=tool_authority),
            ),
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
                item
                for item in self.owner_bindings
                if item.owner_key[1] == "resource_item"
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

    import loushang.harness.session.product_composition_assembly as assembly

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
    if any(
        not isinstance(item, assembly.ProductContributionOwnerBinding)
        for item in owners
    ):
        raise TypeError("Product Plugin seed contribution owners are invalid")
    owner_keys = tuple(item.owner_key for item in owners)
    if len(owner_keys) != len(set(owner_keys)):
        raise ValueError("Product Plugin seed contribution owners repeat")
    return packages, bindings, owners
