"""Workspace capability activation and plan policies for Product composition."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, Generic, Protocol, TypeVar, cast

from loushang.harness.capabilities import WORKSPACE_CAPABILITY_DEFINITION
from loushang.harness.capabilities.component_host import (
    CapabilityActivationApprovalIssuer,
)
from loushang.harness.capabilities.consumer_requirements import (
    ProductCompositionCompilation,
)
from loushang.harness.capabilities.contracts import CapabilityDefinition
from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionAuthority,
)
from loushang.harness.capabilities.provider_admission import (
    CapabilityProviderAdmissionRecord,
    CapabilityProviderOwnerAuthority,
    CapabilityProviderOwnerPolicy,
)
from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleProviderBinding,
)
from loushang.harness.capabilities.provider_selection import (
    ProductCapabilityProviderChoice,
)
from loushang.harness.capabilities.providers import CapabilityBundleProvider
from loushang.harness.plugin_authoring.host import PluginDeclarationHost
from loushang.harness.resources.plugins.authority import PluginRuntimeResolution
from loushang.harness.resources.plugins.selection import PluginSelection
from loushang.harness.session._cleanup import run_cleanup_steps
from loushang.harness.session._product_composition.catalog import (
    CatalogContributionOwnerPolicy,
    _complete_catalog_plugin_selection_seed,
)
from loushang.harness.session._product_composition.contributions import (
    project_product_owner_candidates,
)
from loushang.harness.session._product_composition.data import (
    _complete_product_base_compilation,
    _FencedBaseT,
)
from loushang.harness.session._product_composition.plan_seed import (
    ProductPluginPlanSeed,
)
from loushang.harness.session._product_composition.providers import (
    ProductCapabilityProviderOwnerBinding,
    ProductPluginCompositionAssembly,
    ProductPluginCompositionAssemblyRequest,
    ProductPluginCompositionPreparation,
    prepare_product_plugin_composition,
)
from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
    _PreparedCompositionCleanup,
    _PublishedCapabilityComposition,
)

if TYPE_CHECKING:
    from loushang.harness.approval._plugin_resume_parents import (
        _PluginResumeParentMethods,
    )
    from loushang.harness.approval.plugin_execution import PluginApprovalAuthorizationV1
    from loushang.harness.capabilities.component_host import CapabilityComponentHost
    from loushang.harness.config.agent import CapabilityMountMode
    from loushang.harness.package_product._selected_plugin_revisions import (
        ProductSelectedRevisions,
    )
    from loushang.harness.package_product.product_local_wheel_runtime import (
        PackageProductSelectedPluginManifestV1,
    )
    from loushang.harness.package_product.product_runtime import (
        PackageProductRuntimeBindingV1,
    )
    from loushang.harness.plugin_authoring.host import PluginDefinitionApprovalIssuer
    from loushang.harness.plugin_management.assembly import (
        _ManagedCapabilitySpec,
        _ManagedPluginErrors,
        _ManagedPluginLifecycle,
        _OptionalRevisions,
    )
    from loushang.harness.resources.packages.materializer import PackageMaterializer
    from loushang.harness.resources.plugins.distribution_evidence import (
        InstalledPythonDistributionEvidenceResolver,
    )
    from loushang.harness.session._product_composition.base_plugin import (
        _PreparedBasePluginComposition,
    )
    from loushang.harness.session._product_composition.data import (
        ProductDataResourcePolicy,
    )
    from loushang.harness.session.capability_composition_inputs import (
        SessionCapabilityCompositionInputs,
    )
    from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
        _PreparationFailureCleanup,
    )
    from loushang.harness.session.plugin_lifecycle._session_lease import (
        _PluginSessionLease,
    )
    from loushang.harness.session.tool_owner_binding import (
        SessionCapabilityToolPack,
        _ReservedToolPackOwner,
    )


_CapabilityAssemblyT = TypeVar("_CapabilityAssemblyT")
_WorkspaceRequestT = TypeVar("_WorkspaceRequestT", bound="_WorkspaceApprovalRequest")
_PlanParentsT = TypeVar("_PlanParentsT", bound="_PluginResumeParentMethods")
_PreparationT = TypeVar("_PreparationT", bound="_PreparedCapabilityComposition[Any]")
_StoreApprovalRequestT = TypeVar(
    "_StoreApprovalRequestT", bound="_WorkspaceApprovalRequest", covariant=True
)


class _StoreApprovalRequest(Protocol[_StoreApprovalRequestT]):
    def __call__(
        self,
        *,
        clock: Callable[[], int],
        plugin_ids: frozenset[str],
        product_policy_revision: str,
        source_trust_policy_revision: str,
    ) -> _StoreApprovalRequestT: ...


class _SelectedPluginConfiguration(Protocol):
    def to_dict(self) -> Mapping[str, object]: ...


class _SessionToolPacks(Mapping[str, "SessionCapabilityToolPack[_ReservedToolPackOwner]"]):
    """Preserve declaration order without importing unselected owners."""

    def __init__(self, specs: tuple[_WorkspaceCapabilitySpec, ...]) -> None:
        self._specs = {spec.plugin_id: spec for spec in specs}

    def __iter__(self) -> Iterator[str]:
        return iter(self._specs)

    def __len__(self) -> int:
        return len(self._specs)

    def __getitem__(self, key: str) -> SessionCapabilityToolPack[_ReservedToolPackOwner]:
        return self._specs[key].tool_pack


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
        return tuple(
            (spec.plugin_id, spec.capability.capability_id) for spec in self.specs
        )

    @property
    def session_tool_packs(
        self,
    ) -> Mapping[str, SessionCapabilityToolPack[_ReservedToolPackOwner]]:
        return _SessionToolPacks(self.specs)

    def tool_specs(
        self, selected: frozenset[str],
    ) -> Iterable[tuple[str, str, str, Callable[..., _ReservedToolPackOwner]]]:
        return (
            (
                spec.plugin_id,
                spec.tool_contribution_id,
                spec.capability.capability_id,
                spec.tool_pack.owner_type,
            )
            for spec in self.specs if spec.plugin_id in selected
        )

    def resolve_definitions(
        self,
        seed: ProductPluginPlanSeed,
        *,
        host: type[PluginDeclarationHost],
        approval_owner: PluginDefinitionApprovalIssuer,
        scope_id: str,
        state_root: Path,
        clock: Callable[[], int],
        resume_parents: _PluginResumeParentMethods | None,
        initial_recovery: tuple[PluginApprovalAuthorizationV1, frozenset[str]] | None,
    ) -> PluginSelection:
        """Resolve the workspace declarations against the selected approval journal."""
        return host.resolve_for_product(
            seed.packages,
            bindings=seed.bindings,
            plan=seed.plan,
            journal_path=state_root / self.definition_journal,
            scope_kind="workspace",
            scope_id=scope_id,
            clock=clock,
            required_writer_capabilities=(
                frozenset({"harness.plugin-execution.resume-context/v1"})
                if resume_parents is not None
                else frozenset()
            ),
            approval_owner=lambda: approval_owner,
            distribution_evidence_resolver=self.distribution_evidence,
            resume_parent_context=lambda: (
                resume_parents.definition if resume_parents is not None else None
            ),
            approval_label=self.definition_label,
            error_code_prefix=self.error_prefix,
            error_factory=self.error_factory,
            windows_initial_approval_recovery=initial_recovery,
        )

    def approve_inputs(
        self,
        selection: PluginSelection,
        plugin_assembly: ProductPluginCompositionAssembly,
        *,
        request: _WorkspaceApprovalRequest,
        provider_authorities: Mapping[str, CapabilityProviderOwnerAuthority],
        scope_id: str,
        state_root: Path,
        host_boot_id: str,
        clock: Callable[[], int],
        resume_parents: _PluginResumeParentMethods | None = None,
    ) -> tuple[CapabilityComponentHost, SessionCapabilityCompositionInputs]:
        return plugin_assembly.approve_and_bind_session_inputs(
            selection,
            provider_authorities=provider_authorities,
            journal_path=state_root / self.activation_journal,
            scope_id=scope_id,
            host_boot_id=host_boot_id,
            clock=clock,
            expected_product_id=self.product_id,
            product_label=self.product_label,
            approval_owner=lambda: request.approval_owner,
            error_code_prefix=self.error_prefix,
            error_factory=self.error_factory,
            distribution_evidence_resolver=self.distribution_evidence,
            resume_parents=resume_parents,
        )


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
        [_WorkspaceApprovalIssuer],
        tuple[PluginApprovalAuthorizationV1, frozenset[str]] | None,
    ]
    catalog_policy: CatalogContributionOwnerPolicy
    reject_catalog: Callable[[Sequence[str]], Exception]
    authority_source_trust_class: str
    tool_owner_policy_revision: str
    read_clock: Callable[[Callable[[], int]], int]
    preparation: Callable[..., _PreparationT]
    allowed_authority_ceiling: tuple[str, ...]

    def select_specs(
        self, plugin_ids: Iterable[str]
    ) -> tuple[_WorkspaceCapabilitySpec, ...]:
        """Select the same declared Plugin order for managed and Store startup."""
        selected = frozenset(plugin_ids)
        unknown = selected.difference(spec.plugin_id for spec in self.specs)
        if unknown:
            raise ValueError(
                f"Unknown {self.product_label} Capability Plugin ids: "
                + ", ".join(sorted(unknown))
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
        self,
        error: Exception,
        *,
        error_type: type[RuntimeError],
        cleanup_custodian: type[_PreparationFailureCleanup],
    ) -> bool:
        return (
            isinstance(error, error_type)
            and getattr(error, "code", None) == self._management_disabled_code
            and cleanup_custodian.retained_on(error) is None
        )

    def provider_authorities(
        self,
        plugin_ids: frozenset[str],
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

    def provider_definitions(
        self, selected_ids: frozenset[str]
    ) -> Iterable[CapabilityDefinition]:
        return (
            spec.capability
            for spec in self.select_specs(
                selected_ids.intersection(spec.plugin_id for spec in self.specs)
            )
        )

    def make_tool_authority(
        self, plugin_ids: frozenset[str]
    ) -> OwnerContributionAuthority:
        return OwnerContributionAuthority.for_direct_session(
            owner_id=self.tool_owner_id,
            contribution_kind="tool_pack",
            product_id=self.product_id,
            policy_revision=self.tool_owner_policy_revision,
            trust_classes=(self.authority_source_trust_class,),
            collection_ids=tuple(
                sorted(spec.tool_catalog_id for spec in self.select_specs(plugin_ids))
            ),
        )

    def finalize_selection(
        self,
        seed: ProductPluginPlanSeed,
        *,
        request: _WorkspaceRequestT,
        scope_id: str,
        state_root: Path,
        clock: Callable[[], int],
        resume_parents: _PlanParentsT | None = None,
    ) -> PluginSelection:
        if resume_parents is not None:
            if type(resume_parents) is not self.resume_parent_type:
                raise TypeError(self.invalid_resume_parents)
            resume_parents.require_open(
                session_id=seed.plan.context.scope_id.removeprefix("session:"),
                state_root=state_root,
                clock=clock,
            )
        issuer = request.approval_owner
        recovery = (
            self.initial_approval_recovery(issuer) if resume_parents is None else None
        )
        return self.resolve_definitions(
            seed,
            host=self.declaration_host(),
            approval_owner=issuer,
            scope_id=scope_id,
            state_root=state_root,
            clock=clock,
            resume_parents=resume_parents,
            initial_recovery=recovery,
        )

    def bind_approval_request(
        self,
        request: _WorkspaceRequestT,
        seed: ProductPluginPlanSeed,
    ) -> _WorkspaceRequestT:
        bind_instances = getattr(
            request.approval_owner, "bind_selected_instances", None
        )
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
        fenced_owner_manifests: tuple[PackageProductSelectedPluginManifestV1, ...]
        | None = None,
    ) -> _PreparationT:
        """Deliver a prepared workspace from the approved plan and its exact owners."""
        request = self.bind_approval_request(request, seed)
        scope_id = seed.plan.context.scope_id
        selection = self.finalize_selection(
            seed,
            request=request,
            scope_id=scope_id,
            state_root=state_root,
            clock=clock,
            resume_parents=resume_parents,
        )
        product, authorities = prepare_selected_agent_capabilities(
            seed,
            selection,
            catalog_policy=self.catalog_policy,
            reject_catalog=self.reject_catalog,
            product_label=self.product_label,
            provider_authorities=lambda: self.provider_authorities(plugin_ids),
            provider_definitions=self.provider_definitions,
            evaluated_at=lambda: self.read_clock(clock),
            fenced_owner_manifests=fenced_owner_manifests,
        )
        return self.preparation(
            request=request,
            runtime=runtime,
            selection=selection,
            product=product,
            provider_owner_authorities=authorities,
            tool_owner_authority=tool_authority,
            scope_id=scope_id,
            state_root=state_root,
            resume_parents=resume_parents,
        )

    def _configured_capability_ids(
        self,
        configurations: Mapping[str, _SelectedPluginConfiguration],
        *,
        published: bool,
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
        unknown = plugin_ids.difference(spec.plugin_id for spec in self.specs)
        if published and (not plugin_ids or unknown):
            raise ValueError(invalid)
        selected = self.select_specs(plugin_ids)
        if any(
            not isinstance(configurations[spec.plugin_id], spec.configuration_type)
            for spec in selected
        ):
            raise TypeError(f"{label} configuration type is invalid")
        return tuple(spec.plugin_id for spec in selected)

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
        optional_revisions: _OptionalRevisions | None = None,
        management_state_cleanup: Callable[[], None] | None,
        state_cleanup: Callable[[], None] | None,
        private_state_cleanup: Callable[[], None] | None,
    ) -> _PreparationT:
        """Admit the published group before taking its lease and cleanup custody."""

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
                raise ValueError(
                    f"{self.product_label} base and Capability Plugin scopes do not match"
                )
            if base.package.revision_handle.closed:
                raise RuntimeError(
                    f"{self.product_label} base Plugin revision is unavailable"
                )
        if plan_seed is not None:
            if not isinstance(plan_seed, ProductPluginPlanSeed):
                raise TypeError(
                    f"{self.product_label} Capability Product plan seed is invalid"
                )
            if (
                base is not None
                and self.base_plugin_id not in plan_seed.plan.selected_plugin_ids
            ):
                raise ValueError(
                    f"{self.product_label} Capability Product seed omits {self.base_plugin_id}"
                )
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
            from loushang.harness.plugin_management.assembly import (
                _resolve_managed_plugin_runtimes,
            )

            return _resolve_managed_plugin_runtimes(
                configurations,
                self.select_specs(configurations),
                session_id=session_id,
                package_materializer=materializer,
                lifecycle=lifecycle,
                session_owner_id=session_owner_id,
                legacy_disabled_plugin_ids=legacy_disabled_plugin_ids,
                owner_contributions=lambda spec: (
                    (
                        f"capability.{spec.capability.capability_id}",
                        (spec.provider_contribution_id,),
                    ),
                    (
                        f"tools.{spec.capability.capability_id}",
                        (spec.tool_contribution_id,),
                    ),
                ),
                errors=self.managed_errors,
                optional_revisions=optional_revisions if base is not None else None,
                attach_failure=cleanup_custodian.retain_acquired,
            )

        return cleanup_custodian.prepare_managed_group(
            root,
            resolve=resolve,
            compile_selected=partial(
                self.prepare_published,
                request=request,
                scope_id=scope_id,
                state_root=root,
                clock=clock,
                policy_revision=self.default_policy_revision,
                source_trust_class=self.authority_source_trust_class,
                source_trust_policy_revision=source_trust_policy_revision,
                read_base=lambda: (
                    plan_seed or (base.plan_seed if base is not None else None)
                ),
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
            runtime,
            product_id=self.product_id,
            scope_id=scope_id,
            policy_revision=policy_revision,
            configured_plugin_ids=selected,
            management_leases=leases,
            source_trust_class=source_trust_class,
            source_trust_policy_revision=source_trust_policy_revision,
            configure_capability=lambda plugin_id: selected[plugin_id].to_dict(),
            allowed_authority_ceiling=self.allowed_authority_ceiling,
            tool_authority=authority,
            base=base,
        )
        return self.prepare_plan(
            request,
            seed,
            runtime=runtime,
            plugin_ids=frozenset(selected),
            tool_authority=authority,
            state_root=state_root,
            clock=clock,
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
                revisions.open_composition,
                product_runtime,
                ordered_ids,
                include_base=base_compilation is not None,
                external_ids=external_ids,
            ),
            plugin_ids=ordered_ids if base_compilation is None else None,
            label=f"{self.product_label} Product Capability",
        ) as (runtime, selected):
            seed, trust_revision, by_id, authority, plugin_ids = (
                ProductPluginPlanSeed.compile_selected_capability_plan(
                    runtime,
                    selected,
                    scope_id=f"session:{session_id.strip()}",
                    base=base_compilation._data_base_selection()
                    if base_compilation is not None
                    else None,
                    base_resource_admissions=(
                        base_compilation.product_composition.resource_admissions
                        if base_compilation is not None
                        else ()
                    ),
                    product_id=self.product_id,
                    product_label=self.product_label,
                    policy_revision=policy_revision,
                    configured_plugin_ids=configurations,
                    configure_capability=lambda plugin_id: configurations[
                        plugin_id
                    ].to_dict(),
                    allowed_authority_ceiling=self.allowed_authority_ceiling,
                    make_tool_authority=self.make_tool_authority,
                    base_plugin_id=self.base_plugin_id,
                    resource_policy=resource_policy,
                    missing_trust=missing_trust,
                )
            )
            request = approval_request(
                clock=clock,
                plugin_ids=plugin_ids,
                product_policy_revision=seed.plan.context.policy_revision,
                source_trust_policy_revision=trust_revision,
            )
            base = by_id[self.base_plugin_id] if base_compilation is not None else None
            external = (
                tuple(by_id[item] for item in external_ids) if base is not None else ()
            )
            prepared = self.prepare_plan(
                request,
                seed,
                runtime=runtime,
                plugin_ids=plugin_ids,
                tool_authority=authority,
                state_root=prepared_state_root,
                clock=clock,
                resume_parents=resume_parents,
                fenced_owner_manifests=() if base is None else (base, *external),
            )
            prepared.selection_recheck = selected_runtime_recheck(runtime)
            if base_compilation is None:
                return None, prepared
            assert base is not None
            product = prepared.product
            combined_base = _complete_product_base_compilation(
                base_compilation,
                base,
                external,
                plan=prepared.selection.plan,
                compilation=product.product_composition,
                owners=product.request.contribution_request.owner_bindings,
                capture_bodies=resource_policy.capture_bodies,
                read_capabilities=lambda: tuple(
                    by_id[plugin_id] for plugin_id in sorted(plugin_ids)
                ),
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
    fenced_owner_manifests: tuple[PackageProductSelectedPluginManifestV1, ...]
    | None = None,
) -> tuple[
    ProductPluginCompositionPreparation, Mapping[str, CapabilityProviderOwnerAuthority]
]:
    """Join an approved selection to Catalog owners and declared primary Providers."""
    # An empty tuple is a fenced selection without pinned base or data owners.
    authorities = provider_authorities() if fenced_owner_manifests is not None else None
    selected_seed = _complete_catalog_plugin_selection_seed(
        seed,
        selection=selection,
        owner_policy=catalog_policy,
        reject=reject_catalog,
        product_label=product_label,
    )
    if authorities is None:
        authorities = provider_authorities()
    owner_candidates = (
        project_product_owner_candidates(
            selection,
            selected_manifests=fenced_owner_manifests,
            selection_changed=f"{product_label} Product base owner changed Store selection",
        )
        if fenced_owner_manifests
        else None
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
    return prepare_product_plugin_composition(
        request, evaluated_at=evaluated_at()
    ), authorities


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


_WorkspaceBindingResultT = TypeVar("_WorkspaceBindingResultT")


class _WorkspaceApprovalRequest(Protocol):
    @property
    def approval_owner(self) -> _WorkspaceApprovalIssuer: ...


if TYPE_CHECKING:

    class _WorkspaceApprovalIssuer(
        PluginDefinitionApprovalIssuer, CapabilityActivationApprovalIssuer, Protocol
    ):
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


_PublishedT = TypeVar("_PublishedT", bound=_PublishedCapabilityComposition)


@dataclass(init=False)
class _PreparedCapabilityComposition(
    _PreparedCompositionCleanup, Generic[_PublishedT]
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
    management_state_cleanup: Callable[[], None] | None = field(
        default=None, repr=False, compare=False
    )
    state_cleanup: Callable[[], None] | None = field(
        default=None, repr=False, compare=False
    )
    private_state_cleanup: Callable[[], None] | None = field(
        default=None, repr=False, compare=False
    )
    selection_recheck: Callable[[], None] | None = field(
        default=None, repr=False, compare=False
    )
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
    ) -> _PublishedT:
        return self._bind_workspace_provider(
            workspace_binding,
            host_boot_id=host_boot_id,
            tool_modes=tool_modes,
            clock=clock,
            complete=lambda assembly: assembly,
        )

    @property
    def _workspace_policy(self) -> CapabilityWorkspacePolicy[_PublishedT]:
        raise NotImplementedError

    def _assemble_workspace(
        self,
        plugin_assembly: ProductPluginCompositionAssembly,
        *,
        host_boot_id: str,
        tool_modes: Mapping[str, CapabilityMountMode],
        clock: Callable[[], int],
    ) -> _PublishedT:
        """Approve Providers, bind Tool owners, and hand off this preparation's cleanup."""
        policy = self._workspace_policy
        component_host, session_inputs = policy.approve_inputs(
            self.selection,
            plugin_assembly,
            request=self.request,
            provider_authorities=self.provider_owner_authorities,
            scope_id=self.scope_id,
            state_root=self.state_root,
            host_boot_id=host_boot_id,
            clock=clock,
            resume_parents=self.resume_parents,
        )
        tool_owners = plugin_assembly.bind_tool_pack_owners(
            self.selection,
            policy.tool_specs(frozenset(self.selection.plan.selected_plugin_ids)),
            authority=self.tool_owner_authority,
            owner_id=policy.tool_owner_id,
            product_id=policy.product_id,
            scope_id=self.scope_id,
            clock=clock,
            tool_modes=tool_modes,
            label=policy.tool_label,
        )
        return policy.assembly_type(
            runtime=self.runtime,
            selection=self.selection,
            plugin_assembly=plugin_assembly,
            component_host=component_host,
            session_inputs=session_inputs,
            tool_owners=tool_owners,
            provider_owner_authorities=self.provider_owner_authorities,
            tool_owner_authority=self.tool_owner_authority,
            scope_id=self.scope_id,
            state_root=self.state_root,
            management_leases=self.management_leases,
            management_state_cleanup=self.management_state_cleanup,
            state_cleanup=self.state_cleanup,
            private_state_cleanup=self.private_state_cleanup,
        )

    def _bind_workspace_provider(
        self,
        workspace_binding: CapabilityBundleProviderBinding,
        *,
        host_boot_id: str,
        tool_modes: Mapping[str, CapabilityMountMode],
        clock: Callable[[], int],
        complete: Callable[[_PublishedT], _WorkspaceBindingResultT],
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
            result = complete(
                self._assemble_workspace(
                    assembly,
                    host_boot_id=host_boot_id,
                    tool_modes=tool_modes,
                    clock=clock,
                )
            )
        except BaseException as error:
            run_cleanup_steps(
                error,
                ((f"{self._cleanup_label} Plugin preparation cleanup", self.close),),
            )
            raise
        setattr(self, "_transferred", True)
        return result
