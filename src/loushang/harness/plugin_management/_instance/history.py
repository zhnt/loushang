"""Instance event transitions and source validation shared by full and paged replay."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterator
from pathlib import Path

from loushang.harness.journal._lookup import (
    decode_index_record,
)
from loushang.harness.plugin_management._instance.errors import (
    _corrupt,
)
from loushang.harness.plugin_management._instance.identity import (
    _event_operation_identity,
)
from loushang.harness.plugin_management._instance.page import (
    _MutableFamily,
    _MutableInstance,
    _SourceRows,
)
from loushang.harness.plugin_management._instance.records import (
    PluginInstanceActivationV1,
    PluginInstanceLeaseFamilyV1,
    PluginInstanceRuntimeEventV1,
)
from loushang.harness.plugin_management._instance.replay import (
    _ReplayedInstanceRuntime,
    _SourceEvidence,
)
from loushang.harness.plugin_management.model.journal_codecs import (
    PluginDesiredStateJournalTransition,
)
from loushang.harness.plugin_management.model.records import (
    PluginDesiredSelectionV1,
    PluginInstallationKeyV1,
    PluginInstallationStateV1,
    PluginPackageRevisionRefV1,
)
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef


def _empty_replay() -> _ReplayedInstanceRuntime:
    return _ReplayedInstanceRuntime(
        events=[],
        instances={},
        families={},
        operation_events={},
        idempotency_events={},
        activation_ids={},
        revocation_ids={},
        completion_ids={},
    )


def _replay(
    events: tuple[PluginInstanceRuntimeEventV1, ...],
    *,
    path: Path,
) -> _ReplayedInstanceRuntime:
    replayed = _empty_replay()
    for event in events:
        _apply_event(replayed, event, path=path)
    return replayed


def _validate_instance_sources(
    replayed: _SourceRows,
    sources: _SourceEvidence,
    *,
    path: Path,
    admissions: Iterator[tuple[str, int]] | None = None,
) -> None:
    if sources.desired_snapshot.inventory_revision != len(sources.desired_transitions):
        raise _corrupt(path, "Desired-state snapshot and transitions are inconsistent")
    # Build once per legacy import. A family refers to a global revision,
    # which may have advanced due to changes to unrelated installations.
    revisions = sources.revisions
    intents = sources.intents
    sets = sources.sets
    for current in replayed.instances.values():
        activation = current.activation
        try:
            selection = _desired_selection_at(
                sources.desired_transitions,
                revisions,
                revision=activation.source_inventory_revision,
                installation_key=activation.installation_key,
            )
        except ValueError as exc:
            raise _corrupt(
                path, "Plugin Instance activation source revision is invalid"
            ) from exc
        if not _selection_matches_activation(selection, activation):
            raise _corrupt(
                path, "Plugin Instance activation is absent from desired-state history"
            )
        if current.retirement_intent is not None:
            intent = current.retirement_intent
            retirement_set = sets.get(intent.retirement_id)
            if (
                intents.get(intent.retirement_id) != intent
                or retirement_set is None
                or retirement_set.intent != intent
            ):
                raise _corrupt(
                    path, "Plugin Instance drain contradicts retirement evidence"
                )
        if (
            current.completion is not None
            and current.completion.completion_kind == "graceful"
        ):
            retirement_set = sets.get(current.completion.coordination_id)
            if retirement_set is None or retirement_set.state != "succeeded":
                raise _corrupt(
                    path, "Retired Plugin Instance lacks successful owner evidence"
                )
    if admissions is not None:
        for encoded, revision in admissions:
            ref = PluginInstanceRevisionRef.from_dict(decode_index_record(encoded))
            activation = replayed.instances[ref].activation
            try:
                selected = _desired_selection_at(
                    sources.desired_transitions,
                    revisions,
                    revision=revision,
                    installation_key=activation.installation_key,
                )
            except ValueError as exc:
                raise _corrupt(
                    path, "Plugin Instance family source revision is invalid"
                ) from exc
            if not _selection_matches_activation(selected, activation):
                raise _corrupt(
                    path, "Plugin Instance family is absent from desired-state history"
                )
    for mutable_family in replayed.families.values():
        family = mutable_family.family
        if family.lease_kind == "agent_membership":
            continue
        source_revision = family.source_inventory_revision
        if source_revision is None:
            raise _corrupt(
                path, "Root Plugin Instance family lacks desired-state revision"
            )
        for member in family.members:
            try:
                selection = _desired_selection_at(
                    sources.desired_transitions,
                    revisions,
                    revision=source_revision,
                    installation_key=member.installation_key,
                )
            except ValueError as exc:
                raise _corrupt(
                    path, "Plugin Instance family source revision is invalid"
                ) from exc
            if (
                selection.desired_state != "installed_enabled"
                or selection.instance_revision_ref != member.instance_revision_ref
                or selection.package_revision != member.package_revision
            ):
                raise _corrupt(
                    path, "Plugin Instance family is absent from desired-state history"
                )


def _apply_event(
    replayed: _ReplayedInstanceRuntime,
    event: PluginInstanceRuntimeEventV1,
    *,
    path: Path,
    expected_revision: int | None = None,
) -> None:
    if expected_revision is None:
        expected_revision = len(replayed.events) + 1
    if event.journal_revision != expected_revision:
        raise _corrupt(path, "Plugin Instance runtime revision is not contiguous")
    operation_identity = _event_operation_identity(event)
    if operation_identity is not None:
        operation_id, idempotency_key = operation_identity
        if operation_id in replayed.operation_events:
            raise _corrupt(path, "Plugin Instance operation id is duplicated")
        if idempotency_key in replayed.idempotency_events:
            raise _corrupt(path, "Plugin Instance idempotency key is duplicated")

    if event.event_kind == "activated":
        activation = event.activation
        if activation is None:
            raise _corrupt(path, "Plugin Instance activation payload is missing")
        instance_ref = activation.instance_revision_ref
        direct_family = activation.direct_host_family
        if instance_ref in replayed.instances:
            raise _corrupt(path, "Plugin Instance Revision was activated twice")
        if activation.activation_id in replayed.activation_ids:
            raise _corrupt(path, "Plugin Instance activation id is duplicated")
        if direct_family.family_id in replayed.families:
            raise _corrupt(path, "Plugin Instance lease family id is duplicated")
        if activation.installation_key in replayed.active_installations:
            raise _corrupt(path, "Plugin Installation has two ACTIVE revisions")
        replayed.active_installations.add(activation.installation_key)
        replayed.instances[instance_ref] = _MutableInstance(
            activation=activation,
            state="ACTIVE",
            retirement_intent=None,
            revocation=None,
            completion=None,
            open_family_ids={direct_family.family_id},
        )
        replayed.families[direct_family.family_id] = _MutableFamily(
            family=direct_family,
            release=None,
        )
        replayed.activation_ids[activation.activation_id] = activation
    elif event.event_kind == "family_acquired":
        acquired_family = event.family
        if acquired_family is None:
            raise _corrupt(path, "Plugin Instance family payload is missing")
        if acquired_family.lease_kind == "direct_host":
            raise _corrupt(path, "Direct-host family exists outside activation")
        if acquired_family.family_id in replayed.families:
            raise _corrupt(path, "Plugin Instance lease family id is duplicated")
        if acquired_family.lease_kind == "agent_membership":
            parent_id = acquired_family.parent_family_id
            parent = None if parent_id is None else replayed.families.get(parent_id)
            if (
                parent is None
                or parent.release is not None
                or parent.family.lease_kind
                not in {"session_membership", "agent_membership"}
                or _family_subjects(parent.family) != _family_subjects(acquired_family)
            ):
                raise _corrupt(path, "Agent membership parent is invalid")
            assert parent_id is not None
            replayed.open_children.setdefault(parent_id, set()).add(
                acquired_family.family_id
            )
            allowed_states = {"ACTIVE", "DRAINING"}
        else:
            allowed_states = {"ACTIVE"}
        for member in acquired_family.members:
            current = replayed.instances.get(member.instance_revision_ref)
            if (
                current is None
                or current.activation.installation_key != member.installation_key
                or current.activation.package_revision != member.package_revision
                or current.state not in allowed_states
            ):
                raise _corrupt(
                    path,
                    "Plugin Instance family member cannot be acquired",
                )
        replayed.families[acquired_family.family_id] = _MutableFamily(
            family=acquired_family,
            release=None,
        )
        for member in acquired_family.members:
            replayed.instances[member.instance_revision_ref].open_family_ids.add(
                acquired_family.family_id
            )
    elif event.event_kind == "drain_started":
        intent = event.retirement_intent
        if intent is None:
            raise _corrupt(path, "Plugin Instance drain intent is missing")
        current = replayed.instances.get(intent.instance_revision_ref)
        if (
            current is None
            or current.state != "ACTIVE"
            or current.retirement_intent is not None
        ):
            raise _corrupt(path, "Plugin Instance drain transition is invalid")
        replayed.active_installations.remove(current.activation.installation_key)
        current.state = "DRAINING"
        current.retirement_intent = intent
    elif event.event_kind == "revoke_started":
        revocation = event.revocation
        if revocation is None:
            raise _corrupt(path, "Plugin Instance revocation payload is missing")
        current = replayed.instances.get(revocation.instance_revision_ref)
        if (
            current is None
            or current.activation.installation_key != revocation.installation_key
            or current.state not in {"ACTIVE", "DRAINING"}
            or current.revocation is not None
            or revocation.revocation_id in replayed.revocation_ids
        ):
            raise _corrupt(path, "Plugin Instance revocation transition is invalid")
        if current.state == "ACTIVE":
            replayed.active_installations.remove(current.activation.installation_key)
        current.state = "REVOKING"
        current.revocation = revocation
        replayed.revocation_ids[revocation.revocation_id] = revocation
    elif event.event_kind == "family_released":
        release = event.release
        if release is None:
            raise _corrupt(path, "Plugin Instance family release is missing")
        mutable_family = replayed.families.get(release.family_id)
        if mutable_family is None or mutable_family.release is not None:
            raise _corrupt(path, "Plugin Instance family release is invalid")
        if replayed.open_children.get(release.family_id):
            raise _corrupt(path, "Plugin Instance parent released before child")
        if mutable_family.family.lease_kind == "direct_host" and any(
            replayed.instances[member.instance_revision_ref].state == "ACTIVE"
            for member in mutable_family.family.members
        ):
            raise _corrupt(path, "ACTIVE Plugin Instance released its direct host")
        if mutable_family.family.parent_family_id is not None:
            replayed.open_children[mutable_family.family.parent_family_id].remove(
                release.family_id
            )
        mutable_family.release = release
        for member in mutable_family.family.members:
            current = replayed.instances[member.instance_revision_ref]
            if release.family_id not in current.open_family_ids:
                raise _corrupt(path, "Plugin Instance open-family index is corrupt")
            current.open_family_ids.remove(release.family_id)
    else:
        completion = event.completion
        if completion is None:
            raise _corrupt(path, "Plugin Instance completion payload is missing")
        current = replayed.instances.get(completion.instance_revision_ref)
        if (
            current is None
            or current.activation.installation_key != completion.installation_key
            or current.open_family_ids
            or current.completion is not None
            or completion.completion_id in replayed.completion_ids
        ):
            raise _corrupt(path, "Plugin Instance completion transition is invalid")
        if completion.completion_kind == "graceful":
            if (
                current.state != "DRAINING"
                or current.retirement_intent is None
                or current.retirement_intent.retirement_id != completion.coordination_id
            ):
                raise _corrupt(path, "Graceful Plugin Instance completion is invalid")
        elif (
            current.state != "REVOKING"
            or current.revocation is None
            or current.revocation.revocation_id != completion.coordination_id
        ):
            raise _corrupt(path, "Security Plugin Instance completion is invalid")
        current.state = "RETIRED"
        current.completion = completion
        replayed.completion_ids[completion.completion_id] = completion

    if operation_identity is not None:
        operation_id, idempotency_key = operation_identity
        replayed.operation_events[operation_id] = event
        replayed.idempotency_events[idempotency_key] = event
    replayed.events.append(event)


def _family_subjects(
    family: PluginInstanceLeaseFamilyV1,
) -> tuple[
    tuple[
        PluginInstallationKeyV1,
        PluginInstanceRevisionRef,
        PluginPackageRevisionRefV1,
    ],
    ...,
]:
    return tuple(
        (
            member.installation_key,
            member.instance_revision_ref,
            member.package_revision,
        )
        for member in family.members
    )


def _desired_selection_at(
    transitions: tuple[PluginDesiredStateJournalTransition, ...],
    revisions: dict[PluginInstallationKeyV1, list[int]],
    *,
    revision: int,
    installation_key: PluginInstallationKeyV1,
) -> PluginDesiredSelectionV1:
    if revision < 0 or revision > len(transitions):
        raise ValueError("Desired-state source revision is outside the journal")
    positions = revisions.get(installation_key)
    if positions:
        stop = bisect_right(positions, revision)
        if stop:
            return transitions[positions[stop - 1] - 1].committed_state.selection
    return PluginInstallationStateV1.initial(installation_key).selection


def _selection_matches_activation(
    selection: PluginDesiredSelectionV1,
    activation: PluginInstanceActivationV1,
) -> bool:
    return (
        selection.desired_state == "installed_enabled"
        and selection.instance_revision_ref == activation.instance_revision_ref
        and selection.package_revision == activation.package_revision
    )
