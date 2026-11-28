"""Read and verify the bounded legacy local data set around the first fence."""

from __future__ import annotations

import json
import zipfile
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Generic, TypeVar

from loushang.harness.plugin_authoring.resource_item import (
    _inspect_legacy_local_data_wheel,
)
from loushang.harness.plugin_management.journal_codecs import (
    PluginDesiredStateJournalTransition,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)

from ._legacy_binding_evidence import (
    LEGACY_BINDING_LOCK_NAME,
    LegacyLocalBindingEvidence,
)
from ._legacy_inventory import (
    LegacyInventoryEvidence,
    LegacyInventoryFacts,
    LegacyInventoryReader,
    LegacyReviewPreparation,
    reacquire_legacy_bound_wheel,
    reacquire_legacy_inventory_source,
    read_legacy_lock_and_desired,
)
from ._legacy_local_migration import _LegacyResourceKind, _LegacySourceProjection
from ._legacy_management_evidence import (
    read_settled_management_history,
    require_empty_lock_markers,
)
from ._legacy_runtime import (
    LegacyPluginLifecycleLayout,
    _FencedRuntime,
    _LegacyFirstSnapshot,
    guard_legacy_snapshot_admission,
    require_legacy_snapshot_members,
)

_PACKAGE_LOCK_MARKER = "package-lock.json.lock"
_LayoutT = TypeVar("_LayoutT", bound=LegacyPluginLifecycleLayout)


