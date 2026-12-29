from __future__ import annotations

import json
import secrets
import stat
import sys
from collections.abc import Callable, Iterator, Mapping
from contextlib import ExitStack, contextmanager, nullcontext
from contextvars import ContextVar
from dataclasses import dataclass, replace
from pathlib import Path
from threading import get_ident
from types import MappingProxyType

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
    JournalIndex,
    advance_projection,
    decode_index_record,
    interactive_session_start,
    journal_index,
    observe_append,
    update_index,
)
from loushang.harness.plugin_management.fencing.epoch import (
    PluginGcWriterEpochError,
    PluginGcWriterEpochRecords,
    PluginGcWriterEpochSealV1,
    gc_writer_epoch_codec,
    split_gc_writer_epoch_records,
)
from loushang.harness.plugin_management.fencing.gate import (
    PluginPackageGcReferenceGatePort,
    gc_reference_guard,
)
from loushang.harness.plugin_management.model.journal_codecs import (
    PLUGIN_DESIRED_STATE_JOURNAL_CODEC,
    PluginDesiredStateJournalTransition,
)
from loushang.harness.plugin_management.model.records import (
    PluginDesiredSelectionV1,
    PluginDesiredStateMutationV1,
    PluginDesiredStateTransitionV1,
    PluginDesiredTransitionKind,
    PluginInstallationKeyV1,
    PluginInstallationStateV1,
)
from loushang.harness.plugin_management.model.updates import (
    PluginDesiredStateUpdateMutationV1,
    PluginDesiredStateUpdateTransitionV2,
)
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef
from loushang.harness.sdk_surface import _restore_module_identities

PluginInstanceIdFactory = Callable[[], str]


class PluginLifecycleError(RuntimeError):
    """Fail-closed desired-state lifecycle error with a stable code."""

    def __init__(self, message: str, *, code: str, path: Path) -> None:
        super().__init__(message)
        self.code = code
        self.path = path


class _TransitionRejected(ValueError):
    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class PluginDesiredStateSnapshotV1:
    inventory_revision: int
    installations: tuple[PluginInstallationStateV1, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.inventory_revision, int)
            or isinstance(self.inventory_revision, bool)
            or self.inventory_revision < 0
        ):
            raise ValueError("Plugin inventory revision must be non-negative")
        expected = tuple(
            sorted(self.installations, key=lambda item: item.installation_key)
        )
        if self.installations != expected:
            raise ValueError("Plugin installation states must be strictly sorted")
        keys = tuple(item.installation_key for item in self.installations)
        if len(keys) != len(set(keys)):
            raise ValueError("Plugin installation states must be unique")

    def installation(
        self,
        key: PluginInstallationKeyV1,
    ) -> PluginInstallationStateV1:
        for state in self.installations:
            if state.installation_key == key:
                return state
        return PluginInstallationStateV1.initial(key)


@dataclass(slots=True)
class _ReplayedLedger:
    transitions: tuple[PluginDesiredStateJournalTransition, ...]
    states: dict[PluginInstallationKeyV1, PluginInstallationStateV1]
    operations: dict[str, PluginDesiredStateJournalTransition]
    idempotency: dict[str, PluginDesiredStateJournalTransition]
    instance_owners: dict[str, PluginInstallationKeyV1]


@dataclass(frozen=True, slots=True)
class _DesiredView:
    transitions: tuple[PluginDesiredStateJournalTransition, ...]
    states: Mapping[PluginInstallationKeyV1, PluginInstallationStateV1]


def _source_identity(path: Path) -> tuple[int, ...] | None:
    try:
        info = path.lstat()
    except OSError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        return None
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


@dataclass(slots=True)
class _RecoveryReads:
    path: Path
    thread: int
    active: bool = True
    owner: PluginDesiredStateLedger | None = None
    gate: PluginPackageGcReferenceGatePort | None = None
    policy: JournalLoadPolicy | None = None
    identity: tuple[int, ...] | None = None
    view: _DesiredView | None = None


_recovery: ContextVar[_RecoveryReads | None] = ContextVar("desired_recovery", default=None)


@contextmanager
def desired_recovery_reads(path: Path) -> Iterator[None]:
    """Share only locked, validated reads within one synchronous preparation."""
    reads = _RecoveryReads(path.absolute(), get_ident())
    token = _recovery.set(reads)
    try:
        yield
    finally:
        # A copied context must neither retain the ledger nor re-arm the scope.
        reads.active = False
        reads.view = reads.owner = reads.gate = reads.policy = None
        _recovery.reset(token)


