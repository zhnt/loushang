"""Bind the Coding Package policy to the authenticated legacy inventory reader."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._legacy_inventory import (
    LegacyInventoryEvidence,
    LegacyInventoryReader,
)

from .legacy_desired_evidence import (
    CodingLegacyDesiredError,
)
from .legacy_instance_evidence import CodingLegacyInstanceEvidenceError
from .legacy_lock_evidence import (
    CodingLegacyLockError,
)
from .legacy_operation_evidence import (
    CodingLegacyOperationEvidenceError,
)
from .legacy_snapshot_member import (
    CodingFencedEpochRuntime,
    _snapshot_reader,
)
from .source_snapshot import _BUILTINS as _BUILTINS

_MAX_REMOVAL_BINDINGS = 16
CodingLegacyInstalledState = Literal["installed_disabled", "installed_enabled"]


class CodingLegacyInventoryError(ValueError):
    """Old lock and desired authorities cannot be reconciled exactly."""


@dataclass(frozen=True, slots=True)
class CodingLegacyBuiltinIntentV1:
    plugin_id: str
    desired_state: CodingLegacyInstalledState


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
