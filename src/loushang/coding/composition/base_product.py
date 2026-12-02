"""Path-free Product composition for the selected data-only Coding base."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from dataclasses import replace as replace
from hashlib import sha256 as sha256
from typing import TYPE_CHECKING, Literal

from loushang.coding.composition.base_plugin import (
    _BASE_PLUGIN,
    CodingBasePluginAssemblyError,
    CodingBasePluginOwners,
    _build_coding_base_owners_from_admissions,
)
from loushang.coding.composition.base_plugin import (
    _PLUGIN_ID as CODING_BASE_PLUGIN_ID,
)
from loushang.coding.composition.base_plugin import (
    _owner_bindings as _owner_bindings,
)
from loushang.coding.composition.base_plugin import (
    prepare_coding_base_product_plan as prepare_coding_base_product_plan,
)
from loushang.coding.composition.sets import CodingCompositionSetPlan
from loushang.coding.package.legacy_data_trust import EXTERNAL_DATA_RESOURCE_OWNERS
from loushang.coding.package.legacy_data_trust import (
    EXTERNAL_DATA_TRUST_CLASSES_ORDERED as EXTERNAL_DATA_TRUST_CLASSES_ORDERED,
)
from loushang.coding.package.legacy_data_trust import (
    permits_external_data_owner as permits_external_data_owner,
)
from loushang.harness.capabilities.consumer_requirements import (
    ProductCompositionCompilation,
)
from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionCandidateEnvelope as OwnerContributionCandidateEnvelope,
)
from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleProviderBinding,
)
from loushang.harness.environment import HostEnvironment
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resource_catalog.product_snapshot_source import (
    CapturedProductResourceBody,
    ProductSelectedResourceInput,
    project_selected_resource_inputs,
    read_captured_resource_body,
    validate_product_resource_compilation,
)
from loushang.harness.resource_catalog.product_snapshot_source import (
    capture_selected_resource_bodies as capture_selected_resource_bodies,
)
from loushang.harness.resources.plugins.declarations import (
    PluginContributionReservation as PluginContributionReservation,
)
from loushang.harness.resources.plugins.declarations import (
    PluginDeclaration as PluginDeclaration,
)
from loushang.harness.resources.plugins.selection import (
    PluginContributionRef as PluginContributionRef,
)
from loushang.harness.resources.plugins.selection import (
    PluginSelectionPlanV2,
)
from loushang.harness.session.capability_composition_inputs import (
    SessionCapabilityCompositionInputs,
)
from loushang.harness.session.product_composition_assembly import (
    ProductContributionOwnerBinding as ProductContributionOwnerBinding,
)
from loushang.harness.session.product_composition_assembly import (
    ProductDataBaseSelection,
    ProductDataResourcePolicy,
    bind_agent_host_session_inputs,
    prepare_product_selected_contribution_candidate,
    require_session_workspace_provider,
)
from loushang.harness.session.product_composition_assembly import (
    assemble_agent_data_composition as assemble_agent_data_composition,
)
from loushang.harness.session.product_composition_assembly import (
    selected_data_declarations as selected_data_declarations,
)
from loushang.harness.tools.workspace.factory import ToolsOptions

if TYPE_CHECKING:
    from loushang.harness.package_product.product_local_wheel_runtime import (
        PackageProductSelectedPluginManifestV1,
    )


@dataclass(frozen=True, slots=True)
class CodingBaseProductResourceBody(CapturedProductResourceBody):
    """Coding's public record for a captured Product Resource."""


@dataclass(frozen=True, slots=True)
class CodingBaseProductCompilation:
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
    resource_bodies: tuple[CodingBaseProductResourceBody, ...] = field(repr=False)
    selected_capability_manifests: tuple[
        PackageProductSelectedPluginManifestV1, ...
    ] = field(default=(), repr=False, compare=False)
    selected_external_data_manifests: tuple[
        PackageProductSelectedPluginManifestV1, ...
    ] = field(default=(), repr=False, compare=False)

    def __post_init__(self) -> None:
        validate_product_resource_compilation(
            self.plan,
            self.product_composition,
            (binding.authority for binding in self.owner_bindings),
            base_plugin_id=CODING_BASE_PLUGIN_ID,
            selected_base=self.selected_manifest,
            selected_capabilities=self.selected_capability_manifests,
            selected_resources=self.selected_external_data_manifests,
            bodies=self.resource_bodies,
            changed_authority="Product Coding base changed owner authority facts",
        )

    def read_resource_body(
        self, admission_fingerprint: str, *, max_bytes: int
    ) -> bytes:
        """Read only one admitted body from the immutable Product root capture."""

        return read_captured_resource_body(
            self.resource_bodies, admission_fingerprint,
            max_bytes=max_bytes, maximum_bytes=16 * 1024 * 1024,
            unavailable=lambda: CodingBasePluginAssemblyError(
                "Product Resource body is unavailable under this owner admission",
                code="coding_base_product_resource_unavailable",
            ),
        )

    def product_resource_inputs(self) -> tuple[ProductSelectedResourceInput, ...]:
        """Pair captured bytes with their exact Product owner admissions."""

        return project_selected_resource_inputs(
            self.product_composition.resource_admissions,
            (self.selected_manifest, *self.selected_external_data_manifests),
            self.resource_bodies,
        )

    def build_owners(
        self,
        *,
        clock: Callable[[], int],
        tool_options: ToolsOptions,
    ) -> CodingBasePluginOwners:
        """Bind Tool and Command owners to the same Product admission facts."""

        return _build_coding_base_owners_from_admissions(
            plan=self.plan,
            product_composition=self.product_composition,
            owner_bindings=self.owner_bindings,
            scope_id=self.plan.context.scope_id,
            tool_contribution_id=self.tool_contribution_id,
            clock=clock,
            tool_options=tool_options,
        )

    def _data_base_selection(self) -> ProductDataBaseSelection:
        return ProductDataBaseSelection(
            self.plan, self.selected_manifest, self.owner_bindings, ("host-equivalent-local",)
        )

    def bind_workspace(
        self, workspace_binding: CapabilityBundleProviderBinding
    ) -> CodingBaseProductSessionAssembly:
        """Close the data-only Product base over the Session's host Provider."""

        workspace = require_session_workspace_provider(
            workspace_binding,
            invalid_binding="Coding base Product requires a workspace binding",
            wrong_provider="Coding base Product host Provider is not workspace",
        )
        return CodingBaseProductSessionAssembly(
            compilation=self,
            workspace_binding=workspace_binding,
            session_inputs=bind_agent_host_session_inputs(
                self.product_composition, workspace
            ),
        )