class PluginDesiredStateLedger:
    """Durable, inert desired-selection and staged-cutover authority for PLC2.

    This ledger owns only management intent and Instance Revision identity. It
    has no live Plugin, Product Session, Graph, registration, or executable-GC
    authority. An optional neutral guard can fence new references during GC.
    """

    def __init__(
        self,
        path: str | Path,
        *,
        instance_id_factory: PluginInstanceIdFactory | None = None,
        gc_gate: PluginPackageGcReferenceGatePort | None = None,
        load_policy: JournalLoadPolicy | None = None,
    ) -> None:
        self._path = Path(path)
        self._instance_id_factory = instance_id_factory or _new_instance_id
        self._gc_gate = gc_gate
        self._unlocked_durability = replace(
            DURABLE_LOCKED_JOURNAL,
            locking=False,
        )
        self._load_policy = load_policy or JournalLoadPolicy(partial_tail="repair")

    @property
    def path(self) -> Path:
        return self._path

    @property
    def gc_gate(self) -> PluginPackageGcReferenceGatePort | None:
        return self._gc_gate

    def seal_gc_writer_epoch(self) -> None:
        """Exclude older and unbound writers before executable GC is enabled."""

        if self._gc_gate is None:
            raise PluginLifecycleError(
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
                        journal_kind="desired",
                        owner_path=self._path,
                        gate=self._gc_gate,
                    ),
                    record_codec=gc_writer_epoch_codec(
                        PLUGIN_DESIRED_STATE_JOURNAL_CODEC
                    ),
                    format_profile=SORTED_UNICODE_JSONL_FORMAT,
                    durability=self._unlocked_durability,
                )

    def gc_writer_epoch_sealed(self) -> bool:
        with journal_file_read_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            create_lock=self._load_policy.create_lock,
        ):
            return self._load_epoch_records_unlocked().sealed

    def _read_unlocked(self) -> _ReplayedLedger | _DesiredView:
        """Only ordinary readers under the original Desired journal lock."""
        reads = _recovery.get()
        if (
            reads is None or not reads.active or reads.thread != get_ident()
            or type(self) is not PluginDesiredStateLedger
            or not self._load_policy.create_lock or reads.path != self._path.absolute()
        ):
            return self._load_and_replay_unlocked()
        if reads.owner is None:
            reads.owner, reads.gate, reads.policy = self, self._gc_gate, self._load_policy
        if (
            reads.owner is not self or reads.gate is not self._gc_gate
            or reads.policy is not self._load_policy
        ):
            return self._load_and_replay_unlocked()
        before = _source_identity(self._path)
        if before is not None and before == reads.identity and reads.view is not None:
            return reads.view
        reads.view = None
        replayed = self._load_and_replay_unlocked()
        if before is not None and before == _source_identity(self._path):
            reads.identity = before
            reads.view = _DesiredView(replayed.transitions, MappingProxyType(replayed.states))
        return replayed

    def snapshot(self) -> PluginDesiredStateSnapshotV1:
        with journal_file_read_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            create_lock=self._load_policy.create_lock,
        ):
            replayed = self._read_unlocked()
        return _snapshot(replayed)

    def session_selection(
        self,
        keys: tuple[PluginInstallationKeyV1, ...],
    ) -> PluginDesiredStateSnapshotV1:
        """Read only requested installations at one inventory revision."""

        with self._selection_view(require_sources=not keys) as (index, replayed):
            if index is not None:
                return _indexed_selection(index, keys)
            assert replayed is not None
            return PluginDesiredStateSnapshotV1(
                len(replayed.transitions),
                tuple(
                    replayed.states[k]
                    for k in sorted(set(keys))
                    if k in replayed.states
                ),
            )

    def session_sources(
        self, product_id: str, scope_id: str, sources: tuple[str, ...]
    ) -> dict[str, PluginInstallationStateV1] | None:
        """Resolve historical aliases to current states, including remove tombstones.

        None preserves the scope-wide ambiguity check, even when the conflicting
        source is not among this request's configured sources.
        """
        scope = json.dumps((product_id, scope_id))
        with self._selection_view(require_sources=True) as (index, replayed):
            if index is None:
                assert replayed is not None
                aliases, conflicts = _source_aliases(replayed.transitions)
                if scope in conflicts:
                    return None
                return {
                    name: replayed.states[key]
                    for name in sources
                    if (key := aliases.get(json.dumps((product_id, scope_id, name))))
                    is not None
                }
            if index.contains("source-conflict", scope):
                return None
            found = {}
            for name in set(sources):
                rows = index.get(
                    "source-owner", json.dumps((product_id, scope_id, name))
                )
                if not rows:
                    continue
                [raw] = rows
                key = PluginInstallationKeyV1.from_dict(decode_index_record(raw))
                if (key.product_id, key.scope_id) != (product_id, scope_id):
                    raise ValueError("Unexpected indexed source scope")
                [state] = _indexed_selection(index, (key,)).installations
                found[name] = state
            return found

    def prepare_session_selection(self) -> None:
        """Revalidate selection and provenance after an offline writer seal."""
        with self._selection_view(require_sources=True, require_origin=True):
            pass

    def uses_session_projection(self) -> bool:
        return (
            sys.platform == "linux"
            and self._load_policy.create_lock
            and interactive_session_start()
        )

    def session_installation(
        self, key: PluginInstallationKeyV1, *, strict: bool = False
    ) -> tuple[PluginDesiredStateSnapshotV1, PluginDesiredStateJournalTransition | None]:
        """Read one installation and its latest install/update under the same lock."""
        with self._selection_view(require_origin=True, strict=strict) as (index, replayed):
            if index is None:
                assert replayed is not None
                origin = next(
                    (
                        item for item in reversed(replayed.transitions)
                        if item.committed_state.installation_key == key and _is_origin(item)
                    ),
                    None,
                )
                return PluginDesiredStateSnapshotV1(
                    len(replayed.transitions),
                    (replayed.states[key],) if key in replayed.states else (),
                ), origin
            snapshot = _indexed_selection(index, (key,))
            rows = index.get("origin", json.dumps(key.to_dict(), sort_keys=True))
            if not rows:
                return snapshot, None
            [raw] = rows
            origin = PLUGIN_DESIRED_STATE_JOURNAL_CODEC.decode_record(decode_index_record(raw))
            if (
                origin.committed_state.installation_key != key
                or not _is_origin(origin)
                or origin.inventory_revision > snapshot.inventory_revision
            ):
                raise ValueError("Invalid indexed installation origin")
            return snapshot, origin

    @contextmanager
    def _selection_view(
        self, *, require_sources: bool = False, require_origin: bool = False, strict: bool = False
    ) -> Iterator[tuple[JournalIndex | None, _ReplayedLedger | _DesiredView | None]]:
        with (
            journal_file_read_lock(
                self._path,
                "shared" if strict else "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                create_lock=not strict and self._load_policy.create_lock,
            ),
            (
                journal_index(self._path.resolve(), gate=self._gc_gate, admission=True)
                if self._load_policy.create_lock
                else nullcontext(None)
            ) as index,
        ):
            if (
                index is not None
                and index.current
                and (not require_origin or _has_origins(index))
                and (not require_sources or _has_aliases(index))
            ):
                yield index, None
                return
            if index is not None:
                index.bind_replay_sources()
            replayed = (
                self._load_and_replay_unlocked(
                    load_policy=JournalLoadPolicy(partial_tail="raise", create_lock=False)
                )
                if strict else self._read_unlocked()
            )

            def rebuild(target: JournalIndex) -> None:
                if target.current:
                    # Upgrade an older selection-only checkpoint in one commit.
                    target.db.execute("DELETE FROM entries")
                for key, item in replayed.states.items():
                    target.put(
                        "selection",
                        json.dumps(key.to_dict(), sort_keys=True),
                        json.dumps(item.to_dict()),
                    )
                owners, conflicts = _source_aliases(replayed.transitions)
                for identity, key in owners.items():
                    target.put("source-owner", identity, json.dumps(key.to_dict()))
                for scope in conflicts:
                    target.put("source-conflict", scope, "")
                revision = len(replayed.transitions)
                target.put("source-revision", "", str(revision))
                origins = {
                    t.committed_state.installation_key: t
                    for t in replayed.transitions if _is_origin(t)
                }
                for key, origin in origins.items():
                    target.put(
                        "origin", json.dumps(key.to_dict(), sort_keys=True),
                        json.dumps(origin.to_dict()),
                    )
                target.put("origin-revision", "", str(revision))
                target.checkpoint(revision)

            update_index(index, rebuild)
            yield None, replayed

    def capture(
        self,
    ) -> tuple[
        PluginDesiredStateSnapshotV1,
        tuple[PluginDesiredStateJournalTransition, ...],
    ]:
        """Capture the snapshot and its exact transition history under one lock."""

        with journal_file_read_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            create_lock=self._load_policy.create_lock,
        ):
            replayed = self._read_unlocked()
        return _snapshot(replayed), replayed.transitions

    def capture_read_only(
        self,
    ) -> tuple[
        PluginDesiredStateSnapshotV1,
        tuple[PluginDesiredStateJournalTransition, ...],
    ]:
        """Capture selection and provenance without creating or repairing state."""

        with journal_file_read_lock(
            self._path,
            "shared",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            create_lock=False,
        ):
            replayed = self._load_and_replay_unlocked(
                load_policy=JournalLoadPolicy(partial_tail="raise", create_lock=False)
            )
        return _snapshot(replayed), replayed.transitions

    def transitions(self) -> tuple[PluginDesiredStateJournalTransition, ...]:
        with journal_file_read_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            create_lock=self._load_policy.create_lock,
        ):
            return self._read_unlocked().transitions

    def commit(
        self,
        mutation: PluginDesiredStateMutationV1,
    ) -> PluginDesiredStateTransitionV1:
        if not isinstance(mutation, PluginDesiredStateMutationV1):
            raise TypeError("Plugin desired-state mutation is required")
        with ExitStack() as locks:
            reserved = locks.enter_context(gc_reference_guard(self._gc_gate))
            locks.enter_context(
                journal_file_lock(
                    self._path,
                    "exclusive",
                    lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                )
            )
            replayed = self._load_and_replay_unlocked()
            repeated = self._repeat_result(replayed, mutation)
            if repeated is not None:
                if not isinstance(repeated, PluginDesiredStateTransitionV1):
                    raise PluginLifecycleError(
                        "Plugin operation identity belongs to an update mutation",
                        code="plugin_management_operation_conflict",
                        path=self._path,
                    )
                return repeated

            head = len(replayed.transitions)
            if mutation.expected_inventory_revision != head:
                raise PluginLifecycleError(
                    "Expected Plugin inventory revision does not match current head",
                    code="plugin_inventory_revision_conflict",
                    path=self._path,
                )

            previous = replayed.states.get(
                mutation.installation_key,
                PluginInstallationStateV1.initial(mutation.installation_key),
            )
            try:
                kind, committed, fresh_instance_id = _apply_mutation(
                    previous,
                    mutation,
                    fresh_instance_id=self._issue_instance_id(
                        replayed.instance_owners,
                        required=_requires_fresh_instance(previous, mutation),
                    ),
                )
            except _TransitionRejected as exc:
                raise PluginLifecycleError(
                    str(exc),
                    code=exc.code,
                    path=self._path,
                ) from exc
            except PluginLifecycleError:
                raise
            except (TypeError, ValueError) as exc:
                raise PluginLifecycleError(
                    f"Invalid Plugin desired-state transition: {exc}",
                    code="invalid_plugin_lifecycle_transition",
                    path=self._path,
                ) from exc
            if committed.selection.package_revision in reserved:
                raise PluginLifecycleError(
                    "Plugin Package Revision is reserved for GC",
                    code="plugin_package_gc_reserved",
                    path=self._path,
                )
            if fresh_instance_id is not None:
                owner = replayed.instance_owners.get(fresh_instance_id)
                if owner is not None:
                    raise PluginLifecycleError(
                        "Plugin instance identity was already issued",
                        code="plugin_instance_identity_conflict",
                        path=self._path,
                    )

            transition = PluginDesiredStateTransitionV1(
                inventory_revision=head + 1,
                transition_kind=kind,
                mutation=mutation,
                previous_state=previous,
                committed_state=committed,
            )
            self._append_transition(transition)
            return transition

    def commit_update(
        self,
        mutation: PluginDesiredStateUpdateMutationV1,
    ) -> PluginDesiredStateUpdateTransitionV2:
        if not isinstance(mutation, PluginDesiredStateUpdateMutationV1):
            raise TypeError("Plugin desired-state update mutation is required")
        with ExitStack() as locks:
            reserved = locks.enter_context(gc_reference_guard(self._gc_gate))
            locks.enter_context(
                journal_file_lock(
                    self._path,
                    "exclusive",
                    lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                )
            )
            replayed = self._load_and_replay_unlocked()
            repeated = self._repeat_result(replayed, mutation)
            if repeated is not None:
                if not isinstance(repeated, PluginDesiredStateUpdateTransitionV2):
                    raise PluginLifecycleError(
                        "Plugin update operation identity belongs to another mutation",
                        code="plugin_management_operation_conflict",
                        path=self._path,
                    )
                return repeated

            head = len(replayed.transitions)
            if mutation.expected_inventory_revision != head:
                raise PluginLifecycleError(
                    "Expected Plugin inventory revision does not match current head",
                    code="plugin_inventory_revision_conflict",
                    path=self._path,
                )

            previous = replayed.states.get(
                mutation.installation_key,
                PluginInstallationStateV1.initial(mutation.installation_key),
            )
            try:
                committed = _apply_update_mutation(previous, mutation)
            except _TransitionRejected as exc:
                raise PluginLifecycleError(
                    str(exc), code=exc.code, path=self._path
                ) from exc
            except (TypeError, ValueError) as exc:
                raise PluginLifecycleError(
                    f"Invalid Plugin desired-state update transition: {exc}",
                    code="invalid_plugin_lifecycle_transition",
                    path=self._path,
                ) from exc
            if committed.selection.package_revision in reserved:
                raise PluginLifecycleError(
                    "Plugin Package Revision is reserved for GC",
                    code="plugin_package_gc_reserved",
                    path=self._path,
                )

            transition = PluginDesiredStateUpdateTransitionV2(
                inventory_revision=head + 1,
                mutation=mutation,
                previous_state=previous,
                committed_state=committed,
            )
            self._append_transition(transition)
            return transition

    def _append_transition(
        self, transition: PluginDesiredStateJournalTransition
    ) -> None:
        state = transition.committed_state

        def select(target: JournalIndex) -> None:
            key = json.dumps(state.installation_key.to_dict(), sort_keys=True)
            target.remove("selection", key, 0)
            target.put("selection", key, json.dumps(state.to_dict()))
            if _has_origins(target):
                if _is_origin(transition):
                    target.remove("origin", key, 0)
                    target.put("origin", key, json.dumps(transition.to_dict()))
                target.remove("origin-revision", "", 0)
                target.put("origin-revision", "", str(transition.inventory_revision))
            if _has_aliases(target):
                owners, conflicts = _source_aliases((transition,))
                for identity, owner in owners.items():
                    rows = target.get("source-owner", identity)
                    if not rows:
                        target.put("source-owner", identity, json.dumps(owner.to_dict()))
                    elif PluginInstallationKeyV1.from_dict(decode_index_record(rows[0])) != owner:
                        conflicts.add(json.dumps((owner.product_id, owner.scope_id)))
                for scope in conflicts:
                    if not target.contains("source-conflict", scope):
                        target.put("source-conflict", scope, "")
                target.remove("source-revision", "", 0)
                target.put("source-revision", "", str(transition.inventory_revision))

        with advance_projection(
            self._path.resolve(),
            transition.inventory_revision,
            select,
            gate=self._gc_gate,
            admission=True,
        ):
            with observe_append(self._path):
                append_jsonl_record(
                    self._path,
                    transition,
                    record_codec=PLUGIN_DESIRED_STATE_JOURNAL_CODEC,
                    format_profile=SORTED_UNICODE_JSONL_FORMAT,
                    durability=self._unlocked_durability,
                )

    def _load_and_replay_unlocked(
        self, *, load_policy: JournalLoadPolicy | None = None
    ) -> _ReplayedLedger:
        return _replay(
            self._load_epoch_records_unlocked(load_policy=load_policy).records,
            path=self._path,
        )

    def _load_epoch_records_unlocked(
        self,
        *,
        load_policy: JournalLoadPolicy | None = None,
    ) -> PluginGcWriterEpochRecords[PluginDesiredStateJournalTransition]:
        if not self._path.exists():
            return PluginGcWriterEpochRecords(records=(), sealed=False)
        try:
            snapshot: JsonlSnapshot[
                None, PluginDesiredStateJournalTransition | PluginGcWriterEpochSealV1
            ] = load_jsonl(
                self._path,
                record_codec=gc_writer_epoch_codec(PLUGIN_DESIRED_STATE_JOURNAL_CODEC),
                format_profile=SORTED_UNICODE_JSONL_FORMAT,
                durability=self._unlocked_durability,
                load_policy=load_policy or self._load_policy,
            )
            return split_gc_writer_epoch_records(
                snapshot.records,
                journal_kind="desired",
                owner_path=self._path,
                gate=self._gc_gate,
            )
        except PluginGcWriterEpochError as exc:
            raise PluginLifecycleError(
                str(exc), code=exc.code, path=self._path
            ) from exc
        except JournalFileError as exc:
            code = (
                exc.code
                if exc.code
                in {
                    "invalid_plugin_lifecycle_record",
                    "unsupported_plugin_lifecycle_record_version",
                }
                else "plugin_lifecycle_journal_corrupt"
            )
            raise PluginLifecycleError(
                "Plugin lifecycle journal cannot be decoded",
                code=code,
                path=self._path,
            ) from exc

    def _repeat_result(
        self,
        replayed: _ReplayedLedger,
        mutation: PluginDesiredStateMutationV1 | PluginDesiredStateUpdateMutationV1,
    ) -> PluginDesiredStateJournalTransition | None:
        by_idempotency = replayed.idempotency.get(mutation.idempotency_key)
        if by_idempotency is not None:
            if by_idempotency.mutation != mutation:
                raise PluginLifecycleError(
                    "Plugin management idempotency key was reused",
                    code="plugin_management_idempotency_conflict",
                    path=self._path,
                )
            return by_idempotency
        by_operation = replayed.operations.get(mutation.operation_id)
        if by_operation is not None:
            if by_operation.mutation != mutation:
                raise PluginLifecycleError(
                    "Plugin management operation id was reused",
                    code="plugin_management_operation_conflict",
                    path=self._path,
                )
            return by_operation
        return None

    def _issue_instance_id(
        self,
        instance_owners: dict[str, PluginInstallationKeyV1],
        *,
        required: bool,
    ) -> str | None:
        if not required:
            return None
        value = self._instance_id_factory()
        if not isinstance(value, str) or not value:
            raise PluginLifecycleError(
                "Plugin instance identity issuer returned an invalid value",
                code="plugin_instance_identity_conflict",
                path=self._path,
            )
        if value in instance_owners:
            raise PluginLifecycleError(
                "Plugin instance identity issuer returned an existing identity",
                code="plugin_instance_identity_conflict",
                path=self._path,
            )
        return value


