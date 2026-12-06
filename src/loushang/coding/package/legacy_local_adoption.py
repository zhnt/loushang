"""Explicit Product orchestration for one reviewed old local Skill."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.harness.package_product._coding_legacy_builtin_acceptance import (
    read_coding_first_b_builtin_only_acceptance,
)
from loushang.harness.package_product._coding_legacy_disabled_acceptance import (
    read_coding_first_b_disabled_only_acceptance,
)
from loushang.harness.package_product._coding_legacy_installation_inventory import (
    _read_legacy_inventory,
)
from loushang.harness.package_product._coding_legacy_local_acceptance import (
    CodingLegacyLocalAcceptanceV1,
)
from loushang.harness.package_product._coding_legacy_removed_acceptance import (
    read_coding_first_b_removed_local_acceptance,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._legacy_local_migration import (
    PosixLegacyProductReplay,
)

from .legacy_builtin_adoption import adopt_coding_first_b_builtin_only
from .legacy_local_installation import (
    _LOCAL_ADOPTIONS,
    CodingLegacyLocalEnablementReceiptV1,
    CodingLegacyLocalInstallReceiptV1,
)
from .legacy_removed_adoption import adopt_coding_first_b_removed_local
from .product_runtime import (
    bootstrap_coding_accepted_disabled_only_product_plugins,
    bootstrap_coding_builtin_product_plugins,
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


_PRODUCT_REPLAY = PosixLegacyProductReplay(
    local_adoptions=_LOCAL_ADOPTIONS,
    read_inventory=_read_legacy_inventory,
    disabled=(
        read_coding_first_b_disabled_only_acceptance,
        bootstrap_coding_accepted_disabled_only_product_plugins,
    ),
    builtin=(
        read_coding_first_b_builtin_only_acceptance,
        adopt_coding_first_b_builtin_only,
    ),
    removed=(
        read_coding_first_b_removed_local_acceptance,
        adopt_coding_first_b_removed_local,
    ),
    bootstrap=bootstrap_coding_builtin_product_plugins,
    default_local_kind="skill",
    removals_pending="Coding old local removals need explicit adoption or retry",
    pre_adoption_removals_pending=(
        "Coding old local removals need explicit adoption before active locals"
    ),
    sources_pending="Coding old local Skills need explicit adoption or retry",
)
replay_coding_posix_legacy_product_cutover = _PRODUCT_REPLAY.replay


__all__ = [
    "CodingLegacyLocalDataAdoptionV1",
    "CodingLegacyLocalSkillAdoptionV1",
    "adopt_coding_legacy_local_data_review",
]
