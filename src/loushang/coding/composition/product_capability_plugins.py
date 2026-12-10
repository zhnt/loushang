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
from loushang.coding.package.product_revisions import _SELECTED_REVISIONS
from loushang.harness.approval._plugin_resume_parents import (
    coding_session_plugin_state_relative_path as coding_session_plugin_state_relative_path,
)
from loushang.harness.approval._plugin_resume_parents import (
    prepare_coding_product_approval_state_root as prepare_coding_product_approval_state_root,
)

_MISSING_SOURCE_TRUST = "Coding Product Capability trust is missing"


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