def _empty_replay() -> _ReplayedLedger:
    return _ReplayedLedger(
        transitions=(),
        states={},
        operations={},
        idempotency={},
        instance_owners={},
    )


def _replay(
    transitions: tuple[PluginDesiredStateJournalTransition, ...],
    *,
    path: Path,
) -> _ReplayedLedger:
    replayed = _empty_replay()
    for expected_revision, transition in enumerate(transitions, start=1):
        mutation = transition.mutation
        key = mutation.installation_key
        previous = replayed.states.get(key, PluginInstallationStateV1.initial(key))
        if (
            transition.inventory_revision != expected_revision
            or mutation.expected_inventory_revision != expected_revision - 1
            or transition.previous_state != previous
        ):
            raise _corrupt(path, "Plugin lifecycle journal chain is not contiguous")
        if mutation.operation_id in replayed.operations:
            raise _corrupt(path, "Plugin lifecycle operation id is duplicated")
        if mutation.idempotency_key in replayed.idempotency:
            raise _corrupt(path, "Plugin lifecycle idempotency key is duplicated")

        expected_kind: str
        try:
            if isinstance(transition, PluginDesiredStateTransitionV1):
                normal_mutation = transition.mutation
                committed_instance = (
                    transition.committed_state.selection.instance_revision_ref
                )
                replay_fresh_id = (
                    committed_instance.instance_id
                    if _requires_fresh_instance(previous, normal_mutation)
                    and committed_instance is not None
                    else None
                )
                expected_kind, expected_state, fresh_instance_id = _apply_mutation(
                    previous,
                    normal_mutation,
                    fresh_instance_id=replay_fresh_id,
                )
            else:
                update_mutation = transition.mutation
                expected_kind = "update"
                expected_state = _apply_update_mutation(previous, update_mutation)
                fresh_instance_id = None
        except (TypeError, ValueError) as exc:
            raise _corrupt(
                path, f"Plugin lifecycle transition is invalid: {exc}"
            ) from exc
        if (
            transition.transition_kind != expected_kind
            or transition.committed_state != expected_state
        ):
            raise _corrupt(path, "Plugin lifecycle committed state cannot be replayed")
        if (
            fresh_instance_id is not None
            and fresh_instance_id in replayed.instance_owners
        ):
            raise _corrupt(path, "Plugin instance identity was issued more than once")

        for instance_ref in (
            transition.previous_state.latest_instance_revision_ref,
            transition.committed_state.latest_instance_revision_ref,
        ):
            if instance_ref is None:
                continue
            owner = replayed.instance_owners.setdefault(instance_ref.instance_id, key)
            if owner != key:
                raise _corrupt(
                    path, "Plugin instance identity belongs to two installations"
                )

        replayed.states[key] = transition.committed_state
        replayed.operations[mutation.operation_id] = transition
        replayed.idempotency[mutation.idempotency_key] = transition

    replayed.transitions = transitions
    return replayed


