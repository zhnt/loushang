"""Immutable instance views built from validated replay rows."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.plugin_management._instance.page import (
    _MutableInstance,
)
from loushang.harness.plugin_management._instance.records import (
    PluginInstanceActivationV1,
    PluginInstanceLeaseFamilyV1,
    PluginInstanceRetirementCompletionV1,
    PluginInstanceRevocationV1,
    PluginInstanceRuntimeState,
)
from loushang.harness.plugin_management._instance.replay import (
    _ReplayedInstanceRuntime,
)
from loushang.harness.plugin_management.model.records import (
    PluginInstallationKeyV1,
    PluginPackageRevisionRefV1,
)
from loushang.harness.plugin_management.state.retirement import (
    PluginRetirementIntentV1,
)
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef
from loushang.harness.sdk_surface import _restore_module_identities


@dataclass(frozen=True, slots=True)
class PluginInstanceRuntimeSnapshotV1:
    installation_key: PluginInstallationKeyV1
    instance_revision_ref: PluginInstanceRevisionRef
    package_revision: PluginPackageRevisionRefV1
    activation: PluginInstanceActivationV1
    state: PluginInstanceRuntimeState
    retirement_intent: PluginRetirementIntentV1 | None
    revocation: PluginInstanceRevocationV1 | None
    completion: PluginInstanceRetirementCompletionV1 | None
    open_family_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if (
            self.activation.installation_key != self.installation_key
            or self.activation.instance_revision_ref != self.instance_revision_ref
            or self.activation.package_revision != self.package_revision
        ):
            raise ValueError("Plugin Instance runtime activation does not match")
        if self.open_family_ids != tuple(sorted(self.open_family_ids)) or len(
            self.open_family_ids
        ) != len(set(self.open_family_ids)):
            raise ValueError(
                "Plugin Instance open family ids must be sorted and unique"
            )
        if self.state == "ACTIVE":
            if any(
                item is not None
                for item in (
                    self.retirement_intent,
                    self.revocation,
                    self.completion,
                )
            ):
                raise ValueError("ACTIVE Plugin Instance has terminal evidence")
        elif self.state == "DRAINING":
            if (
                self.retirement_intent is None
                or self.revocation is not None
                or self.completion is not None
            ):
                raise ValueError("DRAINING Plugin Instance evidence is incomplete")
        elif self.state == "REVOKING":
            if self.revocation is None or self.completion is not None:
                raise ValueError("REVOKING Plugin Instance evidence is incomplete")
        elif self.state == "RETIRED":
            if self.completion is None or self.open_family_ids:
                raise ValueError("RETIRED Plugin Instance evidence is incomplete")
            if self.completion.completion_kind == "graceful" and (
                self.retirement_intent is None or self.revocation is not None
            ):
                raise ValueError(
                    "Graceful retirement requires an intent without revocation"
                )
            if (
                self.completion.completion_kind == "security"
                and self.revocation is None
            ):
                raise ValueError("Security retirement requires a revocation")
        else:
            raise ValueError("Unsupported Plugin Instance runtime state")

    @property
    def open_lease_count(self) -> int:
        return len(self.open_family_ids)


@dataclass(frozen=True, slots=True)
class PluginInstanceRuntimeInventorySnapshotV1:
    journal_revision: int
    instances: tuple[PluginInstanceRuntimeSnapshotV1, ...]
    open_families: tuple[PluginInstanceLeaseFamilyV1, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.journal_revision, int)
            or isinstance(self.journal_revision, bool)
            or self.journal_revision < 0
        ):
            raise ValueError("Plugin Instance runtime revision must be non-negative")
        if self.instances != tuple(
            sorted(self.instances, key=_instance_snapshot_sort_key)
        ):
            raise ValueError("Plugin Instance runtime snapshots must be sorted")
        refs = tuple(item.instance_revision_ref for item in self.instances)
        if len(refs) != len(set(refs)):
            raise ValueError("Plugin Instance runtime snapshots must be unique")
        if self.open_families != tuple(
            sorted(self.open_families, key=lambda item: item.family_id)
        ):
            raise ValueError("Open Plugin Instance families must be sorted")
        family_ids = tuple(item.family_id for item in self.open_families)
        if len(family_ids) != len(set(family_ids)):
            raise ValueError("Open Plugin Instance families must be unique")
        expected_membership: dict[PluginInstanceRevisionRef, set[str]] = {}
        for family in self.open_families:
            for member in family.members:
                expected_membership.setdefault(member.instance_revision_ref, set()).add(
                    family.family_id
                )
        for instance in self.instances:
            if instance.open_family_ids != tuple(
                sorted(expected_membership.get(instance.instance_revision_ref, set()))
            ):
                raise ValueError("Plugin Instance family membership is inconsistent")
        if set(expected_membership) - set(refs):
            raise ValueError("Open family references an unknown Plugin Instance")

    def instance(
        self,
        instance_revision_ref: PluginInstanceRevisionRef,
    ) -> PluginInstanceRuntimeSnapshotV1 | None:
        for instance in self.instances:
            if instance.instance_revision_ref == instance_revision_ref:
                return instance
        return None

    def family(self, family_id: str) -> PluginInstanceLeaseFamilyV1 | None:
        for family in self.open_families:
            if family.family_id == family_id:
                return family
        return None


def _snapshot_inventory(
    replayed: _ReplayedInstanceRuntime,
) -> PluginInstanceRuntimeInventorySnapshotV1:
    return PluginInstanceRuntimeInventorySnapshotV1(
        journal_revision=replayed.revision,
        instances=tuple(
            sorted(
                (
                    _snapshot_instance(current)
                    for current in replayed.instances.values()
                ),
                key=_instance_snapshot_sort_key,
            )
        ),
        open_families=tuple(
            sorted(
                (
                    current.family
                    for current in replayed.families.values()
                    if current.release is None
                ),
                key=lambda item: item.family_id,
            )
        ),
    )


def _snapshot_instance(
    current: _MutableInstance,
) -> PluginInstanceRuntimeSnapshotV1:
    activation = current.activation
    return PluginInstanceRuntimeSnapshotV1(
        installation_key=activation.installation_key,
        instance_revision_ref=activation.instance_revision_ref,
        package_revision=activation.package_revision,
        activation=activation,
        state=current.state,
        retirement_intent=current.retirement_intent,
        revocation=current.revocation,
        completion=current.completion,
        open_family_ids=tuple(sorted(current.open_family_ids)),
    )


def _instance_snapshot_sort_key(
    instance: PluginInstanceRuntimeSnapshotV1,
) -> tuple[PluginInstallationKeyV1, str, int]:
    ref = instance.instance_revision_ref
    return instance.installation_key, ref.instance_id, ref.revision


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.instance_runtime"
)
