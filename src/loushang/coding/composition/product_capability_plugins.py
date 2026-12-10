"""Approved first-party Capability declarations from a live Product Store."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

from loushang.coding.composition.base_product import (
    _EXTERNAL_DATA_RESOURCES,
    CodingBaseProductCompilation,
)
from loushang.coding.composition.base_product import (
    _resource_bodies as _resource_bodies,
)
from loushang.coding.composition.capability_plugins import (
    _CAPABILITY_WORKSPACE,
    _PRODUCT_POLICY_REVISION,
    CodingCapabilityPluginCompositionPreparation,
    create_coding_capability_plugin_composition_request,
)
from loushang.coding.composition.capability_specs import (
    CODING_CAPABILITY_PLUGIN_SPEC_BY_ID,
    ordered_coding_capability_plugin_specs,
)
from loushang.coding.composition.dependency_grants import (
    coding_plugin_distribution_evidence_resolver,
)
from loushang.harness.approval._plugin_resume_parents import (
    coding_session_plugin_state_relative_path as coding_session_plugin_state_relative_path,
)
from loushang.harness.approval._plugin_resume_parents import (
    prepare_coding_product_approval_state_root as prepare_coding_product_approval_state_root,
)
from loushang.harness.package_product._selected_plugin_revisions import (
    ProductSelectedRevisionHandle,
    ProductSelectedRevisionPolicy,
    ProductSelectedRevisions,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    EXTERNAL_DATA_RESOURCE_OWNERS,
    EXTERNAL_DATA_TRUST_CLASSES,
    permits_external_data_owner,
)

_MISSING_SOURCE_TRUST = "Coding Product Capability trust is missing"
_DEFINITION_ENTRYPOINT = "definition.py:declare"


def _revision_policy() -> ProductSelectedRevisionPolicy:
    """Declare closed Product values and original owner constructors, with no IO."""
    from loushang.coding.composition import dependency_grants as grants
    from loushang.coding.package import builtin_wheel as wheel

    return ProductSelectedRevisionPolicy(
        product_id="coding",
        product_label="Coding",
        base_plugin_id=wheel._BASE_SPEC.plugin_id,
        base_root_relative=wheel._BASE_SPEC.package_name,
        plugin_version=wheel._BASE_SPEC.version,
        source_trust_class="host-equivalent-local",
        definition_entrypoint=lambda: _DEFINITION_ENTRYPOINT,
        capability_spec=lambda plugin_id: CODING_CAPABILITY_PLUGIN_SPEC_BY_ID[
            plugin_id
        ],
        capability_location=grants.coding_capability_plugin_source_location,
        matches_wheel_digest=wheel._INSTALLED_WHEELS.matches_digest,
        distribution_resolver=lambda: coding_plugin_distribution_evidence_resolver(),
        distribution_name="loushang",
        handle_type=ProductSelectedRevisionHandle,
        external_trust_classes=EXTERNAL_DATA_TRUST_CLASSES,
        permits_external_owner=permits_external_data_owner,
        external_resource_owners=EXTERNAL_DATA_RESOURCE_OWNERS,
    )


_SELECTED_REVISIONS = ProductSelectedRevisions(
    product_label="Coding",
    base_plugin_id="coding.base",
    order_capabilities=ordered_coding_capability_plugin_specs,
    read_policy=lambda: _revision_policy(),
)


prepare_coding_fenced_capabilities: Callable[
    ..., tuple[CodingBaseProductCompilation | None, CodingCapabilityPluginCompositionPreparation]
] = partial(
    _CAPABILITY_WORKSPACE.prepare_store,
    base_type=CodingBaseProductCompilation,
    prepare_state_root=prepare_coding_product_approval_state_root,
    policy_revision=_PRODUCT_POLICY_REVISION,
    revisions=_SELECTED_REVISIONS,
    base_plugin_id="coding.base",
    resource_policy=_EXTERNAL_DATA_RESOURCES,
    missing_trust=_MISSING_SOURCE_TRUST,
    approval_request=create_coding_capability_plugin_composition_request,
    resource_bodies=_resource_bodies,
)