def _apply_mutation(
    previous: PluginInstallationStateV1,
    mutation: PluginDesiredStateMutationV1,
    *,
    fresh_instance_id: str | None,
) -> tuple[
    PluginDesiredTransitionKind,
    PluginInstallationStateV1,
    str | None,
]:
    key = mutation.installation_key
    if previous.installation_key != key:
        raise ValueError("Mutation and previous Installation keys do not match")
    current_selection = previous.selection
    current_state = current_selection.desired_state

    if mutation.desired_state == "absent":
        kind: PluginDesiredTransitionKind = (
            "unchanged" if current_state == "absent" else "remove"
        )
        return (
            kind,
            PluginInstallationStateV1(
                installation_key=key,
                selection=PluginDesiredSelectionV1.absent(),
                latest_instance_revision_ref=previous.latest_instance_revision_ref,
            ),
            None,
        )

    package = mutation.package_revision or current_selection.package_revision
    if package is None:
        raise _TransitionRejected(
            "Installing a Plugin requires a package revision",
            code="invalid_plugin_lifecycle_transition",
        )
    if package.plugin_id != key.plugin_id:
        raise _TransitionRejected(
            "Package revision does not match Installation Plugin id",
            code="plugin_package_revision_mismatch",
        )
    if (
        current_state != "absent"
        and current_selection.package_revision is not None
        and package != current_selection.package_revision
    ):
        raise _TransitionRejected(
            "Package changes require the staged Plugin update path",
            code="plugin_update_requires_staging",
        )

    if mutation.desired_state == "installed_disabled":
        latest = (
            None if current_state == "absent" else previous.latest_instance_revision_ref
        )
        if current_state == "absent":
            kind = "install"
        elif current_state == "installed_enabled":
            kind = "disable"
        else:
            kind = "unchanged"
        return (
            kind,
            PluginInstallationStateV1(
                installation_key=key,
                selection=PluginDesiredSelectionV1(
                    desired_state="installed_disabled",
                    package_revision=package,
                    instance_revision_ref=None,
                ),
                latest_instance_revision_ref=latest,
            ),
            None,
        )

    if current_state == "installed_enabled":
        instance_ref = current_selection.instance_revision_ref
        if instance_ref is None:
            raise ValueError("Enabled predecessor is missing its Instance Revision")
        return (
            "unchanged",
            previous,
            None,
        )

    latest = previous.latest_instance_revision_ref
    issued_fresh: str | None = None
    if current_state == "absent" or latest is None:
        if fresh_instance_id is None:
            raise ValueError("Fresh Plugin Instance identity is required")
        instance_ref = PluginInstanceRevisionRef(
            instance_id=fresh_instance_id,
            plugin_id=key.plugin_id,
            revision=1,
        )
        issued_fresh = fresh_instance_id
    else:
        instance_ref = PluginInstanceRevisionRef(
            instance_id=latest.instance_id,
            plugin_id=key.plugin_id,
            revision=latest.revision + 1,
        )
    return (
        "install" if current_state == "absent" else "enable",
        PluginInstallationStateV1(
            installation_key=key,
            selection=PluginDesiredSelectionV1(
                desired_state="installed_enabled",
                package_revision=package,
                instance_revision_ref=instance_ref,
            ),
            latest_instance_revision_ref=instance_ref,
        ),
        issued_fresh,
    )


