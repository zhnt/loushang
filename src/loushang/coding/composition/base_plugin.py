"""Private Product assembly for the data-only ``coding.base`` Plugin."""

from __future__ import annotations

from collections.abc import Callable
from collections.abc import Set as Set
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from loushang.coding.composition.base_owners import (
    CodingBaseCommandOwner,
    CodingBaseToolOwner,
)
from loushang.coding.composition.plan import CODING_PRODUCT_ID
from loushang.coding.composition.sets import CodingCompositionSetPlan
from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycle,
    CodingPluginManagementChange,
    CodingPluginSessionLease,
)
from loushang.coding.resources.runtime import CodingPackageMaterializer
from loushang.coding.resources.tool_pack import coding_workspace_tool_profile
from loushang.harness.capabilities.consumer_requirements import (
    ProductCompositionCompilation as ProductCompositionCompilation,
)
from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionAuthority as OwnerContributionAuthority,
)
from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionKind,
)
from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleProviderBinding,
)
from loushang.harness.environment import HostEnvironment, LocalHostEnvironmentProbe
from loushang.harness.plugin_management.assembly import (
    _ManagedPluginErrors,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resources.packages.roots import (
    SelectedPluginPackageInput as SelectedPluginPackageInput,
)
from loushang.harness.resources.plugins.declarations import (
    PluginContributionReservation as PluginContributionReservation,
)
from loushang.harness.resources.plugins.selection import (
    PluginSelectionPlanV2,
)
from loushang.harness.resources.plugins.selection import (
    PluginSourceTrustSnapshotV1 as PluginSourceTrustSnapshotV1,
)
from loushang.harness.resources.plugins.selection import (
    build_product_data_selection_plan as build_product_data_selection_plan,
)
from loushang.harness.resources.plugins.types import (
    PluginSourceBinding as PluginSourceBinding,
)
from loushang.harness.resources.plugins.types import (
    PublishedPluginPackage as PublishedPluginPackage,
)
from loushang.harness.session.capability_composition_inputs import (
    SessionCapabilityCompositionInputs,
)
from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
    _PreparedCompositionCleanup as _PreparedCompositionCleanup,
)
from loushang.harness.session.product_composition_assembly import (
    ProductBasePluginPolicy,
    ProductPluginCompositionAssembly,
    ProductPluginCompositionAssemblyRequest,
    ProductPluginCompositionPreparation,
    ProductPluginPlanSeed,
    ProductPluginSelectionSeed,
    _PreparedBasePluginComposition,
    prepare_product_plugin_composition,
)
from loushang.harness.session.product_composition_assembly import (
    ProductContributionOwnerBinding as ProductContributionOwnerBinding,
)
from loushang.harness.session.product_composition_assembly import (
    prepare_compiled_registration_packs as prepare_compiled_registration_packs,
)
from loushang.harness.tools.workspace.factory import ToolsOptions

if TYPE_CHECKING:
    from loushang.harness.package_product.product_local_wheel_runtime import (
        PackageProductSelectedPluginManifestV1,
    )

_PLUGIN_ID = "coding.base"
_SOURCE_TRUST_CLASS = "host-equivalent-local"
_SOURCE_TRUST_POLICY_REVISION = "coding-base-source-trust-v1"
_ADMISSION_TTL_SECONDS = 300
_OWNER_SPECS: tuple[tuple[str, OwnerContributionKind, str], ...] = (
    ("commands.session", "command_pack", "harness.session.standard"),
    ("resources.prompt", "resource_item", "loushang.resource.prompt"),
    ("resources.skill", "resource_item", "loushang.resource.skill"),
    ("resources.theme", "resource_item", "loushang.resource.theme"),
    ("tools.workspace", "tool_pack", "harness.workspace.core"),
)


