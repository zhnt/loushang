from __future__ import annotations

import errno
import json
import sqlite3
from bisect import bisect_right
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, ExitStack, contextmanager, nullcontext
from dataclasses import dataclass, field, replace
from functools import cached_property
from pathlib import Path
from typing import Literal, Protocol

from loushang.foundation.json import _unique_json_object_hook
from loushang.harness.journal import (
    DURABLE_LOCKED_JOURNAL,
    SORTED_UNICODE_JSONL_FORMAT,
    JournalFileError,
    JournalLoadPolicy,
    JsonlSnapshot,
    append_jsonl_record,
    decode_jsonl,
    journal_file_lock,
    journal_file_read_lock,
    load_jsonl,
)
from loushang.harness.journal._lookup import (
    AdmissionCheckpointChanged,
    GrowthVerification,
    JournalAppends,
    JournalIndex,
    JournalIndexRequired,
    _identity,
    complete_import,
    decode_index_record,
    journal_index,
    read_captured_record,
    requires_prepared_journal,
    update_index,
)
from loushang.harness.plugin_management.gc_fence import (
    PluginPackageGcReferenceGatePort,
    gc_reference_guard,
    gc_session_guard,
)
from loushang.harness.plugin_management.gc_writer_epoch import (
    PluginGcWriterEpochError,
    PluginGcWriterEpochRecords,
    PluginGcWriterEpochSealV1,
    gc_writer_epoch_codec,
    split_gc_writer_epoch_records,
)
from loushang.harness.plugin_management.instance_records import (
    PLUGIN_INSTANCE_RUNTIME_EVENT_CODEC,
    PluginInstanceActivationV1,
    PluginInstanceLeaseFamilyReleaseV1,
    PluginInstanceLeaseFamilyV1,
    PluginInstanceLeaseKind,
    PluginInstanceRetirementCompletionV1,
    PluginInstanceRevocationV1,
    PluginInstanceRuntimeEventV1,
    PluginInstanceRuntimeState,
)
from loushang.harness.plugin_management.journal_codecs import (
    PluginDesiredStateJournalTransition,
)
from loushang.harness.plugin_management.ledger import (
    PluginDesiredStateLedger,
    PluginDesiredStateSnapshotV1,
)
from loushang.harness.plugin_management.records import (
    PluginDesiredSelectionV1,
    PluginInstallationKeyV1,
    PluginInstallationStateV1,
    PluginPackageRevisionRefV1,
    _require_nonempty,
)
from loushang.harness.plugin_management.records import (
    _require_digest as _require_sha256,
)
from loushang.harness.plugin_management.retirement import (
    PluginRetirementError,
    PluginRetirementIntentLedger,
    PluginRetirementIntentSnapshotV1,
    PluginRetirementIntentV1,
    decode_plugin_retirement_intent_capture,
)
from loushang.harness.plugin_management.retirement_sets import (
    PluginRetirementSetError,
    PluginRetirementSetInventorySnapshotV1,
    PluginRetirementSetLedger,
    PluginRetirementSetSnapshotV1,
    RetirementCaptureFields,
    decode_plugin_retirement_set_capture,
)
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef

_ROOT_ACQUISITION_KINDS = frozenset(
    {"independent", "owner_generation", "session_membership"}
)
_MAX_CAPTURE_BYTES = 2 * 1024 * 1024


_INSTANCE_INDEX_SCHEMA = b"\0instance-identities-v3"


def plugin_instance_security_acceptance_journal_path(
    runtime_path: str | Path,
) -> Path:
    """Derive the one canonical security-acceptance journal for a runtime."""

    canonical = Path(runtime_path).resolve()
    if canonical.suffix:
        name = f"{canonical.stem}.security-acceptances{canonical.suffix}"
    else:
        name = f"{canonical.name}.security-acceptances.jsonl"
    return canonical.with_name(name)


class PluginInstanceDesiredStateSourcePort(Protocol):
    @property
    def path(self) -> Path: ...

    def snapshot(self) -> PluginDesiredStateSnapshotV1: ...

    def transitions(self) -> tuple[PluginDesiredStateJournalTransition, ...]: ...


class PluginInstanceRetirementIntentSourcePort(Protocol):
    @property
    def path(self) -> Path: ...

    def snapshot(self) -> PluginRetirementIntentSnapshotV1: ...


class PluginInstanceRetirementSetSourcePort(Protocol):
    @property
    def path(self) -> Path: ...

    def snapshot(self) -> PluginRetirementSetInventorySnapshotV1: ...


class PluginInstanceSecurityAcceptanceSourcePort(Protocol):
    """Durable security acceptances that bar new runtime acquisition."""

    @property
    def path(self) -> Path: ...

    def accepted_revocations(self) -> tuple[PluginInstanceRevocationV1, ...]: ...


class PluginInstanceRuntimeError(RuntimeError):
    """Fail-closed Plugin Instance runtime failure with a stable code."""

    def __init__(self, message: str, *, code: str, path: Path) -> None:
        super().__init__(message)
        self.code = code
        self.path = path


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


@dataclass(frozen=True, slots=True)
class _HostCleanupHistory:
    """Control events at original revisions, never an inventory for GC."""

    journal_revision: int
    events: tuple[PluginInstanceRuntimeEventV1, ...]
    family: PluginInstanceLeaseFamilyV1 | None
    instance: PluginInstanceRuntimeSnapshotV1 | None


@dataclass(frozen=True, slots=True)
class _HostCleanupSources:
    desired_snapshot: PluginDesiredStateSnapshotV1
    runtime_snapshot: _HostCleanupHistory
    retirement_sets: PluginRetirementSetInventorySnapshotV1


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
            positions.setdefault(transition.mutation.installation_key, []).append(position)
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


@dataclass(slots=True)
class _FamilyAdmission:
    """Distinguish a committed first acquisition from an idempotent retry."""

    release_for: Callable[[PluginInstanceLeaseFamilyV1], PluginInstanceLeaseFamilyReleaseV1]
    created: str | None = None


@dataclass(frozen=True, slots=True)
class _LocalRoot:
    """Only the latest local acquisition can still be the journal head."""

    family: PluginInstanceLeaseFamilyV1
    release: PluginInstanceLeaseFamilyReleaseV1
    revision: int
    sources: tuple[tuple[Path, tuple[int, ...]], ...]

    def unchanged(self) -> bool:
        return all(_identity(path) == identity for path, identity in self.sources)


