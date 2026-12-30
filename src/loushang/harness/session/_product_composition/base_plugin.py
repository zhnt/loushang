"""Base-plugin preparation, Store compilation, and contribution binding."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Collection
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Generic, Self, TypeVar

from loushang.foundation.host_environment import HostEnvironment
from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionAuthority,
    OwnerContributionKind,
)
from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleProviderBinding,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PackageProductSelectedPluginManifestV1,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resource_catalog.product_snapshot_source import (
    ProductSelectedResourceInput,
    project_base_resource_inputs,
    read_captured_resource_body,
    validate_base_resource_selection,
)
from loushang.harness.resources.packages.roots import SelectedPluginPackageInput
from loushang.harness.resources.plugins.authority import PluginRuntimeResolution
from loushang.harness.resources.plugins.declarations import (
    PluginContributionReservation,
)
from loushang.harness.resources.plugins.selection import (
    PluginInstanceRevisionRef,
    PluginSelectionPlanV2,
    PluginSourceTrustSnapshotV1,
    build_product_data_selection_plan,
)
from loushang.harness.resources.plugins.types import (
    PluginSourceBinding,
    PublishedPluginPackage,
)
from loushang.harness.session._product_composition._constants import (
    _BasePluginStartupOptions,
)
from loushang.harness.session._product_composition.contributions import (
    ProductContributionOwnerBinding,
    ProductPluginSelectionSeed,
    prepare_compiled_registration_packs,
)
from loushang.harness.session._product_composition.data import (
    ProductDataBaseSelection,
    ProductDataResourcePolicy,
    SelectedProductDataCandidatePreparer,
    _CaptureResourceBodies,
    assemble_agent_data_composition,
    selected_data_declarations,
)
from loushang.harness.session._product_composition.plan_seed import (
    ProductPluginPlanSeed,
)
from loushang.harness.session._product_composition.providers import (
    BoundBasePluginSession,
    ProductPluginCompositionAssembly,
    ProductPluginCompositionAssemblyRequest,
    ProductPluginCompositionPreparation,
    prepare_product_plugin_composition,
)
from loushang.harness.session.composition_evidence import _CompositionSetPlanRecord
from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
    _PreparedCompositionCleanup,
)
from loushang.harness.tools.workspace.factory import ToolsOptions, WorkspaceToolProfile
from loushang.harness.tools.workspace.selection import platform_tool_profile

if TYPE_CHECKING:
    from loushang.harness.capabilities.consumer_requirements import (
        ProductCompositionCompilation,
    )
    from loushang.harness.package_product.product_local_wheel_runtime import (
        PackageProductSelectedPluginManifestV1,
    )
    from loushang.harness.plugin_management.assembly import (
        _ManagedPluginErrors,
        _ManagedPluginLifecycle,
    )
    from loushang.harness.plugin_management.records import PluginInstallationKeyV1
    from loushang.harness.resource_catalog.product_snapshot_source import (
        CapturedProductResourceBody,
    )
    from loushang.harness.resources.packages.materializer import PackageMaterializer
    from loushang.harness.session._product_composition._constants import (
        _BaseSessionLease,
    )
    from loushang.harness.session.bootstrap_utils import _BasePluginStartupProfile
    from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
        _CleanupFlags,
        _PreparedCompositionCleanup,
    )


_BaseChangeT = TypeVar("_BaseChangeT")
_BodyT = TypeVar("_BodyT")
_PreparedBaseT = TypeVar("_PreparedBaseT", bound="_PreparedBasePluginComposition[Any]")
_BoundBaseSessionT = TypeVar("_BoundBaseSessionT", bound="BoundBasePluginSession")
_ToolPackOwnerT = TypeVar("_ToolPackOwnerT")
_CommandPackOwnerT = TypeVar("_CommandPackOwnerT")
_RegistrationOwnersT = TypeVar("_RegistrationOwnersT")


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
        *,
        allow_base_tools: bool,
        profile: _BasePluginStartupProfile | None,
    ) -> _BasePluginStartupOptions:
        """Use the same base contribution selection for managed and fenced startup."""
        return _BasePluginStartupOptions(
            include_tool_contribution=allow_base_tools
            and (profile is None or profile.include_base_tool_contribution),
            include_tool_claim_prompt=allow_base_tools
            and (profile is None or profile.include_base_tool_claim_prompt),
            include_skill_contribution=profile is None
            or profile.include_base_skill_contribution,
            include_command_contribution=profile is None
            or profile.include_base_command_contribution,
        )

    def owner_contributions(
        self, os_family: str
    ) -> tuple[tuple[str, tuple[str, ...]], ...]:
        tool = self._windows_tool if os_family == "windows" else self._tool
        return tuple(
            (owner_id, (contribution_id,))
            for (owner_id, contribution_id), include in (
                (self._command, self.commands),
                (self._tool_claim, self.tool_claim_prompt),
                (self._skill, self.skills),
                (tool, self.tools),
            )
            if include
        )

    def tool_names(self, environment: HostEnvironment) -> tuple[str, ...] | None:
        if not self.tools:
            return None
        return tuple(
            sorted(
                platform_tool_profile(
                    self._tool_profile, environment
                ).builtin_tool_names
            )
        )

    def policy_revision(self, base: str) -> str:
        if all((self.tools, self.tool_claim_prompt, self.skills, self.commands)):
            return base
        return (
            f"{base}:contributions="
            f"t{int(self.tools)}p{int(self.tool_claim_prompt)}"
            f"s{int(self.skills)}c{int(self.commands)}"
        )


@dataclass
class _PreparedBasePluginComposition(
    _PreparedCompositionCleanup, Generic[_BaseChangeT]
):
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
        cls,
        runtime: PluginRuntimeResolution,
        *,
        policy: ProductBasePluginPolicy,
        session_id: str,
        host_environment: HostEnvironment,
        revision: PluginInstanceRevisionRef,
        selected: BasePluginContributionSelection,
        composition: _CompositionSetPlanRecord,
        management_lease: _BaseSessionLease[_BaseChangeT],
        state_cleanup: Callable[[], None] | None,
    ) -> Self:
        """Pin the exact compiled package, binding and cleanup owners together."""
        scope_id = f"session:{session_id}"
        seed, tool_id, tools = policy.compile_published(
            runtime,
            scope_id=scope_id,
            revision=revision,
            select_owners=lambda: selected.owner_contributions(
                host_environment.os_family
            ),
            select_tools=lambda: selected.tool_names(host_environment),
            policy_revision=lambda: policy.legacy_revision(composition),
            specialize_revision=selected.policy_revision,
        )
        if selected._session_local_registrations:
            management_lease._bind_local_registrations(
                selected.owner_contributions(host_environment.os_family)
            )
        return cls(
            runtime=runtime,
            package=seed.packages[0],
            binding=seed.bindings[0],
            plan_seed=seed,
            scope_id=scope_id,
            composition_set_fingerprint=composition.fingerprint,
            host_environment=host_environment,
            tool_contribution_id=tool_id,
            tool_names=tools,
            management_lease=management_lease,
            state_cleanup=state_cleanup,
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
        plan = policy.require_composition(
            composition_set, f"{label} assembly requires a composition set"
        )
        if not isinstance(package_materializer, policy.legacy_materializer_type):
            raise TypeError(f"{label} assembly requires a materializer")
        if not isinstance(lifecycle, lifecycle_type):
            raise TypeError(f"{label} assembly requires a lifecycle")
        if state_cleanup is not None and not callable(state_cleanup):
            raise TypeError(f"{label} state cleanup must be callable")
        if not isinstance(legacy_disabled, bool):
            raise TypeError(f"{label} legacy selection must be boolean")
        selected = contribution_type(
            include_tool_contribution,
            include_tool_claim_prompt,
            include_skill_contribution,
            include_command_contribution,
        )
        policy.require_boolean_flags(
            ("Skill selection", selected.skills),
            ("Command selection", selected.commands),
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
                ()
                if selected._session_local_registrations
                else selected.owner_contributions(
                    environment.os_family if selected.tools else ""
                )
            ),
            finish=lambda runtime, revision, lease: cls.from_published(
                runtime,
                policy=policy,
                session_id=normalized,
                host_environment=environment,
                revision=revision,
                selected=selected,
                composition=plan,
                management_lease=lease,
                state_cleanup=state_cleanup,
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
            raise ValueError(
                f"{product_label} base Session selection omits {plugin_id}"
            )
        return prepare_product_plugin_composition(
            ProductPluginCompositionAssemblyRequest.for_agent_session(
                selection_seed
            ),
            evaluated_at=evaluated_at,
        )

    def resource_plan_seed(self) -> ProductPluginPlanSeed | None:
        """Use the pinned package again when refreshing its Resource Catalog."""
        return self.plan_seed.select_resources(
            self.package, plugin_id=self.package.manifest.name
        )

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
            raise TypeError(
                f"{policy.product_label} base Session preparation requires base assembly"
            )
        return cls(
            base=assembly,
            product=assembly.prepare_agent_session_composition(
                selection_seed,
                evaluated_at=evaluated_at,
                plugin_id=policy.plugin_id,
                product_label=policy.product_label,
            ),
        )

    @property
    def product_composition(self) -> ProductCompositionCompilation:
        return self.product.product_composition

    def bind_workspace(
        self,
        workspace_binding: CapabilityBundleProviderBinding,
    ) -> _BoundBaseSessionT:
        plugin_assembly, session_inputs = self.product.bind_workspace_session(
            workspace_binding,
            label=self._workspace_label,
        )
        return self._bound_type(
            plugin_assembly=plugin_assembly, session_inputs=session_inputs
        )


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

    def require_composition(
        self, value: object, message: str
    ) -> _CompositionSetPlanRecord:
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
                raise TypeError(
                    f"{self.product_label} base {name} flag must be a boolean"
                )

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

        label = f"{self.product_label} base"
        if not isinstance(selected, PackageProductSelectedPluginManifestV1):
            raise TypeError(f"{label} requires Product-selected Plugin evidence")
        plan = self.require_composition(
            composition_set, f"{label} requires a composition-set plan"
        )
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
            include_tool_contribution,
            include_tool_claim_prompt,
            include_skill_contribution,
            include_command_contribution,
        )
        return self.compile_plan(
            reservations,
            source_trust,
            selected.snapshot.instance_revision_ref,
            scope_id=scope_id,
            selected_owners=contributions.owner_contributions(
                host_environment.os_family
            ),
            select_tools=lambda: contributions.tool_names(host_environment),
            policy_revision=lambda: contributions.policy_revision(base_revision),
            incomplete=incomplete,
        )

    def bind_owners(
        self, owner_ids: Collection[str]
    ) -> tuple[ProductContributionOwnerBinding, ...]:
        return tuple(
            ProductContributionOwnerBinding(
                authority=OwnerContributionAuthority.for_direct_session(
                    owner_id=owner,
                    contribution_kind=kind,
                    product_id=self.product_id,
                    policy_revision=self.owner_revision(owner),
                    trust_classes=(self.trust_class,),
                    collection_ids=(collection,),
                ),
                admission_ttl_seconds=self.admission_ttl_seconds,
            )
            for owner, kind, collection in self.owner_specs
            if owner in owner_ids
        )

    def bind_registration_packs(
        self,
        base: _PreparedBasePluginComposition[Any] | StoreBaseSessionCompilation[Any],
        *,
        published: ProductPluginCompositionAssembly | None = None,
        clock: Callable[[], int],
        tool_options: ToolsOptions,
        command_key: tuple[str, OwnerContributionKind, str],
        label: str,
        tool_factory: Callable[..., _ToolPackOwnerT],
        command_factory: Callable[..., _CommandPackOwnerT],
        make_owners: Callable[
            [_ToolPackOwnerT | None, _CommandPackOwnerT | None], _RegistrationOwnersT
        ],
    ) -> _RegistrationOwnersT:
        """Build both registration owners against the same verified admission gate."""
        if isinstance(base, StoreBaseSessionCompilation):
            plan = base.plan
            product_composition = base.product_composition
            owner_bindings = base.owner_bindings
            scope_id = plan.context.scope_id
        else:
            if published is None:
                raise TypeError(
                    "Prepared base registration requires a published Product composition"
                )
            plan = base.plan_seed.plan
            product_composition = published.product_composition
            owner_bindings = published.contribution_request.owner_bindings
            scope_id = base.scope_id
        tool_contribution_id = base.tool_contribution_id
        tool, command, gate = prepare_compiled_registration_packs(
            plan,
            product_composition,
            owner_bindings=owner_bindings,
            scope_id=scope_id,
            clock=clock,
            tool_options=tool_options,
            plugin_id=self.plugin_id,
            label=label,
            tool_key=(self.tool_owner_id, "tool_pack", tool_contribution_id)
            if tool_contribution_id is not None
            else None,
            command_key=command_key,
        )
        return make_owners(
            tool_factory(
                admission=tool,
                authority_gate=gate,
                options=tool_options,
                scope_id=scope_id,
            )
            if tool is not None
            else None,
            command_factory(admission=command, authority_gate=gate, scope_id=scope_id)
            if command is not None
            else None,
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
        selected_ids = {
            (self.plugin_id, item) for ids in owners.values() for item in ids
        }
        tools = select_tools()
        plan = build_product_data_selection_plan(
            ((self.plugin_id, item) for item in contributions),
            product_id=self.product_id,
            scope_id=scope_id,
            policy_revision=policy_revision(),
            plugin_ids=(self.plugin_id,),
            instance_refs=(revision,),
            source_trust=(trust,),
            selected_ids=selected_ids,
            incomplete=incomplete,
        )
        return (
            plan,
            owners[self.tool_owner_id][0] if tools is not None else None,
            tools or (),
        )

    def compile_store_resources(
        self,
        selected: PackageProductSelectedPluginManifestV1,
        plan: PluginSelectionPlanV2,
        *,
        evaluated_at: int,
        prepare_candidate: SelectedProductDataCandidatePreparer,
        incomplete: Callable[[], Exception],
        capture_bodies: _CaptureResourceBodies[_BodyT],
    ) -> tuple[
        ProductCompositionCompilation,
        tuple[ProductContributionOwnerBinding, ...],
        tuple[_BodyT, ...],
    ]:
        """Recheck Store declarations, bind their owners and capture only admitted bodies."""
        compilation, owners = assemble_agent_data_composition(
            plan,
            selected_data_declarations(selected),
            prepare=prepare_candidate,
            bind_owners=lambda candidates: self.bind_owners(
                {item.owner_id for item in candidates}
            ),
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
                self.plugin_id,
                binding,
                trust_class=self.trust_class,
                policy_revision=self.trust_revision,
            ),
            revision,
            scope_id=scope_id,
            selected_owners=owners,
            select_tools=select_tools,
            # Capture the base revision after trust admission and before Tool discovery.
            policy_revision=(
                partial(specialize_revision, policy_revision())
                if specialize_revision is not None
                else policy_revision
            ),
        )
        seed = ProductPluginPlanSeed.from_package_bindings(
            plan,
            ((package, binding),),
            owner_bindings=self.bind_owners({owner for owner, _ in owners}),
        )
        return seed, tool_id, tools


_CapturedBodyT = TypeVar("_CapturedBodyT", bound="CapturedProductResourceBody")


@dataclass(frozen=True, repr=False, eq=False)
class StoreBaseSessionCompilation(ABC, Generic[_CapturedBodyT]):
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
    resource_bodies: tuple[_CapturedBodyT, ...] = field(repr=False)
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
            self.plan,
            self.selected_manifest,
            self.owner_bindings,
            self._base_resource_trust_classes,
        )

    @classmethod
    def from_selected_store(
        cls,
        selected: PackageProductSelectedPluginManifestV1,
        composition_set: object,
        *,
        installation_key: PluginInstallationKeyV1,
        session_id: str,
        host_environment: HostEnvironment,
        evaluated_at: int,
        include_tool_contribution: bool = True,
        include_tool_claim_prompt: bool = True,
        include_skill_contribution: bool = True,
        include_command_contribution: bool = True,
        policy: ProductBasePluginPolicy,
        prepare_plan: Callable[
            ..., tuple[PluginSelectionPlanV2, str | None, tuple[str, ...]]
        ],
        resources: ProductDataResourcePolicy[_CapturedBodyT],
        incomplete: Callable[[], Exception],
    ) -> Self:
        """Keep the admitted plan and its captured resources in one Store compilation."""
        plan, tool_contribution_id, tool_names = prepare_plan(
            selected,
            composition_set,
            installation_key=installation_key,
            session_id=session_id,
            host_environment=host_environment,
            include_tool_contribution=include_tool_contribution,
            include_tool_claim_prompt=include_tool_claim_prompt,
            include_skill_contribution=include_skill_contribution,
            include_command_contribution=include_command_contribution,
        )
        composition, owners, bodies = policy.compile_store_resources(
            selected,
            plan,
            evaluated_at=evaluated_at,
            prepare_candidate=resources.prepare_candidate,
            incomplete=incomplete,
            capture_bodies=resources.capture_bodies,
        )
        return cls(
            plan=plan,
            product_composition=composition,
            owner_bindings=owners,
            host_environment=host_environment,
            selected_manifest=selected,
            tool_contribution_id=tool_contribution_id,
            tool_names=tool_names,
            resource_bodies=bodies,
        )

    def __post_init__(self) -> None:
        validate_base_resource_selection(
            self,
            (binding.authority for binding in self.owner_bindings),
            self.resource_bodies,
            base_plugin_id=self._base_resource_plugin_id,
            changed_authority=self._base_resource_changed_authority,
        )

    @staticmethod
    @abstractmethod
    def _resource_body_unavailable() -> Exception:
        """Return the Product-specific error for an absent or oversized admission."""

    def read_resource_body(
        self, admission_fingerprint: str, *, max_bytes: int
    ) -> bytes:
        """Read only one admitted body from the immutable Product root capture."""
        return read_captured_resource_body(
            self.resource_bodies,
            admission_fingerprint,
            max_bytes=max_bytes,
            maximum_bytes=self._maximum_resource_read_bytes,
            unavailable=self._resource_body_unavailable,
        )

    def product_resource_inputs(self) -> tuple[ProductSelectedResourceInput, ...]:
        """Pair captured bytes with their exact Product owner admissions."""
        return project_base_resource_inputs(self, self.resource_bodies)
