"""Mutable replay controls and source evidence scoped to an instance import."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property

from loushang.harness.journal._lookup import GrowthVerification, JournalIndex
from loushang.harness.plugin_management._instance.identity import _ref_key
from loushang.harness.plugin_management._instance.page import (
    _MutableFamily,
    _MutableInstance,
)
from loushang.harness.plugin_management._instance.records import (
    PluginInstanceActivationV1,
    PluginInstanceRetirementCompletionV1,
    PluginInstanceRevocationV1,
    PluginInstanceRuntimeEventV1,
)
from loushang.harness.plugin_management.model.journal_codecs import (
    PluginDesiredStateJournalTransition,
)
from loushang.harness.plugin_management.model.records import PluginInstallationKeyV1
from loushang.harness.plugin_management.state.ledger import PluginDesiredStateSnapshotV1
from loushang.harness.plugin_management.state.retirement import (
    PluginRetirementIntentSnapshotV1,
    PluginRetirementIntentV1,
)
from loushang.harness.plugin_management.state.retirement_sets import (
    PluginRetirementSetInventorySnapshotV1,
    PluginRetirementSetSnapshotV1,
)
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef


@dataclass(slots=True)
class _ReplayedInstanceRuntime:
    events: list[PluginInstanceRuntimeEventV1]
    instances: dict[PluginInstanceRevisionRef, _MutableInstance]
    families: dict[str, _MutableFamily]
    operation_events: dict[str, PluginInstanceRuntimeEventV1]
    idempotency_events: dict[str, PluginInstanceRuntimeEventV1]
    activation_ids: dict[str, PluginInstanceActivationV1]
    revocation_ids: dict[str, PluginInstanceRevocationV1]
    completion_ids: dict[str, PluginInstanceRetirementCompletionV1]
    open_children: dict[str, set[str]] = field(default_factory=dict)
    active_installations: set[PluginInstallationKeyV1] = field(default_factory=set)

    # Only a management projection has this handle. Its event list omits
    # ordinary leases, so use the original revision and the two-key index.
    lookup: JournalIndex | None = None

    @property
    def revision(self) -> int:
        return self.lookup.revision if self.lookup is not None else len(self.events)

    def include_holders(self, ref: PluginInstanceRevisionRef) -> None:
        if self.lookup is not None and ref in self.instances:
            self.instances[ref].open_family_ids.update(
                self.lookup.get("member", _ref_key(ref))
            )


@dataclass(frozen=True)
class _SourceEvidence:
    desired_snapshot: PluginDesiredStateSnapshotV1
    desired_transitions: tuple[PluginDesiredStateJournalTransition, ...]
    retirement_intents: PluginRetirementIntentSnapshotV1
    retirement_sets: PluginRetirementSetInventorySnapshotV1

    @cached_property
    def revisions(self) -> dict[PluginInstallationKeyV1, list[int]]:
        positions: dict[PluginInstallationKeyV1, list[int]] = {}
        for position, transition in enumerate(self.desired_transitions, start=1):
            positions.setdefault(transition.mutation.installation_key, []).append(
                position
            )
        return positions

    @cached_property
    def intents(self) -> dict[str, PluginRetirementIntentV1]:
        return {item.retirement_id: item for item in self.retirement_intents.intents}

    @cached_property
    def sets(self) -> dict[str, PluginRetirementSetSnapshotV1]:
        return {item.intent.retirement_id: item for item in self.retirement_sets.sets}


@dataclass(slots=True)
class _InstanceImport(GrowthVerification):
    # Scoped to one explicit import. A standalone page always reloads.
    stamp: str | None = None
    sources: _SourceEvidence | None = None
    controls: _ReplayedInstanceRuntime | None = None
    position: tuple[int, int] | None = None