class PluginInstanceRuntimeLedger:
    """Durable Product-host authority for Plugin Instance state and leases."""

    def __init__(
        self,
        path: str | Path,
        *,
        management_operation_journal_path: str | Path,
        desired_state: PluginInstanceDesiredStateSourcePort,
        retirement_intents: PluginInstanceRetirementIntentSourcePort,
        retirement_sets: PluginInstanceRetirementSetSourcePort,
        security_acceptances: PluginInstanceSecurityAcceptanceSourcePort,
        gc_gate: PluginPackageGcReferenceGatePort | None = None,
        load_policy: JournalLoadPolicy | None = None,
    ) -> None:
        # Lock sidecars are derived from these stored paths, so normalize once
        # before any equality check or cross-process operation gate is used.
        self._path = Path(path).resolve()
        self._operation_path = Path(management_operation_journal_path).resolve()
        self._desired_state = desired_state
        self._retirement_intents = retirement_intents
        self._retirement_sets = retirement_sets
        self._validate_security_acceptance_source(security_acceptances)
        self._security_acceptances = security_acceptances
        self._gc_gate = gc_gate
        self._local_root: _LocalRoot | None = None
        journal_paths = {
            self._path.resolve(),
            self._operation_path.resolve(),
            desired_state.path.resolve(),
            retirement_intents.path.resolve(),
            retirement_sets.path.resolve(),
            security_acceptances.path.resolve(),
        }
        if len(journal_paths) != 6:
            raise ValueError("Plugin Instance runtime journals must be distinct")
        self._unlocked_durability = replace(DURABLE_LOCKED_JOURNAL, locking=False)
        self._load_policy = load_policy or JournalLoadPolicy(partial_tail="repair")

    @property
    def path(self) -> Path:
        return self._path

    @property
    def gc_gate(self) -> PluginPackageGcReferenceGatePort | None:
        return self._gc_gate

    def seal_gc_writer_epoch(self) -> None:
        if self._gc_gate is None:
            raise PluginInstanceRuntimeError(
                "GC writer epoch requires a reservation gate",
                code="plugin_package_gc_writer_epoch_unsupported",
                path=self._path,
            )
        with ExitStack() as locks:
            locks.enter_context(gc_reference_guard(self._gc_gate))
            locks.enter_context(
                journal_file_lock(
                    self._path,
                    "exclusive",
                    lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                )
            )
            records = self._load_epoch_records_unlocked()
            _replay(records.records, path=self._path)
            if not records.sealed:
                append_jsonl_record(
                    self._path,
                    PluginGcWriterEpochSealV1.create(
                        journal_kind="instance",
                        owner_path=self._path,
                        gate=self._gc_gate,
                    ),
                    record_codec=gc_writer_epoch_codec(
                        PLUGIN_INSTANCE_RUNTIME_EVENT_CODEC
                    ),
                    format_profile=SORTED_UNICODE_JSONL_FORMAT,
                    durability=self._unlocked_durability,
                )

    def gc_writer_epoch_sealed(self) -> bool:
        with journal_file_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            return self._load_epoch_records_unlocked().sealed

    @property
    def management_operation_journal_path(self) -> Path:
        return self._operation_path

    @property
    def security_acceptance_journal_path(self) -> Path:
        return plugin_instance_security_acceptance_journal_path(self._path)

    def bind_security_acceptance_source(
        self,
        source: PluginInstanceSecurityAcceptanceSourcePort,
    ) -> None:
        """Seal the one write-ahead security barrier before runtime service."""

        self._validate_security_acceptance_source(source)
        existing = self._security_acceptances
        if existing is source or existing.path == source.path:
            return
        raise RuntimeError("Plugin Instance security acceptance source is sealed")

    def _validate_security_acceptance_source(
        self,
        source: PluginInstanceSecurityAcceptanceSourcePort,
    ) -> None:
        path = getattr(source, "path", None)
        if not isinstance(path, Path) or not callable(
            getattr(source, "accepted_revocations", None)
        ):
            raise TypeError("Plugin Instance security acceptance source is invalid")
        expected = plugin_instance_security_acceptance_journal_path(self._path)
        if path != path.resolve() or path != expected:
            raise ValueError(
                "Plugin Instance security acceptance source must use its canonical path"
            )

    def activate_current(
        self,
        installation_key: PluginInstallationKeyV1,
        *,
        operation_id: str,
        idempotency_key: str,
        direct_host_reference: str,
        expected_ref: PluginInstanceRevisionRef | None = None,
    ) -> PluginInstanceRuntimeSnapshotV1:
        snapshot = self._activate_current(
            installation_key,
            operation_id=operation_id,
            idempotency_key=idempotency_key,
            direct_host_reference=direct_host_reference,
            expected_ref=expected_ref,
            session_only=False,
        )
        assert isinstance(snapshot, PluginInstanceRuntimeSnapshotV1)
        return snapshot

    def ensure_session_activation(
        self,
        installation_key: PluginInstallationKeyV1,
        *,
        operation_id: str,
        idempotency_key: str,
        direct_host_reference: str,
        expected_ref: PluginInstanceRevisionRef,
    ) -> bool:
        """Accept a concurrent winner without materializing its lease families."""
        result = self._activate_current(
            installation_key,
            operation_id=operation_id,
            idempotency_key=idempotency_key,
            direct_host_reference=direct_host_reference,
            expected_ref=expected_ref,
            session_only=True,
        )
        if isinstance(result, bool):
            return result
        return result.state == "ACTIVE" and result.instance_revision_ref == expected_ref

    def _activate_current(
        self,
        installation_key: PluginInstallationKeyV1,
        *,
        operation_id: str,
        idempotency_key: str,
        direct_host_reference: str,
        expected_ref: PluginInstanceRevisionRef | None,
        session_only: bool,
    ) -> PluginInstanceRuntimeSnapshotV1 | bool:
        if not isinstance(installation_key, PluginInstallationKeyV1):
            raise TypeError("Plugin Installation key is required")
        _require_nonempty(operation_id, name="activation operation id")
        _require_nonempty(idempotency_key, name="activation idempotency key")
        _require_nonempty(direct_host_reference, name="direct host reference")
        with ExitStack() as locks:
            reserved = locks.enter_context(gc_session_guard(self._gc_gate))
            locks.enter_context(
                journal_file_lock(
                    self._operation_path,
                    "exclusive",
                    lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                )
            )
            with self._session_access((installation_key,)) as (index, full, desired):
                assert desired is not None
                if expected_ref is not None:
                    self._require_selection(desired, installation_key, expected_ref)
                if full is None:
                    assert index is not None and index.current
                    replayed = _empty_replay()
                    replayed.lookup = index
                else:
                    replayed = full
                repeated = self._existing_operation(
                    replayed,
                    operation_id=operation_id,
                    idempotency_key=idempotency_key,
                )
                if repeated is not None:
                    activation = repeated.activation
                    if (
                        activation is None
                        or activation.installation_key != installation_key
                        or (
                            expected_ref is not None
                            and activation.instance_revision_ref != expected_ref
                        )
                        or activation.direct_host_family.holder_reference
                        != direct_host_reference
                    ):
                        raise _conflict(
                            self._path,
                            "Plugin Instance activation identity was reused",
                        )
                    if not session_only:
                        self._require_not_security_accepted(
                            (activation.instance_revision_ref,)
                        )
                        if replayed.lookup is not None:
                            # An explicit retry returns the complete original subject.
                            replayed = self._controls(replayed.lookup)
                            replayed.lookup = index
                        replayed.include_holders(activation.instance_revision_ref)
                        return _snapshot_instance(
                            replayed.instances[activation.instance_revision_ref]
                        )
                installation = desired.installation(installation_key)
                selection = installation.selection
                if (
                    selection.desired_state != "installed_enabled"
                    or selection.instance_revision_ref is None
                    or selection.package_revision is None
                ):
                    raise _unavailable(
                        self._path,
                        "Plugin Installation has no current enabled Instance",
                    )
                if selection.package_revision in reserved:
                    raise PluginInstanceRuntimeError(
                        "Plugin Package Revision is reserved for GC",
                        code="plugin_package_gc_reserved",
                        path=self._path,
                    )
                self._require_not_security_accepted((selection.instance_revision_ref,))
                lookup = replayed.lookup
                if selection.instance_revision_ref in replayed.instances or (
                    lookup is not None
                    and lookup.contains(
                        "activated", _ref_key(selection.instance_revision_ref)
                    )
                ):
                    if session_only:
                        current = self._active_activation(
                            selection.instance_revision_ref, index, full
                        )
                        return (
                            current is not None
                            and current.installation_key == installation_key
                            and current.package_revision == selection.package_revision
                        )
                    raise _transition_error(
                        self._path,
                        "Current Plugin Instance Revision is already activated",
                    )
                if repeated is not None:
                    raise _corrupt(self._path, "Activation missing from instance index")
                if installation_key in replayed.active_installations or (
                    lookup is not None
                    and lookup.contains(
                        "active-installation", _installation_key(installation_key)
                    )
                ):
                    raise _transition_error(
                        self._path,
                        "Plugin Installation already has an ACTIVE revision",
                    )
                activation = PluginInstanceActivationV1.create(
                    installation_key=installation_key,
                    instance_revision_ref=selection.instance_revision_ref,
                    package_revision=selection.package_revision,
                    source_inventory_revision=desired.inventory_revision,
                    operation_id=operation_id,
                    idempotency_key=idempotency_key,
                    direct_host_reference=direct_host_reference,
                )
                if lookup is not None and (
                    lookup.contains("activation-id", activation.activation_id)
                    or _known_family(lookup, activation.direct_host_family.family_id)
                ):
                    raise _corrupt(self._path, "Duplicate activation or direct host")
                event = PluginInstanceRuntimeEventV1.activated(
                    journal_revision=replayed.revision + 1,
                    activation=activation,
                )
                self._append_and_apply_unlocked(replayed, event)
                return _snapshot_instance(
                    replayed.instances[activation.instance_revision_ref]
                )

    def _advance_management_append(
        self, batch: JournalAppends, intent: PluginRetirementIntentV1 | None
    ) -> None:
        """Called with the operation lock held, after the durable terminal record."""
        try:
            if not self._path.exists():
                return
            with (
                journal_file_lock(
                    self._path,
                    "exclusive",
                    lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                    blocking=False,
                ),
                self._session_index(existing_only=True) as index,
            ):
                if index is None or not index.dependencies_changed:
                    return

                def advance(target: JournalIndex) -> None:
                    if not target.follows_appends(batch, target.revision):
                        return
                    if intent is not None and target.contains(
                        "active", _ref_key(intent.instance_revision_ref)
                    ):
                        installation = (
                            intent.source_transition.mutation.installation_key
                        )
                        target.put(
                            "predecessor",
                            json.dumps(installation.to_dict(), sort_keys=True),
                            json.dumps(intent.to_dict()),
                        )
                    target.checkpoint(target.revision)

                update_index(index, advance)
        except OSError:
            # The command already committed. A busy or unavailable cache will
            # be revalidated under the ordinary reader's locks.
            return

    def _session_index(
        self, *, existing_only: bool = False
    ) -> AbstractContextManager[JournalIndex | None]:
        # A read-only management binding cannot create or repair a cache.
        if not self._load_policy.create_lock:
            return nullcontext(None)
        return journal_index(
            self._path,
            self._desired_state.path,
            self._retirement_intents.path,
            self._retirement_sets.path,
            gate=self._gc_gate,
            schema=_INSTANCE_INDEX_SCHEMA,
            existing_only=existing_only,
            admission=True,
        )

    @contextmanager
    def _session_access(
        self,
        keys: tuple[PluginInstallationKeyV1, ...] = (),
        *,
        blocking: bool = True,
        defer_import: bool = False,
        local: _LocalRoot | None = None,
    ) -> Iterator[
        tuple[
            JournalIndex | None,
            _ReplayedInstanceRuntime | None,
            PluginDesiredStateSnapshotV1 | None,
        ]
    ]:
        """Hold the management lock throughout. Preserve source-before-instance lock order."""
        desired = None
        if keys:
            desired = (
                self._desired_state.session_selection(keys)
                if isinstance(self._desired_state, PluginDesiredStateLedger)
                else self._desired_state.snapshot()
            )
        with (
            journal_file_lock(
                self._path,
                "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                blocking=blocking,
            ),
            self._session_index() as index,
        ):
            if index is not None and index.current:
                yield index, None, desired
                return
            if local is not None and local.unchanged():
                # Narrow proof only. No complete index or replay is available.
                yield None, None, None
                return

        guarded = requires_prepared_journal(self._path)
        if guarded and (index is None or not index.dependencies_changed):
            raise AdmissionCheckpointChanged()
        if not blocking or (defer_import and not guarded and index is not None and self._path.exists()):
            raise JournalIndexRequired(
                "Instance checkpoint unavailable, run --index-page before continuing"
            )
        # Upgrade, external writer or interrupted checkpoint. Validate the
        # original journals under their normal locks before replacing the index.
        sources = self._load_sources()
        with (
            journal_file_lock(
                self._path,
                "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            ),
            self._session_index() as index,
        ):
            if guarded:
                if index is None:
                    raise AdmissionCheckpointChanged()
                if index.dependencies_changed:
                    self._refresh_dependencies(index, sources)
                if not index.current:
                    raise AdmissionCheckpointChanged()
                yield index, None, sources.desired_snapshot
                return
            full = self._prepare_index(index, sources)
            yield index, full, sources.desired_snapshot

    def _prepare_index(
        self,
        index: JournalIndex | None,
        sources: _SourceEvidence,
    ) -> _ReplayedInstanceRuntime | None:
        if index is not None and index.dependencies_changed:
            self._refresh_dependencies(index, sources)
            if not index.current:
                full = self._load_and_replay_unlocked()
                self._validate_sources(full, sources)
                return full
        if index is not None and index.current:
            return None
        if index is not None:
            index.resume_growth()
            replayed = self._controls(index) if index.offset else _empty_replay()
            while not index.current:
                update_index(
                    index,
                    lambda target: self._stage_page(target, sources, replayed, 262144),
                )
                if not index.offset:
                    break
            if index.current:
                return None
        full = self._load_and_replay_unlocked()
        self._validate_sources(full, sources)
        return full

    def _management_view(
        self,
        index: JournalIndex | None,
        sources: _SourceEvidence,
    ) -> _ReplayedInstanceRuntime:
        full = self._prepare_index(index, sources)
        if full is not None:
            return full
        assert index is not None and index.current
        view = self._controls(index)
        view.lookup = index
        return view

    def _controls(self, index: JournalIndex) -> _ReplayedInstanceRuntime:
        """Reconstruct plugin transitions without visiting Session families."""
        replayed = _empty_replay()
        for raw in index.get("control", ""):
            event = PluginInstanceRuntimeEventV1.from_dict(decode_index_record(raw))
            _apply_event(
                replayed,
                event,
                path=self._path,
                expected_revision=event.journal_revision,
            )
        return replayed

    def _refresh_dependencies(
        self, index: JournalIndex, sources: _SourceEvidence
    ) -> None:
        # Each family member matched its activation when admitted. Re-check
        # each distinct (instance, desired revision) once, even for released
        # families, without a walk over past or active Session identities.
        controls = self._controls(index)
        _validate_instance_sources(
            controls,
            sources,
            path=self._path,
            admissions=index.db.execute(
                "SELECT key,rev FROM entries WHERE kind='admission'"
            ),
        )

        def refresh(target: JournalIndex) -> None:
            _index_predecessors(target, controls, sources)
            target.checkpoint(index.revision)

        update_index(index, refresh)

    def _restore_page_dependencies(
        self,
        index: JournalIndex,
        replayed: _ReplayedInstanceRuntime,
        event: PluginInstanceRuntimeEventV1,
    ) -> None:
        """Load only the prior open family referenced by this transition.

        The prefix was already validated against the same sources. Its child
        and member indexes include edges outside this page's in-memory view.
        They are updated after each event, including releases on this page.
        """
        key = None
        if event.release is not None:
            key = event.release.family_id
            if index.contains("child", key):
                raise _corrupt(self._path, "Plugin Instance parent released before child")
        elif event.family is not None:
            key = event.family.parent_family_id
        elif event.completion is not None and index.contains(
            "member", _ref_key(event.completion.instance_revision_ref)
        ):
            raise _corrupt(self._path, "Plugin Instance completion transition is invalid")

        if key is None or key in replayed.families:
            return
        rows = index.get("family", key)
        if not rows:
            # The transition validator rejects an absent parent or release.
            return
        [raw] = rows
        family = PluginInstanceLeaseFamilyV1.from_dict(decode_index_record(raw))
        if family.family_id != key:
            raise _corrupt(self._path, "Plugin Instance family index is inconsistent")
        replayed.families[key] = _MutableFamily(family=family, release=None)
        if family.parent_family_id is not None:
            replayed.open_children.setdefault(family.parent_family_id, set()).add(key)
        for member in family.members:
            replayed.instances[member.instance_revision_ref].open_family_ids.add(key)

    def _stage_page(
        self,
        index: JournalIndex,
        sources: _SourceEvidence,
        replayed: _ReplayedInstanceRuntime,
        budget: int,
    ) -> None:
        spans: list[bytes] | None = None
        page = index.source_page(
            budget, repair_tail=self._load_policy.partial_tail == "repair",
        )
        if page is None:
            # Use the original repair protocol for noncanonical or torn tails.
            records = self._load_epoch_records_unlocked().records
            replayed = _empty_replay()
            index.db.execute("DELETE FROM entries")
            revision = offset = 0
        else:
            raw, offset = page
            revision = index.revision
            try:
                batch: JsonlSnapshot[
                    None, PluginInstanceRuntimeEventV1 | PluginGcWriterEpochSealV1
                ] = decode_jsonl(
                    raw,
                    target=self._path,
                    record_codec=gc_writer_epoch_codec(
                        PLUGIN_INSTANCE_RUNTIME_EVENT_CODEC
                    ),
                    load_policy=self._load_policy,
                )
                epoch = split_gc_writer_epoch_records(
                    batch.records,
                    journal_kind="instance",
                    owner_path=self._path,
                    gate=self._gc_gate,
                )
                if epoch.sealed:
                    if index.contains("stage-seal", ""):
                        raise PluginGcWriterEpochError(
                            "GC writer epoch marker is duplicated"
                        )
                    index.put("stage-seal", "", "")
                records = epoch.records
                spans = [
                    span
                    for record, span in zip(
                        batch.records, index.record_spans(raw), strict=True
                    )
                    if not isinstance(record, PluginGcWriterEpochSealV1)
                ]
            except PluginGcWriterEpochError as exc:
                raise PluginInstanceRuntimeError(
                    str(exc), code=exc.code, path=self._path
                ) from exc
            except JournalFileError as exc:
                raise _runtime_decode_error(self._path, exc) from exc
        # Page-local memberships are already tracked by _apply_event. Only
        # materialize open edges that a later page can actually observe.
        # A release of a family opened on a prior page still removes its rows.
        closed_here = None
        if page is not None:
            closed_here = {
                event.family.family_id for event in records if event.family is not None
            }.intersection(
                event.release.family_id for event in records if event.release is not None
            )
        for position, event in enumerate(records):
            revision += 1
            identity = _event_operation_identity(event)
            if identity is not None:
                operation, retry = identity
                if _identity_rows(index, operation, retry) != (None, None):
                    raise _corrupt(
                        self._path, "Duplicate Plugin Instance operation identity"
                    )
            family = (
                event.activation.direct_host_family
                if event.activation
                else event.family
            )
            if family and _known_family(index, family.family_id):
                raise _corrupt(self._path, "Plugin Instance lease family id was reused")
            if index.offset and page is not None:
                self._restore_page_dependencies(index, replayed, event)
            _apply_event(replayed, event, path=self._path, expected_revision=revision)
            _index_operation(
                index,
                event,
                spans[position] if spans is not None else None,
                closed_here=closed_here,
                released=replayed.families[event.release.family_id].family
                if event.release
                else None,
            )
        self._validate_sources(replayed, sources)
        if offset:
            # A blocking import reuses this view for the next page. Keep
            # controls only, just like reopening a committed page. The member
            # and child indexes guard completion and parent release, and
            # _restore_page_dependencies loads a referenced family on demand.
            for key, row in tuple(replayed.families.items()):
                if row.family.lease_kind == "direct_host":
                    continue
                for member in row.family.members:
                    replayed.instances[
                        member.instance_revision_ref
                    ].open_family_ids.discard(key)
                del replayed.families[key]
            replayed.open_children.clear()
            replayed.events.clear()
            replayed.operation_events.clear()
            replayed.idempotency_events.clear()
        else:
            # A verified suffix can change the projection of the prior prefix.
            index.db.execute(
                "DELETE FROM entries WHERE kind IN ('active','active-installation','draining')"
            )
            _index_predecessors(index, replayed, sources)
            for ref, current in replayed.instances.items():
                if current.state == "ACTIVE":
                    index.put(
                        "active-installation",
                        _installation_key(current.activation.installation_key),
                        _ref_key(ref),
                    )
                    index.put(
                        "active",
                        _ref_key(ref),
                        json.dumps(current.activation.to_dict()),
                    )
                elif current.state == "DRAINING":
                    index.put("draining", _ref_key(ref), "")
        index.checkpoint(revision, offset=offset)

    @contextmanager
    def session_publication(
        self, family: PluginInstanceLeaseFamilyV1
    ) -> Iterator[None]:
        """Serialize publication with release and durable security acceptance."""
        with journal_file_lock(
            self._operation_path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            local = self._local_root
            if local is not None and local.family != family:
                local = None
            with self._session_access(local=local) as (index, full, _):
                if index is None and full is None:
                    assert local is not None
                    valid = True
                elif index is not None and index.current:
                    rows = index.get("family", family.family_id)
                    valid = bool(rows) and (
                        PluginInstanceLeaseFamilyV1.from_dict(
                            decode_index_record(rows[0])
                        )
                        == family
                        and not index.contains("released", family.family_id)
                    )
                else:
                    assert full is not None
                    item = full.families.get(family.family_id)
                    valid = (
                        item is not None
                        and item.family == family
                        and item.release is None
                    )
                if not valid:
                    raise _transition_error(
                        self._path, "Session family is no longer open"
                    )
                if index is None and full is None:
                    # The unmodified acquisition proves ACTIVE, but the
                    # independent acceptance journal can still have changed.
                    self._require_not_security_accepted(
                        tuple(member.instance_revision_ref for member in family.members)
                    )
                else:
                    self._require_usable_family(family, index, full)
            yield

    def session_page(
        self,
        *,
        after: str,
        limit: int,
        blocking: bool = True,
    ) -> tuple[PluginInstanceLeaseFamilyV1, ...]:
        """Keyset page of open Session roots for explicit maintenance."""
        if not 1 <= limit <= 1024:
            raise ValueError(
                "Session maintenance page must have between 1 and 1024 rows"
            )
        with (
            journal_file_lock(
                self._operation_path,
                "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                blocking=blocking,
            ),
            self._session_access(blocking=blocking) as (index, full, _),
        ):
            if index is not None and index.current:
                return tuple(
                    PluginInstanceLeaseFamilyV1.from_dict(decode_index_record(raw))
                    for (raw,) in index.db.execute(
                        "SELECT (SELECT payload FROM entries WHERE kind='family' AND key=roots.key) "
                        "FROM entries AS roots WHERE kind='open' AND key>? ORDER BY key LIMIT ?",
                        (after, limit),
                    )
                )
            assert full is not None
            return tuple(
                sorted(
                    (
                        row.family
                        for row in full.families.values()
                        if row.release is None
                        and row.family.lease_kind == "session_membership"
                        and row.family.family_id > after
                    ),
                    key=lambda item: item.family_id,
                )[:limit]
            )

    def graceful_work_hint(
        self, ref: PluginInstanceRevisionRef
    ) -> Literal["inspect", "held", "skip"]:
        """Scheduling only. Never authorize a handoff from this observation."""
        with (
            journal_file_lock(
                self._operation_path,
                "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                blocking=False,
            ),
            self._session_access(blocking=False) as (index, _, _),
        ):
            assert index is not None and index.current
            key = _ref_key(ref)
            if index.contains("active", key):
                return "inspect"
            if not index.contains("draining", key):
                return "skip"
            if index.contains("member", key) and not self._security_accepted((ref,)):
                return "held"
            return "inspect"

    def pending_predecessor(
        self, key: PluginInstallationKeyV1
    ) -> PluginRetirementIntentV1 | None:
        return self._predecessor(key, drain=False)

    def drain_indexed_predecessor(
        self, key: PluginInstallationKeyV1
    ) -> PluginRetirementIntentV1 | None:
        """Apply the indexed transition or return an intent for host validation."""
        return self._predecessor(key, drain=True)

    def _predecessor(
        self, key: PluginInstallationKeyV1, *, drain: bool
    ) -> PluginRetirementIntentV1 | None:
        with journal_file_lock(
            self._operation_path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            with self._session_access() as (index, full, _):
                if index is not None and index.current:
                    rows = index.get(
                        "predecessor", json.dumps(key.to_dict(), sort_keys=True)
                    )
                    if not rows:
                        return None
                    intent = PluginRetirementIntentV1.from_dict(
                        decode_index_record(rows[0])
                    )
                    if intent.source_transition.mutation.installation_key != key:
                        raise _corrupt(
                            self._path, "Inconsistent predecessor installation"
                        )
                    if drain:
                        # The sealed dependency stamp binds this intent to its
                        # opened retirement set. Drain never releases a holder.
                        ref = _ref_key(intent.instance_revision_ref)
                        if not index.contains("active", ref) or index.get(
                            "active-installation", _installation_key(key)
                        ) != [ref]:
                            raise _corrupt(
                                self._path, "Inconsistent active predecessor"
                            )
                        self._append_indexed_event(
                            index,
                            PluginInstanceRuntimeEventV1.drain_started(
                                journal_revision=index.revision + 1,
                                retirement_intent=intent,
                            ),
                        )
                        return None
                    return intent
                assert full is not None
            return next(
                (
                    item
                    for item in self._retirement_intents.snapshot().intents
                    if item.source_transition.mutation.installation_key == key
                    and item.instance_revision_ref in full.instances
                    and full.instances[item.instance_revision_ref].state == "ACTIVE"
                ),
                None,
            )

    def active_installation(
        self, ref: PluginInstanceRevisionRef
    ) -> PluginInstallationKeyV1 | None:
        """Preflight one provider. Acquisition rechecks the selection and revocation."""
        with (
            journal_file_lock(
                self._operation_path,
                "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            ),
            self._session_access() as (index, full, _),
        ):
            self._require_not_security_accepted((ref,))
            activation = self._active_activation(ref, index, full)
            return activation.installation_key if activation is not None else None

    def _active_activation(
        self,
        ref: PluginInstanceRevisionRef,
        index: JournalIndex | None,
        full: _ReplayedInstanceRuntime | None,
    ) -> PluginInstanceActivationV1 | None:
        if index is not None and index.current:
            rows = index.get("active", _ref_key(ref))
            if not rows:
                return None
            [raw] = rows
            activation = PluginInstanceActivationV1.from_dict(decode_index_record(raw))
            if activation.instance_revision_ref != ref:
                raise _corrupt(self._path, "Inconsistent activation index")
            return activation
        assert full is not None
        item = full.instances.get(ref)
        if item is None or item.state != "ACTIVE":
            return None
        return item.activation

    def session_instance_active(self, ref: PluginInstanceRevisionRef) -> bool:
        return self.session_admission_hint(ref)[0]

    def session_admission_hint(
        self,
        ref: PluginInstanceRevisionRef,
        *,
        holder: tuple[str, str] | None = None,
    ) -> tuple[bool, tuple[PluginInstanceLeaseFamilyV1, ...]]:
        """One indexed lookup for activation and prior roots of the requested Session."""
        try:
            return self._read_admission_hint(ref, holder, defer_import=True)
        except JournalIndexRequired:
            pass
        # The admission read has released both locks. Import a page at a
        # time and verify any prior prefix without blocking other writers.
        try:
            self.prepare_session_index()
        except (JournalIndexRequired, sqlite3.Error):
            # Cache failure before admission permits authoritative replay.
            pass
        except OSError as exc:
            if exc.errno not in (
                errno.ENOSPC,
                errno.EROFS,
                getattr(errno, "EDQUOT", -1),
            ):
                raise
        # The last page is not a grant. Reopen under the management lock to
        # observe intervening commits, even when another importer finished.
        return self._read_admission_hint(ref, holder, defer_import=False)

    def _read_admission_hint(
        self,
        ref: PluginInstanceRevisionRef,
        holder: tuple[str, str] | None,
        *,
        defer_import: bool,
    ) -> tuple[bool, tuple[PluginInstanceLeaseFamilyV1, ...]]:
        key = json.dumps(holder) if holder is not None else None
        with (
            journal_file_lock(
                self._operation_path,
                "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            ),
            self._session_access(defer_import=defer_import) as (index, full, _),
        ):
            if index is not None and index.current:
                prior = []
                for family_id in index.get("holder", key) if key is not None else ():
                    rows = index.get("family", family_id)
                    if len(rows) != 1:
                        raise _corrupt(self._path, "Missing open Session root")
                    family = PluginInstanceLeaseFamilyV1.from_dict(
                        decode_index_record(rows[0])
                    )
                    if family.family_id != family_id or _holder_key(family) != key:
                        raise _corrupt(self._path, "Inconsistent Session holder index")
                    prior.append(family)
                return index.contains("active", _ref_key(ref)), tuple(prior)
            assert full is not None
            current = full.instances.get(ref)
            return current is not None and current.state == "ACTIVE", tuple(
                row.family
                for row in full.families.values()
                if key is not None
                and row.release is None
                and _holder_key(row.family) == key
            )

    def prepare_index_page(self, *, budget_bytes: int = 262144) -> tuple[bool, int]:
        """Import one durable prefix, leaving incomplete lookup rows unpublished."""
        return self._prepare_index_page(budget_bytes, None)

    @contextmanager
    def _locked_import_index(self) -> Iterator[JournalIndex]:
        with (
            journal_file_lock(
                self._path,
                "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            ),
            self._session_index() as index,
        ):
            if index is None:
                raise JournalIndexRequired("Instance journal checkpoint unavailable")
            yield index

    def _prepare_index_page(
        self, budget_bytes: int, progress: GrowthVerification | None
    ) -> tuple[bool, int]:
        if budget_bytes <= 0:
            raise ValueError("Expected a positive import budget")
        batch = progress if isinstance(progress, _InstanceImport) else None
        with journal_file_lock(
            self._operation_path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            # Verify an old prefix without rereading management history.
            with self._locked_import_index() as index:
                if index.current:
                    return True, index.revision
                if not index.resume_growth(budget_bytes, progress):
                    return False, index.revision
                stamp = index.source_stamp()
                if (
                    batch is not None
                    and batch.stamp == stamp
                    and batch.sources is not None
                ):
                    return self._commit_import_page(
                        index, batch.sources, budget_bytes, batch
                    )

            # Respect the original source-before-instance lock order. A
            # source reader may repair its tail, invalidating the prior stamp.
            sources = self._load_sources()
            with self._locked_import_index() as index:
                if index.source_stamp() != stamp:
                    return False, 0
                if index.current:
                    return True, index.revision
                if not index.resume_growth(budget_bytes, progress):
                    return False, index.revision
                if batch is not None:
                    batch.controls = batch.position = None
                    batch.stamp, batch.sources = stamp, sources
                return self._commit_import_page(index, sources, budget_bytes, batch)

    def _commit_import_page(
        self,
        index: JournalIndex,
        sources: _SourceEvidence,
        budget_bytes: int,
        batch: _InstanceImport | None,
    ) -> tuple[bool, int]:
        if index.dependencies_changed:
            self._refresh_dependencies(index, sources)
        else:
            # A competing importer can advance an unchanged source. Only reuse
            # controls at the exact cursor sealed by our previous page.
            if (
                batch is not None
                and batch.controls is not None
                and batch.position == (index.offset, index.revision)
            ):
                replayed = batch.controls
            else:
                replayed = self._controls(index) if index.offset else _empty_replay()
            update_index(
                index,
                lambda target: self._stage_page(
                    target, sources, replayed, budget_bytes
                ),
            )
            if batch is not None and index.offset:
                batch.controls = replayed
                batch.position = index.offset, index.revision
        if not index.current and not index.offset:
            raise JournalIndexRequired("Instance journal checkpoint unavailable")
        return index.current, index.revision

    def prepare_session_index(self) -> int:
        reusable = (
            type(self._desired_state) is PluginDesiredStateLedger
            and type(self._retirement_intents) is PluginRetirementIntentLedger
            and type(self._retirement_sets) is PluginRetirementSetLedger
            and self._retirement_sets._retirement_intents is self._retirement_intents
        )
        return complete_import(
            self._prepare_index_page, progress=_InstanceImport() if reusable else None
        )

    def _append_indexed_event(
        self,
        index: JournalIndex,
        event: PluginInstanceRuntimeEventV1,
        *,
        released: PluginInstanceLeaseFamilyV1 | None = None,
    ) -> None:
        append_jsonl_record(
            self._path,
            event,
            record_codec=PLUGIN_INSTANCE_RUNTIME_EVENT_CODEC,
            format_profile=SORTED_UNICODE_JSONL_FORMAT,
            durability=self._unlocked_durability,
        )

        def advance(target: JournalIndex) -> None:
            _index_operation(target, event, target.appended_span(), released=released)
            if event.activation is not None:
                target.put(
                    "active-installation",
                    _installation_key(event.activation.installation_key),
                    _ref_key(event.activation.instance_revision_ref),
                )
                target.put(
                    "active",
                    _ref_key(event.activation.instance_revision_ref),
                    json.dumps(event.activation.to_dict()),
                )
            elif event.retirement_intent is not None:
                key = _ref_key(event.retirement_intent.instance_revision_ref)
                target.remove("active", key, 0)
                target.put("draining", key, "")
                installation = (
                    event.retirement_intent.source_transition.mutation.installation_key
                )
                target.remove("active-installation", _installation_key(installation), 0)
                target.remove("predecessor", _installation_key(installation), 0)
            elif event.revocation is not None:
                key = _ref_key(event.revocation.instance_revision_ref)
                target.remove("active", key, 0)
                target.remove("draining", key, 0)
                installation = event.revocation.installation_key
                predecessor = _installation_key(installation)
                if target.get("active-installation", predecessor) == [key]:
                    target.remove("active-installation", predecessor, 0)
                for raw in target.get("predecessor", predecessor):
                    if (
                        PluginRetirementIntentV1.from_dict(
                            decode_index_record(raw)
                        ).instance_revision_ref
                        == event.revocation.instance_revision_ref
                    ):
                        target.remove("predecessor", predecessor, 0)
            elif event.completion is not None:
                target.remove(
                    "draining", _ref_key(event.completion.instance_revision_ref), 0
                )
            target.checkpoint(event.journal_revision)

        update_index(index, advance)

    def acquire_current_family(
        self,
        installation_keys: tuple[PluginInstallationKeyV1, ...],
        *,
        lease_kind: PluginInstanceLeaseKind,
        operation_id: str,
        idempotency_key: str,
        holder_reference: str,
        expected_ref: PluginInstanceRevisionRef | None = None,
        _admission: _FamilyAdmission | None = None,
    ) -> PluginInstanceLeaseFamilyV1:
        if _admission is not None:
            _admission.created = None
        if lease_kind not in _ROOT_ACQUISITION_KINDS:
            raise ValueError("Unsupported root Plugin Instance lease kind")
        keys = _canonical_installation_keys(installation_keys)
        if expected_ref is not None and len(keys) != 1:
            raise ValueError("A pinned Instance requires one Installation")
        if lease_kind in {"independent", "owner_generation"} and len(keys) != 1:
            raise ValueError("Plugin Instance lease kind requires one Installation")
        for value, name in (
            (operation_id, "lease operation id"),
            (idempotency_key, "lease idempotency key"),
            (holder_reference, "lease holder reference"),
        ):
            _require_nonempty(value, name=name)
        with ExitStack() as locks:
            reserved = locks.enter_context(gc_session_guard(self._gc_gate))
            locks.enter_context(
                journal_file_lock(
                    self._operation_path,
                    "exclusive",
                    lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                )
            )
            with self._session_access(keys) as (index, full, desired):
                assert desired is not None
                if expected_ref is not None:
                    self._require_selection(desired, keys[0], expected_ref)
                if index is None or not index.current:
                    assert full is not None
                    replayed = full
                else:
                    replayed = _empty_replay()
                    for key in keys:
                        ref = desired.installation(key).selection.instance_revision_ref
                        if ref is not None:
                            for raw in index.get("active", _ref_key(ref)):
                                activation = PluginInstanceActivationV1.from_dict(
                                    decode_index_record(raw)
                                )
                                if (
                                    activation.instance_revision_ref != ref
                                    or activation.installation_key != key
                                ):
                                    raise _corrupt(
                                        self._path, "Inconsistent activation index"
                                    )
                                replayed.instances[ref] = _MutableInstance(
                                    activation,
                                    "ACTIVE",
                                    None,
                                    None,
                                    None,
                                    set(),
                                )
                repeated = (
                    _indexed_operation(index, operation_id, idempotency_key, self._path)
                    if (index is not None and index.current)
                    else self._existing_operation(
                        replayed,
                        operation_id=operation_id,
                        idempotency_key=idempotency_key,
                    )
                )
                if repeated is not None:
                    family = repeated.family
                    if (
                        family is None
                        or family.lease_kind != lease_kind
                        or family.holder_reference != holder_reference
                        or tuple(member.installation_key for member in family.members)
                        != keys
                        or family.parent_family_id is not None
                        or (
                            expected_ref is not None
                            and family.members[0].instance_revision_ref != expected_ref
                        )
                    ):
                        raise _conflict(
                            self._path,
                            "Plugin Instance acquisition identity was reused",
                        )
                    if (
                        index.contains("released", family.family_id)
                        if index is not None and index.current
                        else replayed.families[family.family_id].release is not None
                    ):
                        raise _transition_error(
                            self._path,
                            "Plugin Instance acquisition was already released",
                        )
                    self._require_usable_family(family, index, replayed)
                    return family
                subjects = tuple(
                    self._current_active_subject(
                        replayed,
                        desired,
                        installation_key,
                    )
                    for installation_key in keys
                )
                if any(package in reserved for _, _, package in subjects):
                    raise PluginInstanceRuntimeError(
                        "Plugin Package Revision is reserved for GC",
                        code="plugin_package_gc_reserved",
                        path=self._path,
                    )
                family = PluginInstanceLeaseFamilyV1.create(
                    lease_kind=lease_kind,
                    operation_id=operation_id,
                    idempotency_key=idempotency_key,
                    holder_reference=holder_reference,
                    parent_family_id=None,
                    source_inventory_revision=desired.inventory_revision,
                    member_subjects=subjects,
                )
                if family.family_id in replayed.families or (
                    index is not None
                    and index.current
                    and _known_family(index, family.family_id)
                ):
                    raise _conflict(
                        self._path,
                        "Plugin Instance lease family id was reused",
                    )
                event = PluginInstanceRuntimeEventV1.family_acquired(
                    journal_revision=(
                        index.revision
                        if index is not None and index.current
                        else len(replayed.events)
                    )
                    + 1,
                    family=family,
                )
                if index is not None and index.current:
                    release = None
                    if _admission is not None and lease_kind == "session_membership":
                        candidate = _admission.release_for(family)
                        # Check both namespaces before the durable append.
                        # The acquisition itself must not consume either key.
                        if (
                            candidate.family_id == family.family_id
                            and candidate.operation_id != operation_id
                            and candidate.idempotency_key != idempotency_key
                            and _identity_rows(
                                index, candidate.operation_id, candidate.idempotency_key
                            ) == (None, None)
                        ):
                            release = candidate
                    self._append_indexed_event(index, event)
                    if release is not None and index.current and index.revision == event.journal_revision:
                        self._local_root = _LocalRoot(
                            family, release, index.revision,
                            tuple(zip(index.paths, index.source_identities, strict=True)),
                        )
                else:
                    self._append_and_apply_unlocked(replayed, event)
                if _admission is not None:
                    _admission.created = family.family_id
                return family

    def derive_agent_membership(
        self,
        parent_family_id: str,
        *,
        operation_id: str,
        idempotency_key: str,
        holder_reference: str,
    ) -> PluginInstanceLeaseFamilyV1:
        _require_sha256(parent_family_id, name="parent family id")
        for value, name in (
            (operation_id, "lease operation id"),
            (idempotency_key, "lease idempotency key"),
            (holder_reference, "lease holder reference"),
        ):
            _require_nonempty(value, name=name)
        with ExitStack() as locks:
            reserved = locks.enter_context(gc_session_guard(self._gc_gate))
            locks.enter_context(
                journal_file_lock(
                    self._operation_path,
                    "exclusive",
                    lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                )
            )
            with self._session_access() as (index, replayed, _):
                if index is not None and index.current:
                    repeated = _indexed_operation(
                        index, operation_id, idempotency_key, self._path
                    )
                    rows = index.get("family", parent_family_id)
                    parent = (
                        PluginInstanceLeaseFamilyV1.from_dict(
                            decode_index_record(rows[0])
                        )
                        if rows
                        else None
                    )
                    if index.contains("released", parent_family_id):
                        parent = None
                    revision = index.revision
                else:
                    assert replayed is not None
                    repeated = self._existing_operation(
                        replayed,
                        operation_id=operation_id,
                        idempotency_key=idempotency_key,
                    )
                    row = replayed.families.get(parent_family_id)
                    parent = row.family if row and row.release is None else None
                    revision = len(replayed.events)
                if repeated is not None:
                    family = repeated.family
                    if (
                        family is None
                        or family.lease_kind != "agent_membership"
                        or family.parent_family_id != parent_family_id
                        or family.holder_reference != holder_reference
                    ):
                        raise _conflict(
                            self._path,
                            "Plugin Instance derivation identity was reused",
                        )
                    if (
                        index.contains("released", family.family_id)
                        if index is not None and index.current
                        else replayed is not None
                        and replayed.families[family.family_id].release is not None
                    ):
                        raise _transition_error(
                            self._path,
                            "Plugin Instance derivation was already released",
                        )
                    self._require_usable_family(family, index, replayed)
                    return family
                if (
                    parent is None
                    or parent.family_id != parent_family_id
                    or parent.lease_kind
                    not in {"session_membership", "agent_membership"}
                ):
                    raise _transition_error(
                        self._path,
                        "Agent membership requires an open membership parent",
                    )
                self._require_usable_family(parent, index, replayed)
                subjects = tuple(
                    (
                        member.installation_key,
                        member.instance_revision_ref,
                        member.package_revision,
                    )
                    for member in parent.members
                )
                if any(package in reserved for _, _, package in subjects):
                    raise PluginInstanceRuntimeError(
                        "Plugin Package Revision is reserved for GC",
                        code="plugin_package_gc_reserved",
                        path=self._path,
                    )
                family = PluginInstanceLeaseFamilyV1.create(
                    lease_kind="agent_membership",
                    operation_id=operation_id,
                    idempotency_key=idempotency_key,
                    holder_reference=holder_reference,
                    parent_family_id=parent_family_id,
                    source_inventory_revision=None,
                    member_subjects=subjects,
                )
                if (
                    _known_family(index, family.family_id)
                    if index is not None and index.current
                    else replayed is not None and family.family_id in replayed.families
                ):
                    raise _conflict(
                        self._path,
                        "Plugin Instance lease family id was reused",
                    )
                event = PluginInstanceRuntimeEventV1.family_acquired(
                    journal_revision=revision + 1,
                    family=family,
                )
                if index is not None and index.current:
                    self._append_indexed_event(index, event)
                else:
                    assert replayed is not None
                    self._append_and_apply_unlocked(replayed, event)
                return family

    def begin_drain(
        self,
        retirement_intent: PluginRetirementIntentV1,
    ) -> PluginInstanceRuntimeSnapshotV1:
        if not isinstance(retirement_intent, PluginRetirementIntentV1):
            raise TypeError("Plugin retirement intent is required")
        with journal_file_lock(
            self._operation_path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            sources = self._load_sources()
            source_intent = sources.intents.get(retirement_intent.retirement_id)
            retirement_set = sources.retirement_sets.retirement_set(
                retirement_intent.retirement_id
            )
            if (
                source_intent != retirement_intent
                or retirement_set is None
                or retirement_set.intent != retirement_intent
            ):
                raise _corrupt(
                    self._path,
                    "Plugin Instance drain lacks exact retirement evidence",
                )
            with (
                journal_file_lock(
                    self._path,
                    "exclusive",
                    lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                ),
                self._session_index() as index,
            ):
                replayed = self._management_view(index, sources)
                replayed.include_holders(retirement_intent.instance_revision_ref)
                current = replayed.instances.get(
                    retirement_intent.instance_revision_ref
                )
                if current is None:
                    raise _transition_error(
                        self._path,
                        "Retirement intent cannot manufacture Instance activation",
                    )
                if current.retirement_intent is not None:
                    if current.retirement_intent != retirement_intent:
                        raise _conflict(
                            self._path,
                            "Plugin Instance retirement intent was replaced",
                        )
                    return _snapshot_instance(current)
                if current.state != "ACTIVE":
                    raise _transition_error(
                        self._path,
                        "Only an ACTIVE Plugin Instance can begin graceful drain",
                    )
                event = PluginInstanceRuntimeEventV1.drain_started(
                    journal_revision=replayed.revision + 1,
                    retirement_intent=retirement_intent,
                )
                self._append_and_apply_unlocked(replayed, event)
                return _snapshot_instance(current)

    def begin_revoke(
        self,
        revocation: PluginInstanceRevocationV1,
    ) -> PluginInstanceRuntimeSnapshotV1:
        """Enter REVOKING through the ordinary Product-host authority."""

        return self._begin_security_revocation(revocation)

    def apply_accepted_security_revocations(
        self,
        revocations: tuple[PluginInstanceRevocationV1, ...],
    ) -> tuple[PluginInstanceRuntimeSnapshotV1, ...]:
        """Recover exact write-ahead security acceptances through this host."""

        if not revocations or any(
            not isinstance(item, PluginInstanceRevocationV1) for item in revocations
        ):
            raise TypeError("Accepted Plugin Instance revocations are required")
        if len(revocations) != len(set(revocations)):
            raise ValueError("Accepted Plugin Instance revocations must be unique")
        accepted = set(self._security_acceptances.accepted_revocations())
        if any(item not in accepted for item in revocations):
            raise _unavailable(
                self._path,
                "Plugin Instance security revocation was not durably accepted",
            )
        return tuple(self._begin_security_revocation(item) for item in revocations)

    def _begin_security_revocation(
        self,
        revocation: PluginInstanceRevocationV1,
    ) -> PluginInstanceRuntimeSnapshotV1:
        if not isinstance(revocation, PluginInstanceRevocationV1):
            raise TypeError("Plugin Instance revocation is required")
        with journal_file_lock(
            self._operation_path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            sources = self._load_sources()
            with (
                journal_file_lock(
                    self._path,
                    "exclusive",
                    lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                ),
                self._session_index() as index,
            ):
                replayed = self._management_view(index, sources)
                replayed.include_holders(revocation.instance_revision_ref)
                repeated = self._existing_operation(
                    replayed,
                    operation_id=revocation.operation_id,
                    idempotency_key=revocation.idempotency_key,
                )
                if repeated is not None:
                    if repeated.revocation != revocation:
                        raise _conflict(
                            self._path,
                            "Plugin Instance revocation identity was reused",
                        )
                    repeated_instance = replayed.instances[
                        revocation.instance_revision_ref
                    ]
                    return _snapshot_instance(repeated_instance)
                current = replayed.instances.get(revocation.instance_revision_ref)
                if (
                    current is None
                    or current.activation.installation_key
                    != revocation.installation_key
                ):
                    raise _transition_error(
                        self._path,
                        "Plugin Instance revocation requires activation",
                    )
                if current.state not in {"ACTIVE", "DRAINING"}:
                    raise _transition_error(
                        self._path,
                        "Plugin Instance cannot enter REVOKING from current state",
                    )
                event = PluginInstanceRuntimeEventV1.revoke_started(
                    journal_revision=replayed.revision + 1,
                    revocation=revocation,
                )
                self._append_and_apply_unlocked(replayed, event)
                return _snapshot_instance(current)

    def release_family(
        self,
        release: PluginInstanceLeaseFamilyReleaseV1,
    ) -> PluginInstanceLeaseFamilyReleaseV1:
        result = self.release_leaf(release)
        assert result is not None
        return result

    def release_leaf(
        self,
        release: PluginInstanceLeaseFamilyReleaseV1,
        *,
        before_release: Callable[[], None] | None = None,
        defer_parent: bool = False,
        blocking: bool = True,
    ) -> PluginInstanceLeaseFamilyReleaseV1 | None:
        """Check or settle owner evidence under the same lock as publication.

        Recovery also keeps a dead parent's evidence while a child remains.
        """
        if not isinstance(release, PluginInstanceLeaseFamilyReleaseV1):
            raise TypeError("Plugin Instance lease family release is required")
        with journal_file_lock(
            self._operation_path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            blocking=blocking,
        ):
            local = self._local_root
            if local is not None and (not blocking or local.release != release):
                local = None
            with self._session_access(blocking=blocking, local=local) as (index, replayed, _):
                if index is None and replayed is None:
                    # No append since acquisition implies no child, release or
                    # operation-key reuse. Durable owners still live separately.
                    assert local is not None
                    if before_release is not None:
                        before_release()
                    append_jsonl_record(
                        self._path,
                        PluginInstanceRuntimeEventV1.family_released(
                            journal_revision=local.revision + 1, release=release,
                        ),
                        record_codec=PLUGIN_INSTANCE_RUNTIME_EVENT_CODEC,
                        format_profile=SORTED_UNICODE_JSONL_FORMAT,
                        durability=self._unlocked_durability,
                    )
                    self._local_root = None
                    return release
                key = release.family_id
                if index is not None and index.current:
                    repeated = _indexed_operation(
                        index,
                        release.operation_id,
                        release.idempotency_key,
                        self._path,
                    )
                    rows = index.get("family", key)
                    family = (
                        PluginInstanceLeaseFamilyV1.from_dict(
                            decode_index_record(rows[0])
                        )
                        if rows
                        else None
                    )
                    released = index.contains("released", key)
                    has_children = index.contains("child", key)
                    revision = index.revision
                else:
                    assert replayed is not None
                    repeated = self._existing_operation(
                        replayed,
                        operation_id=release.operation_id,
                        idempotency_key=release.idempotency_key,
                    )
                    row = replayed.families.get(key)
                    family = row.family if row else None
                    released = row is not None and row.release is not None
                    has_children = bool(replayed.open_children.get(key))
                    revision = len(replayed.events)
                if repeated is not None:
                    if repeated.release != release:
                        raise _conflict(
                            self._path, "Plugin Instance release identity was reused"
                        )
                    return release
                if released:
                    raise _conflict(
                        self._path,
                        "Plugin Instance lease family has different release evidence",
                    )
                if family is None:
                    raise _transition_error(
                        self._path, "Plugin Instance lease family does not exist"
                    )
                if family.family_id != key:
                    raise _corrupt(self._path, "Inconsistent family index")
                if has_children:
                    if defer_parent:
                        return None
                    raise _transition_error(
                        self._path, "Plugin Instance parent family has an open child"
                    )
                if family.lease_kind == "direct_host":
                    for member in family.members:
                        ref = member.instance_revision_ref
                        if index is not None and index.current:
                            active = index.contains("active", _ref_key(ref))
                        else:
                            assert replayed is not None
                            active = replayed.instances[ref].state == "ACTIVE"
                        if active:
                            raise _transition_error(
                                self._path,
                                "ACTIVE Plugin Instance cannot release its direct host",
                            )
                if before_release is not None:
                    before_release()
                event = PluginInstanceRuntimeEventV1.family_released(
                    journal_revision=revision + 1,
                    release=release,
                )
                if index is not None and index.current:
                    self._append_indexed_event(index, event, released=family)
                else:
                    assert replayed is not None
                    self._append_and_apply_unlocked(replayed, event)
                self._local_root = None
                return release

    def complete_retirement(
        self,
        completion: PluginInstanceRetirementCompletionV1,
    ) -> PluginInstanceRuntimeSnapshotV1:
        if not isinstance(completion, PluginInstanceRetirementCompletionV1):
            raise TypeError("Plugin Instance retirement completion is required")
        with journal_file_lock(
            self._operation_path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            sources = self._load_sources()
            with (
                journal_file_lock(
                    self._path,
                    "exclusive",
                    lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                ),
                self._session_index() as index,
            ):
                replayed = self._management_view(index, sources)
                replayed.include_holders(completion.instance_revision_ref)
                repeated = self._existing_operation(
                    replayed,
                    operation_id=completion.operation_id,
                    idempotency_key=completion.idempotency_key,
                )
                if repeated is not None:
                    if repeated.completion != completion:
                        raise _conflict(
                            self._path,
                            "Plugin Instance completion identity was reused",
                        )
                    return _snapshot_instance(
                        replayed.instances[completion.instance_revision_ref]
                    )
                current = replayed.instances.get(completion.instance_revision_ref)
                if (
                    current is None
                    or current.activation.installation_key
                    != completion.installation_key
                ):
                    raise _transition_error(
                        self._path,
                        "Plugin Instance completion requires activation",
                    )
                if current.open_family_ids:
                    raise _transition_error(
                        self._path,
                        "Plugin Instance retirement is blocked by open leases",
                    )
                if completion.completion_kind == "graceful":
                    intent = current.retirement_intent
                    retirement_set = sources.retirement_sets.retirement_set(
                        completion.coordination_id
                    )
                    if (
                        current.state != "DRAINING"
                        or intent is None
                        or intent.retirement_id != completion.coordination_id
                        or retirement_set is None
                        or retirement_set.intent != intent
                        or retirement_set.state != "succeeded"
                    ):
                        raise _transition_error(
                            self._path,
                            "Graceful Plugin Instance retirement is not ready",
                        )
                else:
                    revocation = current.revocation
                    if (
                        current.state != "REVOKING"
                        or revocation is None
                        or revocation.revocation_id != completion.coordination_id
                    ):
                        raise _transition_error(
                            self._path,
                            "Security Plugin Instance retirement is not ready",
                        )
                event = PluginInstanceRuntimeEventV1.retired(
                    journal_revision=replayed.revision + 1,
                    completion=completion,
                )
                self._append_and_apply_unlocked(replayed, event)
                return _snapshot_instance(current)

    @contextmanager
    def _inventory_read(self) -> Iterator[tuple[_ReplayedInstanceRuntime, _SourceEvidence]]:
        with journal_file_read_lock(
            self._operation_path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            create_lock=self._load_policy.create_lock,
        ):
            sources = self._load_sources()
            with (
                journal_file_read_lock(
                    self._path,
                    "exclusive",
                    lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                    create_lock=self._load_policy.create_lock,
                ),
                self._session_index() as index,
            ):
                yield self._management_view(index, sources), sources

    def host_cleanup_sources(
        self, family_id: str | None, *, desired_state: object, retirement_sets: object,
        owners: tuple[PluginInstanceLeaseFamilyV1, ...] = (),
    ) -> _HostCleanupSources | None:
        """Only share control evidence when both consumers have identical sources."""
        if (
            self._desired_state is not desired_state
            or self._retirement_sets is not retirement_sets
            or not self._load_policy.create_lock
        ):
            return None
        with self._inventory_read() as (replayed, sources):
            if (
                replayed.lookup is None
                or sources.desired_snapshot.inventory_revision != len(sources.desired_transitions)
            ):
                return None
            index = replayed.lookup
            events = replayed.events
            family = None
            instance = None
            requested = {owner.family_id: owner for owner in owners}
            if family_id is not None:
                row = replayed.families.get(family_id)
                if row is not None:
                    if row.release is None:
                        family = row.family
                else:
                    current = index.get("family", family_id)
                    if current:
                        family = PluginInstanceLeaseFamilyV1.from_dict(decode_index_record(current[0]))
                        if family.family_id != family_id or family.lease_kind != "owner_generation":
                            return None
                        requested[family_id] = family
                if family is not None:
                    ref = family.members[0].instance_revision_ref
                    replayed.include_holders(ref)
                    instance = _snapshot_instance(replayed.instances[ref])
            for owner in requested.values():
                if not self._include_cleanup_owner(index, owner, events):
                    return None
            if requested:
                events.sort(key=lambda event: event.journal_revision)
            return _HostCleanupSources(
                sources.desired_snapshot,
                _HostCleanupHistory(replayed.revision, tuple(events), family, instance),
                sources.retirement_sets,
            )

    def _include_cleanup_owner(
        self, index: JournalIndex, owner: PluginInstanceLeaseFamilyV1,
        events: list[PluginInstanceRuntimeEventV1],
    ) -> bool:
        """Resolve one exact owner interval without scanning Session events."""
        if owner.lease_kind != "owner_generation":
            return False
        acquired = _indexed_operation(index, owner.operation_id, owner.idempotency_key, self._path)
        if acquired is None or acquired.family != owner or acquired.journal_revision > index.revision:
            return False
        events.append(acquired)
        closed = index.get("released", owner.family_id)
        if not closed:
            active = index.get("family", owner.family_id)
            return len(active) == 1 and PluginInstanceLeaseFamilyV1.from_dict(
                decode_index_record(active[0])
            ) == owner
        if len(closed) != 1 or not closed[0] or index.contains("family", owner.family_id):
            return False
        released = PluginInstanceRuntimeEventV1.from_dict(decode_index_record(closed[0]))
        if (
            released.release is None
            or released.release.family_id != owner.family_id
            or not acquired.journal_revision < released.journal_revision <= index.revision
        ):
            return False
        events.append(released)
        return True

    def instance_snapshot(
        self, ref: PluginInstanceRevisionRef
    ) -> PluginInstanceRuntimeSnapshotV1 | None:
        """Read the complete holder IDs for one revision under the inventory locks."""
        with self._inventory_read() as (replayed, _):
            current = replayed.instances.get(ref)
            if current is None:
                return None
            replayed.include_holders(ref)
            return _snapshot_instance(current)

    def snapshot(self) -> PluginInstanceRuntimeInventorySnapshotV1:
        with self._inventory_read() as (replayed, _):
            if replayed.lookup is not None:
                for (raw,) in replayed.lookup.db.execute(
                    "SELECT payload FROM entries WHERE kind='family'"
                ):
                    family = PluginInstanceLeaseFamilyV1.from_dict(
                        decode_index_record(raw)
                    )
                    if family.lease_kind != "direct_host":
                        replayed.families[family.family_id] = _MutableFamily(
                            family, None
                        )
                        for member in family.members:
                            replayed.instances[
                                member.instance_revision_ref
                            ].open_family_ids.add(family.family_id)
            return _snapshot_inventory(replayed)

    def events(self) -> tuple[PluginInstanceRuntimeEventV1, ...]:
        with journal_file_read_lock(
            self._operation_path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            create_lock=self._load_policy.create_lock,
        ):
            sources = self._load_sources()
            with journal_file_read_lock(
                self._path,
                "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                create_lock=self._load_policy.create_lock,
            ):
                replayed = self._load_and_replay_unlocked()
                self._validate_sources(replayed, sources)
                return tuple(replayed.events)

    def _require_selection(
        self,
        desired: PluginDesiredStateSnapshotV1,
        key: PluginInstallationKeyV1,
        expected: PluginInstanceRevisionRef,
    ) -> None:
        """Validate the caller's observed generation under the operation lock."""
        selection = desired.installation(key).selection
        if (
            selection.desired_state != "installed_enabled"
            or selection.instance_revision_ref != expected
        ):
            raise _unavailable(self._path, "Plugin Instance selection changed before admission")

    def _current_active_subject(
        self,
        replayed: _ReplayedInstanceRuntime,
        desired_snapshot: PluginDesiredStateSnapshotV1,
        installation_key: PluginInstallationKeyV1,
    ) -> tuple[
        PluginInstallationKeyV1,
        PluginInstanceRevisionRef,
        PluginPackageRevisionRefV1,
    ]:
        selection = desired_snapshot.installation(installation_key).selection
        instance_ref = selection.instance_revision_ref
        package_revision = selection.package_revision
        if (
            selection.desired_state != "installed_enabled"
            or instance_ref is None
            or package_revision is None
        ):
            raise _unavailable(
                self._path,
                "Plugin Installation has no current enabled Instance",
            )
        current = replayed.instances.get(instance_ref)
        self._require_not_security_accepted((instance_ref,))
        if current is None or current.state != "ACTIVE":
            raise _unavailable(
                self._path,
                "Current Plugin Instance cannot serve a new acquisition",
            )
        if current.activation.package_revision != package_revision:
            raise _corrupt(
                self._path,
                "Current Plugin Instance Package Revision is inconsistent",
            )
        return installation_key, instance_ref, package_revision

    def _security_accepted(
        self,
        instance_revision_refs: tuple[PluginInstanceRevisionRef, ...],
    ) -> bool:
        source = self._security_acceptances
        check = getattr(source, "blocks_acquisition", None)
        if callable(check):
            return bool(check(instance_revision_refs))
        return any(
            item.instance_revision_ref in instance_revision_refs
            for item in source.accepted_revocations()
        )

    def _require_usable_family(
        self,
        family: PluginInstanceLeaseFamilyV1,
        index: JournalIndex | None,
        replayed: _ReplayedInstanceRuntime | None,
    ) -> None:
        """An open family survives graceful drain, never direct revocation."""
        refs = tuple(member.instance_revision_ref for member in family.members)
        self._require_not_security_accepted(refs)
        for ref in refs:
            if index is not None and index.current:
                key = _ref_key(ref)
                allowed = index.contains("active", key) or index.contains("draining", key)
            else:
                assert replayed is not None
                allowed = replayed.instances[ref].state in {"ACTIVE", "DRAINING"}
            if not allowed:
                raise _transition_error(
                    self._path,
                    "Plugin Instance cannot serve an existing membership in its current state",
                )

    def _require_not_security_accepted(
        self,
        instance_revision_refs: tuple[PluginInstanceRevisionRef, ...],
    ) -> None:
        if self._security_accepted(instance_revision_refs):
            raise _unavailable(
                self._path,
                "Plugin Instance has a durable security acceptance",
            )

    def _existing_operation(
        self,
        replayed: _ReplayedInstanceRuntime,
        *,
        operation_id: str,
        idempotency_key: str,
    ) -> PluginInstanceRuntimeEventV1 | None:
        if replayed.lookup is not None:
            return _indexed_operation(
                replayed.lookup, operation_id, idempotency_key, self._path
            )
        by_operation = replayed.operation_events.get(operation_id)
        by_idempotency = replayed.idempotency_events.get(idempotency_key)
        if by_operation is None and by_idempotency is None:
            return None
        if by_operation is None or by_idempotency is None:
            raise _conflict(
                self._path,
                "Plugin Instance operation identity was partially reused",
            )
        if by_operation is not by_idempotency:
            raise _conflict(
                self._path,
                "Plugin Instance operation and idempotency identities diverge",
            )
        return by_operation

    def _load_sources(self) -> _SourceEvidence:
        if type(self._desired_state) is PluginDesiredStateLedger:
            snapshot, transitions = self._desired_state.capture()
        else:
            snapshot = self._desired_state.snapshot()
            transitions = self._desired_state.transitions()
        return _SourceEvidence(
            desired_snapshot=snapshot,
            desired_transitions=transitions,
            retirement_intents=self._retirement_intents.snapshot(),
            retirement_sets=self._retirement_sets.snapshot(),
        )

    def _validate_sources(
        self,
        replayed: _ReplayedInstanceRuntime,
        sources: _SourceEvidence,
    ) -> None:
        _validate_instance_sources(replayed, sources, path=self._path)

    def _load_and_replay_unlocked(self) -> _ReplayedInstanceRuntime:
        return _replay(self._load_epoch_records_unlocked().records, path=self._path)

    def _load_epoch_records_unlocked(
        self,
    ) -> PluginGcWriterEpochRecords[PluginInstanceRuntimeEventV1]:
        if not self._path.exists():
            return PluginGcWriterEpochRecords(records=(), sealed=False)
        try:
            snapshot: JsonlSnapshot[
                None, PluginInstanceRuntimeEventV1 | PluginGcWriterEpochSealV1
            ] = load_jsonl(
                self._path,
                record_codec=gc_writer_epoch_codec(PLUGIN_INSTANCE_RUNTIME_EVENT_CODEC),
                format_profile=SORTED_UNICODE_JSONL_FORMAT,
                durability=self._unlocked_durability,
                load_policy=self._load_policy,
            )
            return split_gc_writer_epoch_records(
                snapshot.records,
                journal_kind="instance",
                owner_path=self._path,
                gate=self._gc_gate,
            )
        except PluginGcWriterEpochError as exc:
            raise PluginInstanceRuntimeError(
                str(exc), code=exc.code, path=self._path
            ) from exc
        except JournalFileError as exc:
            raise _runtime_decode_error(self._path, exc) from exc

    def _append_and_apply_unlocked(
        self,
        replayed: _ReplayedInstanceRuntime,
        event: PluginInstanceRuntimeEventV1,
    ) -> None:
        if replayed.lookup is not None:
            _apply_event(
                replayed,
                event,
                path=self._path,
                expected_revision=replayed.revision + 1,
            )
            self._append_indexed_event(replayed.lookup, event)
            return
        append_jsonl_record(
            self._path,
            event,
            record_codec=PLUGIN_INSTANCE_RUNTIME_EVENT_CODEC,
            format_profile=SORTED_UNICODE_JSONL_FORMAT,
            durability=self._unlocked_durability,
        )
        _apply_event(replayed, event, path=self._path)


def _runtime_decode_error(
    path: Path, exc: JournalFileError
) -> PluginInstanceRuntimeError:
    code = (
        exc.code
        if exc.code
        in {
            "invalid_plugin_instance_runtime_record",
            "unsupported_plugin_instance_runtime_record_version",
        }
        else "plugin_instance_runtime_journal_corrupt"
    )
    return PluginInstanceRuntimeError(
        "Plugin Instance runtime journal cannot be decoded", code=code, path=path
    )


def decode_plugin_instance_runtime_capture(
    raw: str,
    *,
    path: Path,
    desired_snapshot: PluginDesiredStateSnapshotV1,
    desired_transitions: tuple[PluginDesiredStateJournalTransition, ...],
    retirement_intents: PluginRetirementIntentSnapshotV1,
    retirement_sets: PluginRetirementSetInventorySnapshotV1,
) -> PluginInstanceRuntimeInventorySnapshotV1:
    """Replay frozen Instance bytes against frozen sources without filesystem I/O."""

    if (
        not isinstance(raw, str)
        or not isinstance(path, Path)
        or not isinstance(desired_snapshot, PluginDesiredStateSnapshotV1)
        or not isinstance(desired_transitions, tuple)
        or not isinstance(retirement_intents, PluginRetirementIntentSnapshotV1)
        or not isinstance(retirement_sets, PluginRetirementSetInventorySnapshotV1)
    ):
        raise TypeError("Plugin Instance capture requires frozen source evidence")
    try:
        oversized = len(raw) > _MAX_CAPTURE_BYTES or len(raw.encode("utf-8")) > (
            _MAX_CAPTURE_BYTES
        )
    except UnicodeError as exc:
        raise _corrupt(path, "Plugin Instance capture is not UTF-8") from exc
    if oversized:
        raise _corrupt(path, "Plugin Instance capture exceeds the size limit")
    if raw and not raw.endswith("\n"):
        raise _corrupt(path, "Plugin Instance capture is incomplete")
    try:
        for line in raw.splitlines():
            if line.strip():
                json.loads(line, object_pairs_hook=_unique_instance_capture_object)
        snapshot: JsonlSnapshot[None, PluginInstanceRuntimeEventV1] = decode_jsonl(
            raw,
            target=path,
            record_codec=PLUGIN_INSTANCE_RUNTIME_EVENT_CODEC,
            load_policy=JournalLoadPolicy(partial_tail="raise", create_lock=False),
        )
    except (JournalFileError, ValueError) as exc:
        raise _corrupt(path, "Plugin Instance capture cannot be decoded") from exc
    replayed = _replay(snapshot.records, path=path)
    _validate_instance_sources(
        replayed,
        _SourceEvidence(
            desired_snapshot=desired_snapshot,
            desired_transitions=desired_transitions,
            retirement_intents=retirement_intents,
            retirement_sets=retirement_sets,
        ),
        path=path,
    )
    return _snapshot_inventory(replayed)


_unique_instance_capture_object = _unique_json_object_hook(
    lambda: "Plugin Instance capture has duplicate JSON keys",
)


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
    replayed: _ReplayedInstanceRuntime,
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


def _event_operation_identity(
    event: PluginInstanceRuntimeEventV1,
) -> tuple[str, str] | None:
    if event.activation is not None:
        return event.activation.operation_id, event.activation.idempotency_key
    if event.family is not None:
        return event.family.operation_id, event.family.idempotency_key
    if event.revocation is not None:
        return event.revocation.operation_id, event.revocation.idempotency_key
    if event.release is not None:
        return event.release.operation_id, event.release.idempotency_key
    if event.completion is not None:
        return event.completion.operation_id, event.completion.idempotency_key
    return None


def _installation_key(installation: PluginInstallationKeyV1) -> str:
    return json.dumps(installation.to_dict(), sort_keys=True)


def _ref_key(ref: PluginInstanceRevisionRef) -> str:
    return json.dumps(ref.to_dict(), sort_keys=True)


def _known_family(index: JournalIndex, key: str) -> bool:
    return index.contains("family", key) or index.contains("released", key)


def _holder_key(family: PluginInstanceLeaseFamilyV1) -> str | None:
    # A lookup hint only. Product policy validates the complete epoch and
    # contribution evidence under the coordination lock before taking action.
    if family.lease_kind != "session_membership":
        return None
    prefix, brace, raw = family.holder_reference.partition("{")
    if not brace:
        return None
    try:
        identifier = decode_index_record(brace + raw).get("sessionId")
    except (ValueError, RecursionError):
        return None
    return json.dumps((prefix, identifier)) if isinstance(identifier, str) else None


def _index_predecessors(
    index: JournalIndex, runtime: _ReplayedInstanceRuntime, sources: _SourceEvidence
) -> None:
    index.db.execute("DELETE FROM entries WHERE kind='predecessor'")
    for intent in sources.retirement_intents.intents:
        instance = runtime.instances.get(intent.instance_revision_ref)
        retirement_set = sources.sets.get(intent.retirement_id)
        if (
            instance is not None
            and instance.state == "ACTIVE"
            and retirement_set is not None
            and retirement_set.intent == intent
        ):
            index.put(
                "predecessor",
                json.dumps(
                    instance.activation.installation_key.to_dict(), sort_keys=True
                ),
                json.dumps(intent.to_dict()),
            )


def _index_operation(
    index: JournalIndex,
    event: PluginInstanceRuntimeEventV1,
    span: bytes | None,
    *,
    released: PluginInstanceLeaseFamilyV1 | None,
    closed_here: set[str] | None = None,
) -> None:
    if event.activation is not None:
        index.put("activated", _ref_key(event.activation.instance_revision_ref), "")
        index.put("activation-id", event.activation.activation_id, "")
    # Open families and control transitions already reconstruct the
    # staged prefix. Retry identities survive release independently.
    identity = _event_operation_identity(event)
    if identity is not None:
        operation, retry = identity
        record = span if span is not None else json.dumps(event.to_dict())
        if operation == retry:
            index.put("identity", operation, record, _BOTH_KEYS)
        else:
            index.put("identity", operation, record, _OPERATION_KEY)
            index.put("identity", retry, record, _RETRY_KEY)
    if event.family is None and (
        released is None or released.lease_kind == "direct_host"
    ):
        index.put("control", "", json.dumps(event.to_dict()), event.journal_revision)

    family = event.activation.direct_host_family if event.activation else event.family
    if family is not None:
        revision = event.journal_revision
        transient = closed_here is not None and family.family_id in closed_here
        if not transient:
            index.put("family", family.family_id, json.dumps(family.to_dict()), revision)
        if family.lease_kind == "direct_host":
            return
        for member in family.members:
            ref = _ref_key(member.instance_revision_ref)
            if not transient:
                index.put("member", ref, family.family_id, revision)
            if family.lease_kind != "agent_membership":
                index.db.execute(
                    "INSERT OR IGNORE INTO entries VALUES('admission',?,?, '')",
                    (ref, family.source_inventory_revision),
                )
        if transient:
            return
        if family.lease_kind == "session_membership":
            index.put("open", family.family_id, "")
            holder = _holder_key(family)
            if holder is not None:
                index.put("holder", holder, family.family_id, revision)
        if family.parent_family_id is not None:
            index.put("child", family.parent_family_id, family.family_id, revision)

    if event.release is not None:
        # Admission and replay already verified this family under the same
        # lock. Its acquisition revision addresses every secondary edge.
        assert released is not None and released.family_id == event.release.family_id
        family_id = released.family_id
        # Only durable owner cleanup needs a historical release boundary.
        # Old writers store an empty tombstone. Never infer its revision.
        evidence: bytes | str = ""
        if released.lease_kind == "owner_generation":
            evidence = span if span is not None else json.dumps(event.to_dict())
        index.put("released", family_id, evidence)
        if closed_here is not None and family_id in closed_here:
            return
        [(acquired,)] = index.db.execute(
            "SELECT rev FROM entries WHERE kind='family' AND key=?", (family_id,)
        ).fetchall()
        index.remove("family", family_id, acquired)
        if released.lease_kind == "direct_host":
            return
        for member in released.members:
            index.remove("member", _ref_key(member.instance_revision_ref), acquired)
        if released.lease_kind == "session_membership":
            index.remove("open", family_id, 0)
            holder = _holder_key(released)
            if holder is not None:
                index.remove("holder", holder, acquired)
        if released.parent_family_id is not None:
            index.remove("child", released.parent_family_id, acquired)


# Within the identity projection the primary key's integer distinguishes
# the two independent namespaces. Equal keys name both in one physical row.
_OPERATION_KEY = 1
_RETRY_KEY = 2
_BOTH_KEYS = _OPERATION_KEY | _RETRY_KEY


def _identity_rows(
    index: JournalIndex, operation: str, retry: str
) -> tuple[bytes | str | None, bytes | str | None]:
    by_operation = by_retry = None
    for key in (operation,) if operation == retry else (operation, retry):
        for role, payload in index.db.execute(
            "SELECT rev,payload FROM entries WHERE kind='identity' AND key=?", (key,)
        ):
            if key == operation and role & _OPERATION_KEY:
                by_operation = payload
            if key == retry and role & _RETRY_KEY:
                by_retry = payload
    return by_operation, by_retry


def _indexed_operation(
    index: JournalIndex,
    operation: str,
    retry: str,
    path: Path,
) -> PluginInstanceRuntimeEventV1 | None:
    by_operation, by_retry = _identity_rows(index, operation, retry)
    if by_operation is None and by_retry is None:
        return None
    if by_operation is None or by_retry is None:
        raise _conflict(path, "Plugin Instance operation identity was partially reused")
    if by_operation != by_retry:
        raise _conflict(
            path, "Plugin Instance operation and idempotency identities diverge"
        )
    event = PluginInstanceRuntimeEventV1.from_dict(
        decode_index_record(read_captured_record(path, by_operation))
    )
    if _event_operation_identity(event) != (operation, retry):
        raise _corrupt(path, "Inconsistent operation index")
    return event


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


def _canonical_installation_keys(
    installation_keys: tuple[PluginInstallationKeyV1, ...],
) -> tuple[PluginInstallationKeyV1, ...]:
    if not isinstance(installation_keys, tuple) or not installation_keys:
        raise ValueError("Plugin Instance acquisition requires Installations")
    if any(not isinstance(key, PluginInstallationKeyV1) for key in installation_keys):
        raise TypeError("Plugin Instance acquisition requires Installation keys")
    if len(installation_keys) != len(set(installation_keys)):
        raise ValueError("Plugin Instance acquisition Installations must be unique")
    return tuple(sorted(installation_keys))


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


def _conflict(path: Path, message: str) -> PluginInstanceRuntimeError:
    return PluginInstanceRuntimeError(
        message,
        code="plugin_instance_runtime_conflict",
        path=path,
    )


def _transition_error(path: Path, message: str) -> PluginInstanceRuntimeError:
    return PluginInstanceRuntimeError(
        message,
        code="invalid_plugin_instance_runtime_transition",
        path=path,
    )


def _unavailable(path: Path, message: str) -> PluginInstanceRuntimeError:
    return PluginInstanceRuntimeError(
        message,
        code="plugin_instance_acquisition_unavailable",
        path=path,
    )


def _corrupt(path: Path, message: str) -> PluginInstanceRuntimeError:
    return PluginInstanceRuntimeError(
        message,
        code="plugin_instance_runtime_journal_corrupt",
        path=path,
    )


__all__ = [
    "decode_plugin_instance_runtime_capture",
    "PluginInstanceDesiredStateSourcePort",
    "PluginInstanceRetirementIntentSourcePort",
    "PluginInstanceRetirementSetSourcePort",
    "PluginInstanceSecurityAcceptanceSourcePort",
    "PluginInstanceRuntimeError",
    "PluginInstanceRuntimeInventorySnapshotV1",
    "PluginInstanceRuntimeLedger",
    "PluginInstanceRuntimeSnapshotV1",
    "plugin_instance_security_acceptance_journal_path",
]


def inspect_gracefully_retired_instance_capture(
    runtime_raw: bytes,
    *,
    runtime_path: Path,
    desired_snapshot: PluginDesiredStateSnapshotV1,
    desired_transitions: tuple[PluginDesiredStateJournalTransition, ...],
    retirements: RetirementCaptureFields,
    maximum_bytes: int,
    error_type: type[Exception],
    label: str,
) -> PluginInstanceRuntimeInventorySnapshotV1:
    """Prove graceful completion and no open family over existing capture decoders."""
    if any(
        not isinstance(raw, bytes) or len(raw) > maximum_bytes
        for raw in (runtime_raw, retirements.intents_raw, retirements.sets_raw)
    ):
        raise error_type(f"{label} capture is invalid")
    try:
        intents = decode_plugin_retirement_intent_capture(
            retirements.intents_raw.decode("utf-8"), path=retirements.intents_path
        )
        sets = decode_plugin_retirement_set_capture(
            retirements.sets_raw.decode("utf-8"),
            path=retirements.sets_path,
            intents=intents,
        )
        runtime = decode_plugin_instance_runtime_capture(
            runtime_raw.decode("utf-8"),
            path=runtime_path,
            desired_snapshot=desired_snapshot,
            desired_transitions=desired_transitions,
            retirement_intents=intents,
            retirement_sets=sets,
        )
    except (
        UnicodeError,
        PluginRetirementError,
        PluginRetirementSetError,
        PluginInstanceRuntimeError,
    ) as exc:
        raise error_type(f"{label} capture cannot be verified") from exc
    if (
        not runtime.instances
        or runtime.open_families
        or any(
            item.state != "RETIRED"
            or item.open_family_ids
            or item.completion is None
            or item.completion.completion_kind != "graceful"
            for item in runtime.instances
        )
    ):
        raise error_type(f"{label} capture retains a live or unproven reference")
    return runtime