@dataclass(frozen=True, slots=True)
class CodingBaseProductSessionAssembly:
    compilation: CodingBaseProductCompilation = field(repr=False)
    workspace_binding: CapabilityBundleProviderBinding = field(repr=False)
    session_inputs: SessionCapabilityCompositionInputs


def compile_coding_base_product_selection(
    selected: PackageProductSelectedPluginManifestV1,
    composition_set: CodingCompositionSetPlan,
    *,
    installation_key: PluginInstallationKeyV1,
    session_id: str,
    host_environment: HostEnvironment,
    evaluated_at: int,
    include_tool_contribution: bool = True,
    include_tool_claim_prompt: bool = True,
    include_skill_contribution: bool = True,
    include_command_contribution: bool = True,
) -> CodingBaseProductCompilation:
    """Admit Product-selected declarations without a peer publication handle."""

    plan, tool_id, tool_names = prepare_coding_base_product_plan(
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
    product_composition, owner_bindings, bodies = _BASE_PLUGIN.compile_store_resources(
        selected, plan,
        prepare_candidate=_candidate,
        capture_bodies=_resource_bodies,
        evaluated_at=evaluated_at,
        incomplete=lambda: CodingBasePluginAssemblyError(
            "Selected Coding base Product declarations are incomplete",
            code="coding_base_product_selection_mismatch",
        ),
    )
    return CodingBaseProductCompilation(
        plan=plan,
        product_composition=product_composition,
        owner_bindings=owner_bindings,
        host_environment=host_environment,
        selected_manifest=selected,
        tool_contribution_id=tool_id,
        tool_names=tool_names,
        resource_bodies=bodies,
    )


def extend_coding_base_product_data_resources(
    base: CodingBaseProductCompilation,
    external: tuple[PackageProductSelectedPluginManifestV1, ...],
    *,
    evaluated_at: int,
) -> CodingBaseProductCompilation:
    """Compile gated external data Resources under one exact owner set."""

    return _EXTERNAL_DATA_RESOURCES.extend_base(
        base, external, base_id=CODING_BASE_PLUGIN_ID,
        evaluated_at=evaluated_at, capture_bodies=_resource_bodies,
    )


def _make_external_resource_owners(
    missing: set[str],
) -> tuple[ProductContributionOwnerBinding, ...]:
    return _owner_bindings(missing & EXTERNAL_DATA_RESOURCE_OWNERS)


def _resource_capture_error(
    reason: Literal["store_provenance", "unsupported_directory", "missing_body"],
) -> CodingBasePluginAssemblyError:
    if reason == "store_provenance":
        return CodingBasePluginAssemblyError(
            "Product Resource admission changed selected Store provenance",
            code="coding_base_product_resource_mismatch",
        )
    return CodingBasePluginAssemblyError(
        "Product Resource directory has no supported body"
        if reason == "unsupported_directory"
        else "Product Resource body is missing from the selected Store capture",
        code="coding_base_product_resource_unavailable",
    )


def _resource_bodies(
    selected: PackageProductSelectedPluginManifestV1 | None,
    compilation: ProductCompositionCompilation,
    *,
    external_selected: tuple[PackageProductSelectedPluginManifestV1, ...] = (),
) -> tuple[CodingBaseProductResourceBody, ...]:
    return CodingBaseProductResourceBody.capture(
        selected, compilation, external_selected=external_selected, reject=_resource_capture_error,
    )


def _candidate(
    selected: PackageProductSelectedPluginManifestV1,
    plan: PluginSelectionPlanV2,
    reservation: PluginContributionReservation,
    declaration: PluginDeclaration,
) -> OwnerContributionCandidateEnvelope:
    return prepare_product_selected_contribution_candidate(
        selected, plan, reservation, declaration, product_label="Coding base",
        selection_error_code="coding_base_product_selection_mismatch",
        missing_resource_error_code="coding_base_product_resource_missing",
        make_error=lambda message, code: CodingBasePluginAssemblyError(message, code=code),
    )


_EXTERNAL_DATA_RESOURCES = ProductDataResourcePolicy(
    trust_classes=EXTERNAL_DATA_TRUST_CLASSES_ORDERED,
    resource_owners=EXTERNAL_DATA_RESOURCE_OWNERS,
    permits_owner=permits_external_data_owner,
    prepare_candidate=_candidate,
    make_resource_owners=_make_external_resource_owners,
)


__all__ = [
    "CodingBaseProductCompilation",
    "CodingBaseProductResourceBody",
    "compile_coding_base_product_selection",
    "extend_coding_base_product_data_resources",
]
