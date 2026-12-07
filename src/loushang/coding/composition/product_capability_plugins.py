"""Approved first-party Capability declarations from a live Product Store."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from pathlib import Path
from typing import cast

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
    CodingResumePluginParents,
)
from loushang.coding.composition.capability_plugins import (
    create_coding_capability_plugin_composition_request as create_coding_capability_plugin_composition_request,
)
from loushang.coding.composition.capability_specs import (
    CodingCapabilityPluginConfig,
)
from loushang.coding.package.product_revisions import _SELECTED_REVISIONS
from loushang.harness.approval._plugin_resume_parents import (
    coding_session_plugin_state_relative_path as coding_session_plugin_state_relative_path,
)
from loushang.harness.approval._plugin_resume_parents import (
    prepare_coding_product_approval_state_root as prepare_coding_product_approval_state_root,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeBindingV1,
)

_MAX_FILES = 64
_MAX_BYTES = 1024 * 1024
_MISSING_SOURCE_TRUST = "Coding Product Capability trust is missing"


def _prepare_fenced_capabilities(
    product_runtime: PackageProductRuntimeBindingV1,
    base_compilation: CodingBaseProductCompilation | None,
    state_root: Path,
    configurations: Mapping[str, CodingCapabilityPluginConfig],
    external_data_plugin_ids: tuple[str, ...],
    *,
    session_id: str,
    clock: Callable[[], int],
    resume_parents: object | None = None,
    product_policy_revision: str = _PRODUCT_POLICY_REVISION,
) -> tuple[CodingBaseProductCompilation | None, CodingCapabilityPluginCompositionPreparation]:
    return _CAPABILITY_WORKSPACE.prepare_store(
        product_runtime, base_compilation, base_type=CodingBaseProductCompilation,
        prepare_state_root=prepare_coding_product_approval_state_root,
        external_ids=external_data_plugin_ids, configurations=configurations,
        session_id=session_id, state_root=state_root, clock=clock,
        # The store policy checks the exact parent type before using it.
        resume_parents=cast("CodingResumePluginParents | None", resume_parents),
        policy_revision=product_policy_revision,
        revisions=_SELECTED_REVISIONS,
        maximum_files=lambda: _MAX_FILES, maximum_bytes=lambda: _MAX_BYTES,
        base_plugin_id="coding.base", resource_policy=_EXTERNAL_DATA_RESOURCES,
        missing_trust=_MISSING_SOURCE_TRUST,
        approval_request=lambda ids, revision, trust: create_coding_capability_plugin_composition_request(
            clock=clock, plugin_ids=ids, product_policy_revision=revision,
            source_trust_policy_revision=trust,
        ),
        resource_bodies=_resource_bodies,
    )
