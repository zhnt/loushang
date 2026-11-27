"""Reacquire one installed legacy Source selected by the first-B snapshot."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)

from .legacy_installation_inventory import (
    CodingLegacyInstallationInventoryEvidenceV1,
    CodingLegacyLocalInstallationV1,
    _project_inventory_evidence,
)
from .legacy_installation_inventory import (
    CodingLegacyInventoryError as CodingLegacyInventoryError,
)
from .legacy_local_wheel import (
    CodingLegacyLocalWheelCandidateV1,
)
from .legacy_review import _LOCAL_REVIEWS


@dataclass(frozen=True, slots=True)
class CodingLegacyReacquiredInstallationV1:
    """Inert review payload; this is not approval or a Product publication."""

    inventory_evidence: CodingLegacyInstallationInventoryEvidenceV1
    installation: CodingLegacyLocalInstallationV1
    wheel: CodingLegacyLocalWheelCandidateV1


def reacquire_coding_legacy_installed_local_source(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: PackageProductPosixFencedRuntimeOwner,
    *,
    plugin_id: str,
) -> CodingLegacyReacquiredInstallationV1:
    """Fetch the live original Source for one exact installed old revision.

    The old Store snapshot corroborates selection but never supplies bytes for
    the Wheel. An operator approval and Product transaction remain separate.
    """

    evidence, position, wheel = _LOCAL_REVIEWS.reacquire(
        lifecycle, epoch_runtime, plugin_id=plugin_id
    )
    inventory = _project_inventory_evidence(evidence)
    return CodingLegacyReacquiredInstallationV1(
        inventory,
        inventory.inventory.active_local[position],
        CodingLegacyLocalWheelCandidateV1._from_capture(wheel),
    )


__all__ = [
    "CodingLegacyReacquiredInstallationV1",
    "reacquire_coding_legacy_installed_local_source",
]
