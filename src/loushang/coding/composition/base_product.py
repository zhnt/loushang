"""Path-free Product composition for the selected data-only Coding base."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from typing import Literal

from loushang.coding.composition.base_plugin import (
    _BASE_PLUGIN,
    _BIND_BASE_REGISTRATIONS,
    CodingBasePluginAssemblyError,
    CodingBasePluginOwners,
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
from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionCandidateEnvelope as OwnerContributionCandidateEnvelope,
)
from loushang.harness.capabilities.provider_binding import (
    CapabilityBundleProviderBinding,
)
from loushang.harness.resource_catalog.product_snapshot_source import (
    CapturedProductResourceBody,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    EXTERNAL_DATA_RESOURCE_OWNERS,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    EXTERNAL_DATA_TRUST_CLASSES_ORDERED as EXTERNAL_DATA_TRUST_CLASSES_ORDERED,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    permits_external_data_owner as permits_external_data_owner,
)
from loushang.harness.resources.plugins.declarations import (
    PluginContributionReservation as PluginContributionReservation,
)
from loushang.harness.resources.plugins.declarations import (
    PluginDeclaration as PluginDeclaration,
)
from loushang.harness.session.product_composition_assembly import (
    ProductContributionOwnerBinding as ProductContributionOwnerBinding,
)
from loushang.harness.session.product_composition_assembly import (
    ProductDataBaseSelection,
    ProductDataResourcePolicy,
    ProductWorkspaceBaseSession,
    StoreBaseSessionCompilation,
    prepare_product_selected_contribution_candidate,
)
from loushang.harness.tools.workspace.factory import ToolsOptions


@dataclass(frozen=True, slots=True)
class CodingBaseProductResourceBody(CapturedProductResourceBody):
    """Coding's public record for a captured Product Resource."""


@compatibility_record
class CodingBaseProductCompilation(StoreBaseSessionCompilation[CodingBaseProductResourceBody]):
    resource_bodies: tuple[CodingBaseProductResourceBody, ...] = field(repr=False)

    _base_resource_plugin_id = CODING_BASE_PLUGIN_ID
    _base_resource_changed_authority = "Product Coding base changed owner authority facts"
    _maximum_resource_read_bytes = 16 * 1024 * 1024

    @staticmethod
    def _resource_body_unavailable() -> CodingBasePluginAssemblyError:
        return CodingBasePluginAssemblyError(
            "Product Resource body is unavailable under this owner admission",
            code="coding_base_product_resource_unavailable",
        )

    def build_owners(
        self,
        *,
        clock: Callable[[], int],
        tool_options: ToolsOptions,
    ) -> CodingBasePluginOwners:
        """Bind Tool and Command owners to the same Product admission facts."""

        return _BIND_BASE_REGISTRATIONS(self, clock=clock, tool_options=tool_options)

    def _data_base_selection(self) -> ProductDataBaseSelection:
        return ProductDataBaseSelection(
            self.plan, self.selected_manifest, self.owner_bindings, ("host-equivalent-local",)
        )

    def bind_workspace(
        self, workspace_binding: CapabilityBundleProviderBinding
    ) -> CodingBaseProductSessionAssembly:
        """Close the data-only Product base over the Session's host Provider."""

        return CodingBaseProductSessionAssembly.bind_base(
            self, workspace_binding, label="Coding base Product",
        )


@compatibility_record
class CodingBaseProductSessionAssembly(ProductWorkspaceBaseSession[CodingBaseProductCompilation]):
    compilation: CodingBaseProductCompilation = field(repr=False)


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


_resource_bodies = partial(CodingBaseProductResourceBody.capture, reject=_resource_capture_error)

_candidate = partial(
    prepare_product_selected_contribution_candidate,
    product_label="Coding base",
    selection_error_code="coding_base_product_selection_mismatch",
    missing_resource_error_code="coding_base_product_resource_missing",
    make_error=lambda message, code: CodingBasePluginAssemblyError(message, code=code),
)

_EXTERNAL_DATA_RESOURCES = ProductDataResourcePolicy(
    trust_classes=EXTERNAL_DATA_TRUST_CLASSES_ORDERED,
    resource_owners=EXTERNAL_DATA_RESOURCE_OWNERS,
    permits_owner=permits_external_data_owner,
    prepare_candidate=_candidate,
    make_resource_owners=lambda missing: _owner_bindings(missing & EXTERNAL_DATA_RESOURCE_OWNERS),
)

compile_coding_base_product_selection = partial(
    CodingBaseProductCompilation.from_selected_store,
    policy=_BASE_PLUGIN, prepare_plan=prepare_coding_base_product_plan,
    prepare_candidate=_candidate, capture_bodies=_resource_bodies,
    incomplete=partial(
        CodingBasePluginAssemblyError, "Selected Coding base Product declarations are incomplete",
        code="coding_base_product_selection_mismatch",
    ),
)

extend_coding_base_product_data_resources = partial(
    _EXTERNAL_DATA_RESOURCES.extend_base,
    base_id=CODING_BASE_PLUGIN_ID, capture_bodies=_resource_bodies,
)


__all__ = [
    "CodingBaseProductCompilation",
    "CodingBaseProductResourceBody",
    "compile_coding_base_product_selection",
    "extend_coding_base_product_data_resources",
]