def _apply_update_mutation(
    previous: PluginInstallationStateV1,
    mutation: PluginDesiredStateUpdateMutationV1,
) -> PluginInstallationStateV1:
    command = mutation.command
    key = command.installation_key
    if previous.installation_key != key:
        raise ValueError("Update mutation and previous Installation keys do not match")
    current = previous.selection
    if current.desired_state == "absent":
        raise _TransitionRejected(
            "Plugin update requires an installed predecessor",
            code="plugin_update_not_installed",
        )
    if current.desired_state != mutation.desired_state:
        raise ValueError("Plugin update mutation does not preserve desired state")
    if current.package_revision != command.expected_package_revision:
        raise _TransitionRejected(
            "Plugin update predecessor Package Revision does not match",
            code="plugin_update_expected_package_mismatch",
        )
    if command.staged_package_revision == command.expected_package_revision:
        raise _TransitionRejected(
            "Plugin update target must differ from its predecessor",
            code="plugin_update_target_not_new",
        )

    if current.desired_state == "installed_disabled":
        return PluginInstallationStateV1(
            installation_key=key,
            selection=PluginDesiredSelectionV1(
                desired_state="installed_disabled",
                package_revision=command.staged_package_revision,
                instance_revision_ref=None,
            ),
            latest_instance_revision_ref=previous.latest_instance_revision_ref,
        )

    current_instance = current.instance_revision_ref
    latest = previous.latest_instance_revision_ref
    if current_instance is None or latest is None or current_instance != latest:
        raise ValueError(
            "Enabled Plugin update predecessor has invalid Instance lineage"
        )
    next_instance = PluginInstanceRevisionRef(
        instance_id=latest.instance_id,
        plugin_id=latest.plugin_id,
        revision=latest.revision + 1,
    )
    return PluginInstallationStateV1(
        installation_key=key,
        selection=PluginDesiredSelectionV1(
            desired_state="installed_enabled",
            package_revision=command.staged_package_revision,
            instance_revision_ref=next_instance,
        ),
        latest_instance_revision_ref=next_instance,
    )


