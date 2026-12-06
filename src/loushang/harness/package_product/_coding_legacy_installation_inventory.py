"""Bind the Coding Package policy to the authenticated legacy inventory reader."""

from __future__ import annotations

from loushang.harness.package_product._coding_legacy_desired_evidence import (
    CodingLegacyDesiredError,
)
from loushang.harness.package_product._coding_legacy_instance_evidence import (
    CodingLegacyInstanceEvidenceError,
)
from loushang.harness.package_product._coding_legacy_lock_evidence import (
    CodingLegacyLockError,
)
from loushang.harness.package_product._coding_legacy_operation_evidence import (
    CodingLegacyOperationEvidenceError,
)
from loushang.harness.package_product._coding_legacy_records import (
    _MAX_REMOVAL_BINDINGS as _MAX_REMOVAL_BINDINGS,
)
from loushang.harness.package_product._coding_legacy_records import (
    CodingLegacyBuiltinIntentV1 as CodingLegacyBuiltinIntentV1,
)
from loushang.harness.package_product._coding_legacy_records import (
    CodingLegacyInstalledState as CodingLegacyInstalledState,
)
from loushang.harness.package_product._coding_legacy_records import (
    CodingLegacyInventoryError as CodingLegacyInventoryError,
)
from loushang.harness.package_product._coding_legacy_snapshot_member import (
    CodingFencedEpochRuntime,
    _snapshot_reader,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._coding_source_snapshot import (
    _BUILTINS as _BUILTINS,
)
from loushang.harness.package_product._legacy_inventory import (
    LegacyInventoryEvidence,
    LegacyInventoryReader,
)
from loushang.harness.sdk_surface import _restore_identity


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


_seen_exports: set[int] = set()
for _export in (
    _read_legacy_inventory,
    _legacy_inventory_reader,
):
    _restore_identity(_export, __name__, "loushang.coding.package_legacy_installation_inventory", _seen_exports)