@dataclass(frozen=True, slots=True)
class LegacyDataSnapshotAdmission(Generic[_LayoutT]):
    """Bind pre-fence verification and later reopen to one Product policy."""

    source_projection: _LegacySourceProjection
    maximum_bindings: int
    inventory_reader: Callable[[_LayoutT], LegacyInventoryReader]
    open_snapshot: Callable[[_LayoutT, _FencedRuntime], _LegacyFirstSnapshot]
    label: str
    refusal_codes: Mapping[_LegacyResourceKind, str]

    def admit(
        self,
        lifecycle: _LayoutT,
        prepared: LegacyReviewPreparation,
        snapshot: PackageEpochCutoverSnapshotReceiptV1,
        *,
        plugin_id: str,
        resource_kind: _LegacyResourceKind,
    ) -> None:
        """Prove the complete old local set before the first Product fence."""
        if not isinstance(snapshot, PackageEpochCutoverSnapshotReceiptV1):
            raise TypeError("Package snapshot receipt is required")
        if not isinstance(plugin_id, str) or not plugin_id:
            raise ValueError(f"{self.label} legacy Plugin identity is required")
        self._require_resource_kind(resource_kind)
        with guard_legacy_snapshot_admission(
            f"{self.label} legacy data snapshot cannot be admitted before first fence",
            code=self.refusal_codes[resource_kind],
            extra_errors=(KeyError, zipfile.BadZipFile),
        ):
            self._admit_before_fence(
                lifecycle, prepared, snapshot, plugin_id=plugin_id, resource_kind=resource_kind,
            )

    def _admit_before_fence(
        self,
        lifecycle: _LayoutT,
        prepared: LegacyReviewPreparation,
        snapshot: PackageEpochCutoverSnapshotReceiptV1,
        *,
        plugin_id: str,
        resource_kind: _LegacyResourceKind,
    ) -> None:
        inventory_reader = self.inventory_reader(lifecycle)
        owner = prepared.owner
        has_legacy_state = prepared.legacy_classification.kind == "legacy_state"
        legacy_package_root = lifecycle.package_root
        receipt = snapshot.receipt_id
        evidence = owner.snapshot(receipt)
        shape_error = ValueError("Legacy Skill snapshot shape is unsupported")
        if evidence is None or evidence.snapshot != snapshot or not has_legacy_state:
            raise shape_error
        members = partial(owner.list_domain_members, receipt)
        require_legacy_snapshot_members(members, self._expected(), error=shape_error)
        lock_members = members(domain="lock_history") or ()
        instance_members = members(domain="instance_state") or ()
        has_operations = inventory_reader.classify_members(
            members(domain="desired_state") or (),
            instance_members,
            lock_members,
            has_binding=True,
        )
        read = partial(owner.read_regular_member, receipt)
        if _PACKAGE_LOCK_MARKER in lock_members:
            require_empty_lock_markers(
                read,
                (("lock_history", _PACKAGE_LOCK_MARKER),),
                error_type=ValueError,
                message="Legacy Package lock changed",
            )
        source_raw = read(
            domain="source_configuration", member_name=self.source_projection.projection_name
        )
        lock_raw, desired_raw = read_legacy_lock_and_desired(read, bounded=False)
        if source_raw is None or lock_raw is None or desired_raw is None:
            raise ValueError("Legacy Skill snapshot members are incomplete")
        source = json.loads(source_raw)
        bindings = inventory_reader.decode_binding_heads(lock_raw)
        desired, _, transitions = inventory_reader.decode_desired(desired_raw)
        if has_operations:
            read_settled_management_history(
                read,
                paths=inventory_reader.management_paths,
                instance_members=instance_members,
                desired_snapshot=desired,
                desired_transitions=transitions,
                error_type=ValueError,
                missing_messages=(
                    "Legacy management operation journal is missing",
                    "Legacy retirement journals are missing",
                    "Legacy Instance evidence is missing",
                ),
                operation_error=inventory_reader.operation_error,
                operation_label=f"{inventory_reader.label} old",
                instance_error=inventory_reader.instance_error,
                lock_changed_message="Legacy management lock changed",
            )
        inventory = inventory_reader.classify(bindings, desired)
        self._require_configured_sources(
            inventory_reader,
            inventory,
            self._removed_ids(inventory_reader, inventory, bindings, transitions)
            if inventory.unselected_source_identities
            else frozenset(),
            source,
            plugin_id,
            before_fence=True,
        )
        _verify_legacy_data_wheels(
            inventory,
            legacy_package_root=legacy_package_root,
            plugin_id=plugin_id,
            required_kind=resource_kind,
        )

    def require_frozen_sources(
        self, lifecycle: _LayoutT, epoch_runtime: _FencedRuntime, *, plugin_id: str,
    ) -> None:
        """Verify only frozen evidence when a prior acceptance is reopened."""
        reader = self.open_snapshot(lifecycle, epoch_runtime)
        self._read_frozen_sources(self.inventory_reader(lifecycle), reader, plugin_id)

    def _read_frozen_sources(
        self, inventory_reader: LegacyInventoryReader, reader: _LegacyFirstSnapshot,
        plugin_id: str,
    ) -> LegacyInventoryEvidence:
        """Verify first-fence evidence for a reopen without accessing live bytes."""
        members = reader.list_members
        require_legacy_snapshot_members(
            members,
            self._expected(),
            error=ValueError(
                f"{inventory_reader.label} first-B local Skill snapshot is unsupported"
            ),
        )
        inventory_reader.classify_members(
            members(domain="desired_state"),
            members(domain="instance_state"),
            members(domain="lock_history"),
            has_binding=True,
        )
        read = reader.read_member
        source_raw = read(
            domain="source_configuration",
            member_name=self.source_projection.projection_name,
            maximum_bytes=2 * 1024 * 1024,
        )
        if source_raw is None:
            raise ValueError(
                f"{inventory_reader.label} first-B Source configuration is missing"
            )
        source = json.loads(source_raw)
        reader.runtime.assert_current()
        evidence = inventory_reader.read(reader)
        inventory = evidence.inventory
        removed_ids: frozenset[str] = frozenset()
        if inventory.unselected_source_identities:
            reader.assert_snapshot_current(evidence.snapshot_receipt_id)
            removed_ids = self._removed_ids(
                inventory_reader, inventory, evidence.binding_heads, evidence.desired_transitions
            )
        self._require_configured_sources(
            inventory_reader, inventory, removed_ids, source, plugin_id, before_fence=False
        )
        reader.runtime.assert_current()
        return evidence

    def require_live_source(
        self,
        lifecycle: _LayoutT,
        epoch_runtime: _FencedRuntime,
        *,
        plugin_id: str,
        resource_kind: _LegacyResourceKind,
    ) -> None:
        """Admit an exact live Resource against the already verified frozen selection."""
        self._require_resource_kind(resource_kind)
        reader = self.open_snapshot(lifecycle, epoch_runtime)
        inventory_reader = self.inventory_reader(lifecycle)
        legacy_package_root = lifecycle.package_root
        evidence = self._read_frozen_sources(inventory_reader, reader, plugin_id)
        if not isinstance(plugin_id, str) or not plugin_id:
            raise ValueError(f"{inventory_reader.label} legacy Plugin identity is required")
        reader.assert_snapshot_current(evidence.snapshot_receipt_id)
        _, _, wheel = reacquire_legacy_inventory_source(
            evidence,
            partial(inventory_reader.read, reader),
            reader.runtime,
            legacy_package_root=legacy_package_root,
            plugin_id=plugin_id,
            error_type=inventory_reader.inventory_error,
            label=inventory_reader.label,
        )
        inspected_kind, _ = _inspect_legacy_local_data_wheel(wheel)
        if inspected_kind != resource_kind:
            raise ValueError("Legacy data Resource type changed")
        reader.runtime.assert_current()

    def _require_resource_kind(self, resource_kind: _LegacyResourceKind) -> None:
        if resource_kind not in self.refusal_codes:
            raise ValueError("Unsupported legacy Resource type")

    def _require_configured_sources(
        self,
        inventory_reader: LegacyInventoryReader,
        inventory: LegacyInventoryFacts[LegacyLocalBindingEvidence],
        removed_ids: frozenset[str],
        source: object,
        plugin_id: str,
        *,
        before_fence: bool,
    ) -> None:
        active = inventory.active_local
        removable_ids = inventory_reader.builtin_ids | removed_ids
        if (
            not 0 < len(active) <= self.source_projection.maximum_local_sources
            or plugin_id not in {binding.plugin_id for binding, _, _ in active}
            or any(plugin not in removable_ids for plugin in inventory.removed_plugin_ids)
        ):
            message = (
                "Legacy data Installation set is unsupported"
                if before_fence
                else f"{inventory_reader.label} first-B Installation set is unsupported"
            )
            raise ValueError(message)
        identities = inventory.active_source_identities()
        if before_fence and not identities[0].startswith("local:/"):
            raise ValueError("Legacy Skill Source is not local")
        self.source_projection.index_configured_local_sources(source, identities)

    def _expected(self) -> dict[str, tuple[str, ...]]:
        return {
            "binding_history": (LEGACY_BINDING_LOCK_NAME,),
            "source_configuration": (self.source_projection.projection_name,),
            "enablement_state": (),
        }

    def _removed_ids(
        self,
        inventory_reader: LegacyInventoryReader,
        inventory: LegacyInventoryFacts[LegacyLocalBindingEvidence],
        bindings: tuple[LegacyLocalBindingEvidence, ...],
        transitions: tuple[PluginDesiredStateJournalTransition, ...],
    ) -> frozenset[str]:
        return frozenset(
            item.binding.plugin_id
            for item in inventory_reader.prove_removals(
                bindings, transitions, inventory,
                maximum_bindings=self.maximum_bindings,
            )
        )


def _verify_legacy_data_wheels(
    inventory: LegacyInventoryFacts[LegacyLocalBindingEvidence],
    *,
    legacy_package_root: Path,
    plugin_id: str,
    required_kind: str,
) -> None:
    names: set[tuple[str, str]] = set()
    for binding, _, _ in inventory.active_local:
        if not binding.source_identity.startswith("local:/"):
            raise ValueError("Legacy Skill Source is not local")
        wheel = reacquire_legacy_bound_wheel(
            binding,
            legacy_package_root=legacy_package_root,
            staging_prefix="loushang-legacy-pre-fence-",
        )
        identity = _inspect_legacy_local_data_wheel(wheel)
        if binding.plugin_id == plugin_id and identity[0] != required_kind:
            raise ValueError("Legacy data Resource type changed")
        if identity in names:
            raise ValueError("Legacy data names conflict across Installations")
        names.add(identity)