def _requires_fresh_instance(
    previous: PluginInstallationStateV1,
    mutation: PluginDesiredStateMutationV1,
) -> bool:
    return mutation.desired_state == "installed_enabled" and (
        previous.selection.desired_state == "absent"
        or previous.latest_instance_revision_ref is None
    )


def _is_origin(item: PluginDesiredStateJournalTransition) -> bool:
    return isinstance(item, PluginDesiredStateUpdateTransitionV2) or item.transition_kind == "install"


def _has_origins(index: JournalIndex) -> bool:
    # Old writers can advance selection alone. Never trust an older origin.
    return index.get("origin-revision", "") == [str(index.revision)]


def _has_aliases(index: JournalIndex) -> bool:
    # An older writer may advance the selection but not the alias projection.
    return index.get("source-revision", "") == [str(index.revision)]


def _source_aliases(
    transitions: tuple[PluginDesiredStateJournalTransition, ...],
) -> tuple[dict[str, PluginInstallationKeyV1], set[str]]:
    owners: dict[str, PluginInstallationKeyV1] = {}
    conflicts: set[str] = set()
    for transition in transitions:
        for state in (transition.previous_state, transition.committed_state):
            package = state.selection.package_revision
            if package is None:
                continue
            key = state.installation_key
            scope = key.product_id, key.scope_id
            identity = json.dumps((*scope, package.package_source_identity))
            if owners.setdefault(identity, key) != key:
                conflicts.add(json.dumps(scope))
    return owners, conflicts


