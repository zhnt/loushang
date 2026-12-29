"""Rows consulted by source validation during an instance import."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

from loushang.harness.plugin_management._instance.records import (
    PluginInstanceActivationV1,
    PluginInstanceLeaseFamilyReleaseV1,
    PluginInstanceLeaseFamilyV1,
    PluginInstanceRetirementCompletionV1,
    PluginInstanceRevocationV1,
    PluginInstanceRuntimeEventV1,
    PluginInstanceRuntimeState,
)
from loushang.harness.plugin_management.state.retirement import PluginRetirementIntentV1
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef
from loushang.harness.sdk_surface import _restore_module_identities


@dataclass(slots=True)
class _MutableInstance:
    activation: PluginInstanceActivationV1
    state: PluginInstanceRuntimeState
    retirement_intent: PluginRetirementIntentV1 | None
    revocation: PluginInstanceRevocationV1 | None
    completion: PluginInstanceRetirementCompletionV1 | None
    open_family_ids: set[str]


@dataclass(slots=True)
class _MutableFamily:
    family: PluginInstanceLeaseFamilyV1
    release: PluginInstanceLeaseFamilyReleaseV1 | None


class _SourceRows(Protocol):
    @property
    def instances(self) -> Mapping[PluginInstanceRevisionRef, _MutableInstance]: ...

    @property
    def families(self) -> Mapping[str, _MutableFamily]: ...


@dataclass(slots=True)
class _PageRows:
    """Hold references to final rows, including restored parents and releases."""

    instances: dict[PluginInstanceRevisionRef, _MutableInstance] = field(
        default_factory=dict
    )
    families: dict[str, _MutableFamily] = field(default_factory=dict)

    def include(self, state: _SourceRows, event: PluginInstanceRuntimeEventV1) -> None:
        if event.family is not None:
            family = event.family
            if family.parent_family_id is not None:
                parent = family.parent_family_id
                self.families[parent] = state.families[parent]
            self.families[family.family_id] = state.families[family.family_id]
        elif event.release is not None:
            key = event.release.family_id
            self.families[key] = state.families[key]
        else:
            change = (
                event.activation
                or event.retirement_intent
                or event.revocation
                or event.completion
            )
            if change is None:
                raise ValueError("Unknown instance source obligation")
            ref = change.instance_revision_ref
            self.instances[ref] = state.instances[ref]
            if event.activation is not None:
                key = event.activation.direct_host_family.family_id
                self.families[key] = state.families[key]


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management._instance_page"
)