_BASE_PLUGIN = ProductBasePluginPolicy(
    product_id=CODING_PRODUCT_ID,
    product_label="Coding",
    plugin_id=_PLUGIN_ID,
    trust_class=_SOURCE_TRUST_CLASS,
    trust_revision=_SOURCE_TRUST_POLICY_REVISION,
    owner_specs=_OWNER_SPECS,
    owner_revision=lambda owner: f"coding-base-{owner}-owner-v1",
    admission_ttl_seconds=_ADMISSION_TTL_SECONDS,
    tool_owner_id="tools.workspace",
)

def _owner_bindings(
    owner_ids: Set[str],
) -> tuple[ProductContributionOwnerBinding, ...]:
    return _BASE_PLUGIN.bind_owners(owner_ids)


class _BaseContributions(NamedTuple):
    """The Coding Base contributions selected for one Session."""

    tools: bool
    tool_claim_prompt: bool
    skills: bool
    commands: bool

    def owner_contributions(self, os_family: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
        tool = "coding.builtin.windows" if os_family == "windows" else "coding.builtin"
        return tuple(
            (owner_id, (contribution_id,))
            for owner_id, contribution_id, include in (
                ("commands.session", "coding.standard", self.commands),
                ("resources.prompt", "prompt-standard", self.tool_claim_prompt),
                ("resources.skill", "skill-standard", self.skills),
                ("tools.workspace", tool, self.tools),
            )
            if include
        )

    def tool_names(self, environment: HostEnvironment) -> tuple[str, ...] | None:
        if not self.tools:
            return None
        return tuple(sorted(coding_workspace_tool_profile(environment).builtin_tool_names))

    def policy_revision(self, base: str) -> str:
        if all(self):
            return base
        return (
            f"{base}:contributions="
            f"t{int(self.tools)}p{int(self.tool_claim_prompt)}"
            f"s{int(self.skills)}c{int(self.commands)}"
        )


class CodingBasePluginAssemblyError(RuntimeError):
    """The selected Coding composition cannot form the exact base package."""

    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(slots=True)
class CodingBasePluginAssembly(_PreparedBasePluginComposition[CodingPluginManagementChange]):
    """Inert base package plan retained until whole-Product finalization."""

    management_lease: CodingPluginSessionLease | None = field(default=None, repr=False)
    _cleanup_label = "Coding base"

    def evaluate_management_change(self) -> CodingPluginManagementChange | None:
        return super(CodingBasePluginAssembly, self).evaluate_management_change()


CodingBasePluginAssembly.__annotations__ = {
    **_PreparedBasePluginComposition.__annotations__, **CodingBasePluginAssembly.__annotations__,
}


@dataclass(frozen=True, slots=True)
class CodingBasePluginSessionPreparation:
    """One base Product compilation awaiting the host workspace Provider."""

    base: CodingBasePluginAssembly = field(repr=False, compare=False)
    product: ProductPluginCompositionPreparation

    @property
    def product_composition(self):
        return self.product.product_composition

    def bind_workspace(
        self,
        workspace_binding: CapabilityBundleProviderBinding,
    ) -> CodingBasePluginSessionAssembly:
        if not isinstance(workspace_binding, CapabilityBundleProviderBinding):
            raise TypeError("Coding base Session requires a workspace binding")
        plugin_assembly = self.product.bind_host_providers(
            (workspace_binding.provider,)
        )
        return CodingBasePluginSessionAssembly(
            plugin_assembly=plugin_assembly,
            session_inputs=plugin_assembly.bind_session_inputs({}),
        )


@dataclass(frozen=True, slots=True)
class CodingBasePluginSessionAssembly:
    """Base-only Product closure bound to one Session's host Providers."""

    plugin_assembly: ProductPluginCompositionAssembly
    session_inputs: SessionCapabilityCompositionInputs


@dataclass(frozen=True, slots=True)
class CodingBasePluginOwners:
    tool: CodingBaseToolOwner | None = field(repr=False)
    command: CodingBaseCommandOwner | None = field(repr=False)


def coding_base_plugin_root() -> Path:
    """Return the exact checked-in source of the reserved ``coding.base`` id."""

    return (Path(__file__).resolve().parent.parent / "_plugins" / "coding_base").resolve(
        strict=True
    )


def prepare_coding_base_plugin_assembly(
    composition_set: CodingCompositionSetPlan,
    *,
    session_id: str,
    package_materializer: CodingPackageMaterializer,
    host_environment: HostEnvironment | None = None,
    include_tool_contribution: bool = True,
    include_tool_claim_prompt: bool = True,
    include_skill_contribution: bool = True,
    include_command_contribution: bool = True,
) -> CodingBasePluginAssembly:
    """Publish and plan the checked-in data-only package without live owners."""

    if not isinstance(composition_set, CodingCompositionSetPlan):
        raise TypeError("Coding base assembly requires a composition-set plan")
    return CodingBasePluginAssembly.prepare_published_base(
        policy=_BASE_PLUGIN, session_id=session_id, package_materializer=package_materializer,
        materializer_type=CodingPackageMaterializer, host_environment=host_environment,
        detect_host=lambda: LocalHostEnvironmentProbe().detect(),
        selected=_BaseContributions(
            include_tool_contribution, include_tool_claim_prompt,
            include_skill_contribution, include_command_contribution,
        ),
        require_requested_base=lambda: _validate_base_request(composition_set),
        source_root=lambda: coding_base_plugin_root(),
        revision_base=lambda: f"coding-base-plc6-v1:{composition_set.set_id}:{composition_set.fingerprint}",
        fingerprint=lambda: composition_set.fingerprint,
    )


_MANAGED_ASSEMBLY_ERRORS = _ManagedPluginErrors(
    facts={
        "management_selection_incomplete": (
            "Enabled Coding base selection lacks exact lifecycle evidence",
            "coding_base_management_selection_incomplete",
        ),
        "binding_lock_replay_invalid": (
            "Selected Coding base binding lock failed exact replay",
            "coding_base_binding_replay_invalid",
        ),
        "binding_replay_unavailable": (
            "Selected Coding base binding is unavailable for replay",
            "coding_base_binding_replay_unavailable",
        ),
        "revision_replay_unavailable": (
            "Selected Coding base revision failed exact replay",
            "coding_base_revision_replay_unavailable",
        ),
        "revision_replay_integrity_failed": (
            "Selected Coding base revision failed exact replay",
            "coding_base_revision_replay_integrity_failed",
        ),
        "binding_replay_invalid": (
            "Selected Coding base binding failed exact replay",
            "coding_base_binding_replay_invalid",
        ),
        "selected_revision_mismatch": (
            "Replayed Coding base package is not the selected revision",
            "coding_base_selected_revision_mismatch",
        ),
        "session_lease_mismatch": (
            "Coding base Session lease is outside the management snapshot",
            "coding_base_session_lease_mismatch",
        ),
    },
    make_error=lambda message, code: CodingBasePluginAssemblyError(message, code=code),
    cleanup_notes={
        "lease": "Coding base Session lease cleanup failed: {error}",
        "revision": "Coding base revision cleanup failed: {error}",
        "state": "Coding base state cleanup failed: {error}",
    },
)


def prepare_managed_coding_base_plugin_assembly(
    composition_set: CodingCompositionSetPlan,
    *,
    session_id: str,
    package_materializer: CodingPackageMaterializer,
    lifecycle: CodingPluginLifecycle,
    host_environment: HostEnvironment | None = None,
    include_tool_contribution: bool = True,
    include_tool_claim_prompt: bool = True,
    include_skill_contribution: bool = True,
    include_command_contribution: bool = True,
    state_cleanup: Callable[[], None] | None = None,
    session_owner_id: str | None = None,
    legacy_disabled: bool = False,
) -> CodingBasePluginAssembly | None:
    """Intersect the Product request with one durable management snapshot."""

    if not isinstance(composition_set, CodingCompositionSetPlan):
        raise TypeError("Managed Coding base assembly requires a composition set")
    return CodingBasePluginAssembly.prepare_managed_base(
        policy=_BASE_PLUGIN, session_id=session_id, package_materializer=package_materializer,
        materializer_type=CodingPackageMaterializer, lifecycle=lifecycle,
        lifecycle_type=CodingPluginLifecycle, host_environment=host_environment,
        detect_host=lambda: LocalHostEnvironmentProbe().detect(),
        selected=_BaseContributions(
            include_tool_contribution, include_tool_claim_prompt,
            include_skill_contribution, include_command_contribution,
        ),
        require_requested_base=lambda: _validate_base_request(composition_set),
        source_root=lambda: coding_base_plugin_root(),
        revision_base=lambda: f"coding-base-plc6-v1:{composition_set.set_id}:{composition_set.fingerprint}",
        fingerprint=lambda: composition_set.fingerprint,
        state_cleanup=state_cleanup, session_owner_id=session_owner_id,
        legacy_disabled=legacy_disabled, errors=_MANAGED_ASSEMBLY_ERRORS,
    )


def prepare_coding_base_plugin_session(
    assembly: CodingBasePluginAssembly,
    *,
    evaluated_at: int,
    selection_seed: ProductPluginSelectionSeed,
) -> CodingBasePluginSessionPreparation:
    """Compile the base selection once before Session host construction."""

    if not isinstance(assembly, CodingBasePluginAssembly):
        raise TypeError("Coding base Session preparation requires base assembly")
    if not isinstance(selection_seed, ProductPluginSelectionSeed):
        raise TypeError("Coding base Session selection seed is invalid")
    seed = selection_seed
    if _PLUGIN_ID not in seed.selection.plan.selected_plugin_ids:
        raise ValueError("Coding base Session selection omits coding.base")
    return CodingBasePluginSessionPreparation(
        base=assembly,
        product=prepare_product_plugin_composition(
            ProductPluginCompositionAssemblyRequest.for_agent_session(seed),
            evaluated_at=evaluated_at,
        ),
    )


def prepare_coding_base_resource_plan_seed(
    assembly: CodingBasePluginAssembly,
) -> ProductPluginPlanSeed | None:
    """Project the pinned base package into a Resource-owner refresh plan."""

    if not isinstance(assembly, CodingBasePluginAssembly):
        raise TypeError("Coding base Resource plan requires base assembly")
    return assembly.plan_seed.select_resources(assembly.package, plugin_id=_PLUGIN_ID)


def build_coding_base_plugin_owners(
    assembly: CodingBasePluginAssembly,
    plugin_assembly: ProductPluginCompositionAssembly,
    *,
    clock: Callable[[], int],
    tool_options: ToolsOptions = ToolsOptions(),
) -> CodingBasePluginOwners:
    """Build exact base owners from the sole compiled Product composition."""

    if not isinstance(assembly, CodingBasePluginAssembly):
        raise TypeError("Coding base owners require base assembly")
    if not isinstance(plugin_assembly, ProductPluginCompositionAssembly):
        raise TypeError("Coding base owners require Product Plugin assembly")
    return _build_coding_base_owners_from_admissions(
        plan=assembly.plan_seed.plan,
        product_composition=plugin_assembly.product_composition,
        owner_bindings=plugin_assembly.contribution_request.owner_bindings,
        scope_id=assembly.scope_id,
        tool_contribution_id=assembly.tool_contribution_id,
        clock=clock,
        tool_options=tool_options,
    )


def _build_coding_base_owners_from_admissions(
    *,
    plan: PluginSelectionPlanV2,
    product_composition: ProductCompositionCompilation,
    owner_bindings: tuple[ProductContributionOwnerBinding, ...],
    scope_id: str,
    tool_contribution_id: str | None,
    clock: Callable[[], int],
    tool_options: ToolsOptions,
) -> CodingBasePluginOwners:
    return _BASE_PLUGIN.bind_registration_packs(
        plan=plan, product_composition=product_composition, owner_bindings=owner_bindings,
        scope_id=scope_id, tool_contribution_id=tool_contribution_id, clock=clock,
        tool_options=tool_options,
        command_key=("commands.session", "command_pack", "coding.standard"),
        label="Coding base", tool_factory=CodingBaseToolOwner,
        command_factory=CodingBaseCommandOwner, make_owners=CodingBasePluginOwners,
    )


def prepare_coding_base_product_plan(
    selected: PackageProductSelectedPluginManifestV1,
    composition_set: CodingCompositionSetPlan,
    *,
    installation_key: PluginInstallationKeyV1,
    session_id: str,
    host_environment: HostEnvironment,
    include_tool_contribution: bool = True,
    include_tool_claim_prompt: bool = True,
    include_skill_contribution: bool = True,
    include_command_contribution: bool = True,
) -> tuple[PluginSelectionPlanV2, str | None, tuple[str, ...]]:
    """Build an inert Coding plan from one Product-selected data-only root."""

    return _BASE_PLUGIN.compile_store_plan(
        selected, require_composition_type=lambda: _require_base_composition_type(composition_set),
        require_requested_base=lambda: _validate_base_request(composition_set),
        installation_key=installation_key, session_id=session_id, host_environment=host_environment,
        contributions=_BaseContributions(
            include_tool_contribution, include_tool_claim_prompt,
            include_skill_contribution, include_command_contribution,
        ),
        revision_base=lambda: (
            f"coding-base-plc9b-v1:{composition_set.set_id}:{composition_set.fingerprint}:"
            f"{selected.snapshot.committed_record.committed_set.set_id}"
        ),
        untrusted=lambda: CodingBasePluginAssemblyError(
            "Selected Coding base has no Product source trust decision",
            code="coding_base_product_source_untrusted",
        ),
        mismatch=lambda: CodingBasePluginAssemblyError(
            "Selected Coding base Product evidence is not admissible",
            code="coding_base_product_selection_mismatch",
        ),
        incomplete=lambda: CodingBasePluginAssemblyError(
            "Selected Coding base Product contributions are incomplete",
            code="coding_base_product_selection_mismatch",
        ),
    )


def _require_base_composition_type(composition_set: CodingCompositionSetPlan) -> None:
    if not isinstance(composition_set, CodingCompositionSetPlan):
        raise TypeError("Coding base requires a composition-set plan")


def _validate_base_request(composition_set: CodingCompositionSetPlan) -> None:
    requests = {item.plugin_id: item for item in composition_set.plugin_requests}
    base_request = requests.get(_PLUGIN_ID)
    if base_request is None:
        raise CodingBasePluginAssemblyError(
            "The selected Coding composition set does not request coding.base",
            code="coding_base_not_requested",
        )
    if (
        base_request.plugin_kind != "resource"
        or not base_request.required
        or base_request.capability_id is not None
        or base_request.mount_mode is not None
    ):
        raise CodingBasePluginAssemblyError(
            "The Coding base request does not match the reserved Product policy",
            code="coding_base_request_mismatch",
        )


__all__ = [
    "CodingBasePluginAssembly",
    "CodingBasePluginAssemblyError",
    "CodingBasePluginOwners",
    "CodingBasePluginSessionAssembly",
    "CodingBasePluginSessionPreparation",
    "build_coding_base_plugin_owners",
    "coding_base_plugin_root",
    "prepare_coding_base_plugin_assembly",
    "prepare_coding_base_product_plan",
    "prepare_managed_coding_base_plugin_assembly",
    "prepare_coding_base_resource_plan_seed",
    "prepare_coding_base_plugin_session",
]