def _indexed_selection(
    index: JournalIndex, keys: tuple[PluginInstallationKeyV1, ...]
) -> PluginDesiredStateSnapshotV1:
    """Project only the selected keys under the caller's Desired lock."""
    selected = []
    for key in sorted(set(keys)):
        for raw in index.get("selection", json.dumps(key.to_dict(), sort_keys=True)):
            state = PluginInstallationStateV1.from_dict(decode_index_record(raw))
            if state.installation_key != key:
                raise ValueError("Invalid indexed installation key")
            selected.append(state)
    return PluginDesiredStateSnapshotV1(index.revision, tuple(selected))


def _snapshot(replayed: _ReplayedLedger | _DesiredView) -> PluginDesiredStateSnapshotV1:
    return PluginDesiredStateSnapshotV1(
        inventory_revision=len(replayed.transitions),
        installations=tuple(
            sorted(replayed.states.values(), key=lambda item: item.installation_key)
        ),
    )


def decode_plugin_desired_state_snapshot(
    raw: str,
    *,
    path: str | Path,
    gc_gate: PluginPackageGcReferenceGatePort | None = None,
) -> PluginDesiredStateSnapshotV1:
    """Project an already-authorized desired-state journal snapshot."""

    snapshot, _transitions = decode_plugin_desired_state_capture(
        raw, path=path, gc_gate=gc_gate
    )
    return snapshot


