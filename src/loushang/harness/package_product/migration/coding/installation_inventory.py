"""Bind the Coding Package policy to the authenticated legacy inventory reader."""

from __future__ import annotations

from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product.migration.coding.desired_evidence import (
    CodingLegacyDesiredError,
)
from loushang.harness.package_product.migration.coding.instance_evidence import (
    CodingLegacyInstanceEvidenceError,
)
from loushang.harness.package_product.migration.coding.lock_evidence import (
    CodingLegacyLockError,
)
from loushang.harness.package_product.migration.coding.operation_evidence import (
    CodingLegacyOperationEvidenceError,
)
from loushang.harness.package_product.migration.coding.records import (
    _MAX_REMOVAL_BINDINGS as _MAX_REMOVAL_BINDINGS,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyBuiltinIntentV1 as CodingLegacyBuiltinIntentV1,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyInstalledState as CodingLegacyInstalledState,
)
from loushang.harness.package_product.migration.coding.records import (
    CodingLegacyInventoryError as CodingLegacyInventoryError,
)
from loushang.harness.package_product.migration.coding.snapshot_member import (
    CodingFencedEpochRuntime,
    _snapshot_reader,
)
from loushang.harness.package_product.migration.coding.source_snapshot import (
    _BUILTINS as _BUILTINS,
)
from loushang.harness.package_product.migration.evidence import LegacyInventoryEvidence
from loushang.harness.package_product.migration.inventory import LegacyInventoryReader
from loushang.harness.sdk_surface import _restore_module_identities


def _read_legacy_inventory(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: CodingFencedEpochRuntime,
) -> LegacyInventoryEvidence:
    reader = _snapshot_reader(lifecycle, epoch_runtime, require_current=True)
    return _legacy_inventory_reader(lifecycle).read(reader)


def _legacy_inventory_reader(
    lifecycle: CodingPluginLifecycleStateLayout,
) -> LegacyInventoryReader:
    return LegacyInventoryReader(
        layout=lifecycle,
        product_id="coding",
        builtin_ids=_BUILTINS,
        inventory_error=CodingLegacyInventoryError,
        lock_error=CodingLegacyLockError,
        desired_error=CodingLegacyDesiredError,
        operation_error=CodingLegacyOperationEvidenceError,
        instance_error=CodingLegacyInstanceEvidenceError,
        label="Coding",
    )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_legacy_installation_inventory"
)
