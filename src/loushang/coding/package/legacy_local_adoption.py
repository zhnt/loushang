"""Explicit Product orchestration for one reviewed old local Skill."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.coding.control.settings_store import open_coding_workspace_settings
from loushang.harness.package_product._coding_legacy_local_acceptance import (
    CodingLegacyLocalAcceptanceV1,
)
from loushang.harness.package_product._coding_legacy_source_consumption import (
    CodingLegacyLocalEnablementReceiptV1,
    CodingLegacyLocalInstallReceiptV1,
    bind_coding_legacy_product_replay,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)

from .legacy_builtin_adoption import adopt_coding_first_b_builtin_only
from .legacy_removed_adoption import adopt_coding_first_b_removed_local
from .product_runtime import (
    _CODING_BUILTIN_BOOTSTRAP_POLICY,
    _SOURCE_CATALOGS,
    bootstrap_coding_accepted_disabled_only_product_plugins,
    bootstrap_coding_builtin_product_plugins,
    open_coding_fenced_product_application_owner,
)


@dataclass(frozen=True, slots=True)
class CodingLegacyLocalSkillAdoptionV1:
    acceptance: CodingLegacyLocalAcceptanceV1
    installation: CodingLegacyLocalInstallReceiptV1
    enablement: CodingLegacyLocalEnablementReceiptV1 | None


CodingLegacyLocalDataAdoptionV1 = CodingLegacyLocalSkillAdoptionV1


def adopt_coding_legacy_local_data_review(
    lifecycle: CodingPluginLifecycleStateLayout,
    *,
    workspace: Path,
    plugin_id: str,
    accepted_review_id: str,
    runtime_version: str,
    runtime_protocol_epoch: int,
    resource_kind: Literal["skill", "prompt", "theme"],
) -> CodingLegacyLocalDataAdoptionV1:
    """Finish one type-selected, reviewed local data Resource adoption."""

    return _PRODUCT_REPLAY.adopt_local(
        lifecycle, workspace=workspace, plugin_id=plugin_id,
        accepted_review_id=accepted_review_id, runtime_version=runtime_version,
        runtime_protocol_epoch=runtime_protocol_epoch, resource_kind=resource_kind,
        install_receipt=CodingLegacyLocalInstallReceiptV1,
        enablement_receipt=CodingLegacyLocalEnablementReceiptV1,
        adoption_result=CodingLegacyLocalSkillAdoptionV1,
    )


_PRODUCT_REPLAY = bind_coding_legacy_product_replay(
    open_settings=open_coding_workspace_settings,
    open_application=open_coding_fenced_product_application_owner,
    source_catalogs=_SOURCE_CATALOGS,
    bootstrap_policy=_CODING_BUILTIN_BOOTSTRAP_POLICY,
    bootstrap=bootstrap_coding_builtin_product_plugins,
    adopt_disabled=bootstrap_coding_accepted_disabled_only_product_plugins,
    adopt_builtin=adopt_coding_first_b_builtin_only,
    adopt_removed=adopt_coding_first_b_removed_local,
)
_LOCAL_ADOPTIONS = _PRODUCT_REPLAY.local_adoptions
replay_coding_posix_legacy_product_cutover = _PRODUCT_REPLAY.replay


__all__ = [
    "CodingLegacyLocalDataAdoptionV1",
    "CodingLegacyLocalSkillAdoptionV1",
    "adopt_coding_legacy_local_data_review",
]