def decode_plugin_desired_state_capture(
    raw: str,
    *,
    path: str | Path,
    gc_gate: PluginPackageGcReferenceGatePort | None = None,
) -> tuple[
    PluginDesiredStateSnapshotV1,
    tuple[PluginDesiredStateJournalTransition, ...],
]:
    """Project one already-authorized journal and its exact transition history."""

    target = Path(path)
    try:
        decoded: JsonlSnapshot[
            None, PluginDesiredStateJournalTransition | PluginGcWriterEpochSealV1
        ] = decode_jsonl(
            raw,
            target=target,
            record_codec=gc_writer_epoch_codec(PLUGIN_DESIRED_STATE_JOURNAL_CODEC),
            # Compatibility projection is read-only.  The owner repairs
            # an incomplete crash tail on its next load; meanwhile only
            # newline-terminated committed records are visible here.
            load_policy=JournalLoadPolicy(partial_tail="skip"),
        )
        records: PluginGcWriterEpochRecords[PluginDesiredStateJournalTransition] = (
            split_gc_writer_epoch_records(
                decoded.records,
                journal_kind="desired",
                owner_path=target,
                gate=gc_gate,
            )
        )
    except PluginGcWriterEpochError as exc:
        raise PluginLifecycleError(str(exc), code=exc.code, path=target) from exc
    except JournalFileError as exc:
        code = (
            exc.code
            if exc.code
            in {
                "invalid_plugin_lifecycle_record",
                "unsupported_plugin_lifecycle_record_version",
            }
            else "plugin_lifecycle_journal_corrupt"
        )
        raise PluginLifecycleError(
            "Plugin lifecycle journal cannot be decoded",
            code=code,
            path=target,
        ) from exc
    replayed = _replay(records.records, path=target)
    return _snapshot(replayed), replayed.transitions


def _new_instance_id() -> str:
    return f"plugin-instance-{secrets.token_hex(16)}"


def _corrupt(path: Path, message: str) -> PluginLifecycleError:
    return PluginLifecycleError(
        message,
        code="plugin_lifecycle_journal_corrupt",
        path=path,
    )


__all__ = [
    "PluginDesiredStateLedger",
    "PluginDesiredStateSnapshotV1",
    "PluginInstanceIdFactory",
    "PluginLifecycleError",
    "decode_plugin_desired_state_capture",
    "decode_plugin_desired_state_snapshot",
]


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.ledger"
)
