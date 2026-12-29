from __future__ import annotations

import inspect
import json
from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager, nullcontext
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Protocol, cast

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
    JournalAppends,
    JournalIndex,
    journal_index,
    observe_append,
    update_index,
)
from loushang.harness.plugin_management.fencing.gate import (
    PluginPackageGcReferenceGatePort,
    gc_reference_guard,
    gc_session_guard,
)
from loushang.harness.plugin_management.model.journal_codecs import (
    PLUGIN_MANAGEMENT_OPERATION_JOURNAL_CODEC,
    PluginDesiredStateJournalTransition,
    PluginManagementOperationEvent,
)
from loushang.harness.plugin_management.model.journal_codecs import (
    PluginManagementCommand as PluginManagementCommand,
)
from loushang.harness.plugin_management.model.operations import (
    PLUGIN_MANAGEMENT_TERMINAL_ERROR_CODES,
    PluginManagementCommandV1,
    PluginManagementOperationEventV1,
    PluginManagementOperationResultV1,
)
from loushang.harness.plugin_management.model.records import (
    PluginDesiredStateMutationV1,
    PluginDesiredStateTransitionV1,
    PluginInstallationKeyV1,
    PluginPackageRevisionRefV1,
)
from loushang.harness.plugin_management.model.updates import (
    PLUGIN_UPDATE_TERMINAL_ERROR_CODES,
    PluginDesiredStateUpdateMutationV1,
    PluginDesiredStateUpdateTransitionV2,
    PluginManagementUpdateCommandV2,
    PluginMigrationFenceV1,
    PluginUpdateOperationEventV2,
    PluginUpdateOperationResultV2,
    PluginUpdateRestartRequirementV1,
    changed_package_fields,
    migration_fence_for,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.plugin_management.state.ledger import (
    PluginDesiredStateSnapshotV1,
    PluginLifecycleError,
)
from loushang.harness.plugin_management.state.retirement import (
    PluginRetirementError,
    PluginRetirementIntentLedger,
    PluginRetirementIntentSnapshotV1,
    PluginRetirementIntentV1,
    decode_plugin_retirement_intent_capture,
    retirement_intent_for_transition,
)
from loushang.harness.plugin_management.state.retirement_sets import (
    PluginRetirementSetError,
    PluginRetirementSetInventorySnapshotV1,
    PluginRetirementSetLedger,
    PluginRetirementSetSnapshotV1,
    RetirementCaptureFields,
    decode_plugin_retirement_set_capture,
)

if TYPE_CHECKING:
    from loushang.harness.plugin_management.application import (
        PluginRetirementProjectionSourcePort,
    )

_TERMINAL_LEDGER_FAILURE_CODES = frozenset(
    PLUGIN_MANAGEMENT_TERMINAL_ERROR_CODES - {"plugin_installation_already_enabled"}
)
_UPDATE_TERMINAL_LEDGER_FAILURE_CODES = frozenset(
    PLUGIN_UPDATE_TERMINAL_ERROR_CODES - {"plugin_installation_already_enabled"}
)


class PluginDesiredStateLedgerPort(Protocol):
    @property
    def path(self) -> Path: ...

    def commit(
        self,
        mutation: PluginDesiredStateMutationV1,
    ) -> PluginDesiredStateTransitionV1: ...

    def commit_update(
        self,
        mutation: PluginDesiredStateUpdateMutationV1,
    ) -> PluginDesiredStateUpdateTransitionV2: ...

    def snapshot(self) -> PluginDesiredStateSnapshotV1: ...

    def transitions(self) -> tuple[PluginDesiredStateJournalTransition, ...]: ...


class PluginRetirementIntentLedgerPort(Protocol):
    @property
    def path(self) -> Path: ...

    def request_for(
        self,
        transition: PluginDesiredStateJournalTransition,
    ) -> PluginRetirementIntentV1 | None: ...

    def snapshot(self) -> PluginRetirementIntentSnapshotV1: ...


class PluginRetirementSetLedgerPort(Protocol):
    @property
    def path(self) -> Path: ...

    def open_set(
        self,
        intent: PluginRetirementIntentV1,
    ) -> PluginRetirementSetSnapshotV1: ...

    def snapshot(self) -> PluginRetirementSetInventorySnapshotV1: ...


class PluginManagementError(RuntimeError):
    """Fail-closed management-command error with a stable code."""

    def __init__(self, message: str, *, code: str, path: Path) -> None:
        super().__init__(message)
        self.code = code
        self.path = path


@dataclass(slots=True)
class _ReplayedOperations:
    events: tuple[PluginManagementOperationEvent, ...]
    latest_by_operation: dict[str, PluginManagementOperationEvent]
    operation_by_idempotency: dict[str, str]
    accepted_journal_revision: dict[str, int]
    verified_absent_operation: str | None = None


class PluginManagementService:
    """Sole PLC2-2/PLC2-3 command authority over inert Plugin desired state."""

    def __init__(
        self,
        *,
        desired_state: PluginDesiredStateLedgerPort,
        operation_journal_path: str | Path,
        retirement_intents: PluginRetirementIntentLedgerPort | None = None,
        retirement_sets: PluginRetirementSetLedgerPort | None = None,
        load_policy: JournalLoadPolicy | None = None,
        admit_revision: Callable[[PluginPackageRevisionRefV1], None] | None = None,
        advance_instances: Callable[
            [JournalAppends, PluginRetirementIntentV1 | None], None
        ]
        | None = None,
    ) -> None:
        self._admit_revision = admit_revision
        self._advance_instances = advance_instances
        self._desired_state = desired_state
        self._path = Path(operation_journal_path)
        self._retirement_intents = retirement_intents or PluginRetirementIntentLedger(
            self._path.with_name(f"{self._path.name}.retirement-intents"),
            load_policy=load_policy,
        )
        self._retirement_sets = retirement_sets or PluginRetirementSetLedger(
            self._path.with_name(f"{self._path.name}.retirement-sets"),
            retirement_intents=self._retirement_intents,
            load_policy=load_policy,
        )
        journal_paths = {
            self._path.resolve(),
            desired_state.path.resolve(),
            self._retirement_intents.path.resolve(),
            self._retirement_sets.path.resolve(),
        }
        if len(journal_paths) != 4:
            raise ValueError(
                "Plugin operation, desired-state, retirement-intent and "
                "retirement-set journals must be distinct"
            )
        self._unlocked_durability = replace(
            DURABLE_LOCKED_JOURNAL,
            locking=False,
        )
        self._load_policy = load_policy or JournalLoadPolicy(partial_tail="repair")

    @property
    def operation_journal_path(self) -> Path:
        return self._path

    @property
    def gc_gate(self) -> PluginPackageGcReferenceGatePort | None:
        return getattr(self._desired_state, "gc_gate", None)

    @property
    def retirement_intent_journal_path(self) -> Path:
        return self._retirement_intents.path

    @property
    def retirement_set_journal_path(self) -> Path:
        return self._retirement_sets.path

    @property
    def retirement_projection(self) -> PluginRetirementProjectionSourcePort:
        """Read retirement from the ledger bound to this command authority."""
        return self._retirement_sets

    def submit(
        self,
        command: PluginManagementCommand,
    ) -> PluginManagementOperationEvent:
        if not isinstance(
            command, (PluginManagementCommandV1, PluginManagementUpdateCommandV2)
        ):
            raise TypeError("Plugin management command is required")
        with ExitStack() as locks:
            locks.enter_context(
                gc_reference_guard(getattr(self._desired_state, "gc_gate", None))
            )
            locks.enter_context(
                journal_file_lock(
                    self._path,
                    "exclusive",
                    lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                )
            )
            replayed = self._load_and_replay_unlocked(submitting=command.operation_id)
            existing = self._existing_operation(replayed, command)
            if existing is not None:
                if existing.status == "terminal":
                    return existing
                return self._execute_unlocked(
                    command,
                    latest=existing,
                    journal_revision=len(replayed.events),
                )

            self._reject_busy_installation(replayed, _installation_key(command))
            if self._admit_revision is not None:
                target: PluginPackageRevisionRefV1 | None = None
                if isinstance(command, PluginManagementUpdateCommandV2):
                    target = command.staged_package_revision
                elif command.action == "install":
                    target = command.mutation.package_revision
                elif command.action == "enable":
                    snapshot = self._desired_state.snapshot()
                    if snapshot.inventory_revision == command.mutation.expected_inventory_revision:
                        target = snapshot.installation(command.mutation.installation_key).selection.package_revision
                if target is not None:
                    self._admit_revision(target)
            if isinstance(command, PluginManagementCommandV1):
                accepted: PluginManagementOperationEvent = (
                    PluginManagementOperationEventV1.accepted(
                        journal_revision=len(replayed.events) + 1,
                        command=command,
                    )
                )
            else:
                accepted = PluginUpdateOperationEventV2.accepted(
                    journal_revision=len(replayed.events) + 1,
                    command=command,
                )
            # Only a new, fully committed command can extend the previous
            # no-pending checkpoint. Retries still use the recovery protocol.
            batch = JournalAppends() if self._advance_instances else None
            with batch.observe() if batch is not None else nullcontext():
                self._append_unlocked(accepted)
                terminal = self._execute_unlocked(
                    command,
                    latest=accepted,
                    journal_revision=accepted.journal_revision,
                )
            if batch is not None:
                self._advance_session_views(batch, replayed, terminal)
            return terminal

    def _advance_session_views(
        self,
        batch: JournalAppends,
        replayed: _ReplayedOperations,
        terminal: PluginManagementOperationEvent,
    ) -> None:
        previous = len(replayed.events)
        result = terminal.result
        if self._advance_instances is None or result is None:
            return
        if result.transition is None:
            # The original validation established that this new operation
            # had no prior selection or retirement. Only its own operation
            # records may have changed, never the instance or its dependencies.
            if (
                result.disposition == "failed"
                and replayed.verified_absent_operation == terminal.command.operation_id
                and batch.valid
                and batch.counts == {self._path: terminal.operation_revision}
            ):
                self._checkpoint_operations(batch, previous, terminal.journal_revision)
            return
        intent = retirement_intent_for_transition(result.transition)
        expected = {
            self._path: terminal.operation_revision,
            self._desired_state.path: 1,
        }
        if intent is not None:
            expected[self._retirement_intents.path] = 1
            expected[self._retirement_sets.path] = 1
        if not batch.valid or batch.counts != expected:
            return
        # Appending a new selection cannot change prior selections or closed
        # retirement proofs. The optional new intent must also have opened its set.
        self._checkpoint_operations(batch, previous, terminal.journal_revision)
        self._advance_instances(batch, intent)

    @contextmanager
    def retirement_progress(self, *, serialize: bool = False) -> Iterator[None]:
        """Serialize only short, prevalidated result appends with their checkpoints."""

        def operation_lock():
            return journal_file_lock(
                self._path,
                "exclusive",
                blocking=False,
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            )

        with operation_lock() if serialize else nullcontext():
            if self._advance_instances is None:
                yield
                return
            batch = JournalAppends()
            with batch.observe():
                yield
            if not batch.valid or batch.changes.keys() != {self._retirement_sets.path}:
                return
            # The set lock has been released. A checkpoint failure cannot
            # revoke the durable result. A reader will revalidate its sources.
            try:
                with nullcontext() if serialize else operation_lock():
                    self._checkpoint_operations(batch)
                    self._advance_instances(batch, None)
            except OSError:
                return

    def _checkpoint_operations(
        self,
        batch: JournalAppends,
        previous: int | None = None,
        revision: int | None = None,
    ) -> None:
        with journal_index(
            self._path.resolve(),
            self._desired_state.path,
            self._retirement_intents.path,
            self._retirement_sets.path,
            gate=self.gc_gate,
            admission=True,
            existing_only=True,
        ) as index:

            def advance(target: JournalIndex) -> None:
                if previous is None and not target.dependencies_changed:
                    return
                start = target.revision if previous is None else previous
                if target.follows_appends(batch, start):
                    target.checkpoint(start if revision is None else revision)

            update_index(index, advance)

    def recover(
        self,
        *,
        before_replay: Callable[[], None] | None = None,
        session_start: bool = False,
        require_current_admission: Callable[[], None] | None = None,
    ) -> tuple[PluginManagementOperationEvent, ...]:
        """Recover accepted/running operations in original acceptance order."""

        if require_current_admission is not None and (
            not callable(require_current_admission)
            or inspect.iscoroutinefunction(require_current_admission)
        ):
            raise TypeError(
                "Plugin recovery requires a synchronous current admission check"
            )

        def current() -> None:
            if require_current_admission is not None:
                result = cast(Callable[[], object], require_current_admission)()
                if result is not None:
                    if inspect.iscoroutine(result):
                        result.close()
                    raise TypeError("Plugin recovery admission check must return None")

        current()
        if before_replay is not None:
            before_replay()
        with ExitStack() as locks:
            gate = getattr(self._desired_state, "gc_gate", None)
            if before_replay is not None and isinstance(
                gate, PluginPackageGcReservationJournal
            ):
                locks.enter_context(gate.guard(before_load=before_replay))
            elif (
                session_start
                and before_replay is None
                and require_current_admission is None
            ):
                locks.enter_context(gc_session_guard(gate))
            else:
                locks.enter_context(gc_reference_guard(gate))
            current()
            locks.enter_context(
                journal_file_lock(
                    self._path,
                    "exclusive",
                    lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                    create=before_replay is None,
                )
            )
            current()
            if before_replay is not None:
                before_replay()
            checkpoint = None
            if (
                session_start
                and before_replay is None
                and require_current_admission is None
            ):
                checkpoint = locks.enter_context(
                    journal_index(
                        self._path.resolve(),
                        self._desired_state.path,
                        self._retirement_intents.path,
                        self._retirement_sets.path,
                        gate=gate,
                        admission=True,
                    )
                )
                if checkpoint is not None:
                    if checkpoint.current:
                        return ()
                    checkpoint.bind_replay_sources()
            replayed = self._load_and_replay_unlocked()
            pending = tuple(
                sorted(
                    (
                        event
                        for event in replayed.latest_by_operation.values()
                        if event.status != "terminal"
                    ),
                    key=lambda event: replayed.accepted_journal_revision[
                        event.command.operation_id
                    ],
                )
            )
            recovered: list[PluginManagementOperationEvent] = []
            journal_revision = len(replayed.events)
            for event in pending:
                current()
                if before_replay is not None:
                    before_replay()
                terminal = self._execute_unlocked(
                    event.command,
                    latest=event,
                    journal_revision=journal_revision,
                )
                recovered.append(terminal)
                journal_revision = terminal.journal_revision
            if not pending:
                update_index(
                    checkpoint, lambda target: target.checkpoint(journal_revision)
                )
            return tuple(recovered)

    def operations(self) -> tuple[PluginManagementOperationEvent, ...]:
        with journal_file_read_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            create_lock=self._load_policy.create_lock,
        ):
            replayed = self._load_and_replay_unlocked()
        return tuple(
            sorted(
                replayed.latest_by_operation.values(),
                key=lambda event: replayed.accepted_journal_revision[
                    event.command.operation_id
                ],
            )
        )

    def operation(
        self,
        operation_id: str,
    ) -> PluginManagementOperationEvent | None:
        if not isinstance(operation_id, str) or not operation_id:
            raise ValueError("Plugin management operation id must be non-empty")
        with journal_file_read_lock(
            self._path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            create_lock=self._load_policy.create_lock,
        ):
            replayed = self._load_and_replay_unlocked()
        return replayed.latest_by_operation.get(operation_id)

    def _execute_unlocked(
        self,
        command: PluginManagementCommand,
        *,
        latest: PluginManagementOperationEvent,
        journal_revision: int,
    ) -> PluginManagementOperationEvent:
        if isinstance(command, PluginManagementUpdateCommandV2):
            if not isinstance(latest, PluginUpdateOperationEventV2):
                raise _corrupt(
                    self._path,
                    "Plugin update operation changed record family",
                )
            return self._execute_update_unlocked(
                command,
                latest=latest,
                journal_revision=journal_revision,
            )
        if not isinstance(latest, PluginManagementOperationEventV1):
            raise _corrupt(
                self._path,
                "Plugin management operation changed record family",
            )
        if latest.status == "accepted":
            running = PluginManagementOperationEventV1.running(
                journal_revision=journal_revision + 1,
                command=command,
            )
            self._append_unlocked(running)
            journal_revision = running.journal_revision
        elif latest.status != "running":
            raise _corrupt(
                self._path,
                "Plugin management operation cannot be resumed from terminal",
            )

        command_error = self._command_state_error(command)
        if command_error is not None:
            result = PluginManagementOperationResultV1.failed(
                error_code=command_error,
            )
        else:
            try:
                transition = self._desired_state.commit(command.mutation)
            except PluginLifecycleError as exc:
                if exc.code not in _TERMINAL_LEDGER_FAILURE_CODES:
                    raise
                result = PluginManagementOperationResultV1.failed(
                    error_code=exc.code,
                )
            else:
                self._handoff_retirement(transition)
                result = PluginManagementOperationResultV1.succeeded(
                    transition=transition,
                )

        terminal = PluginManagementOperationEventV1.terminal(
            journal_revision=journal_revision + 1,
            command=command,
            result=result,
        )
        self._append_unlocked(terminal)
        return terminal

    def _execute_update_unlocked(
        self,
        command: PluginManagementUpdateCommandV2,
        *,
        latest: PluginUpdateOperationEventV2,
        journal_revision: int,
    ) -> PluginUpdateOperationEventV2:
        fence = migration_fence_for(command)
        if latest.operation_revision == 1:
            latest = PluginUpdateOperationEventV2.staged(
                journal_revision=journal_revision + 1,
                command=command,
            )
            self._append_unlocked(latest)
            journal_revision = latest.journal_revision
        if latest.operation_revision == 2:
            latest = PluginUpdateOperationEventV2.migrating(
                journal_revision=journal_revision + 1,
                command=command,
                migration_fence=fence,
            )
            self._append_unlocked(latest)
            journal_revision = latest.journal_revision
        if latest.operation_revision == 3:
            latest = PluginUpdateOperationEventV2.committing(
                journal_revision=journal_revision + 1,
                command=command,
                migration_fence=fence,
            )
            self._append_unlocked(latest)
            journal_revision = latest.journal_revision
        if latest.operation_revision != 4:
            raise _corrupt(
                self._path,
                "Plugin update operation cannot be resumed from its current stage",
            )

        mutation, preparation_error = self._prepare_update_mutation(command, fence)
        if preparation_error is not None:
            result = PluginUpdateOperationResultV2.failed(error_code=preparation_error)
        else:
            if mutation is None:
                raise AssertionError("Prepared Plugin update mutation is missing")
            try:
                transition = self._desired_state.commit_update(mutation)
            except PluginLifecycleError as exc:
                if exc.code not in _UPDATE_TERMINAL_LEDGER_FAILURE_CODES:
                    raise
                result = PluginUpdateOperationResultV2.failed(error_code=exc.code)
            else:
                self._handoff_retirement(transition)
                if (
                    transition.previous_state.selection.desired_state
                    == "installed_enabled"
                ):
                    changed = changed_package_fields(
                        command.expected_package_revision,
                        command.staged_package_revision,
                    )
                    result = PluginUpdateOperationResultV2.restart_required(
                        transition=transition,
                        restart_requirement=PluginUpdateRestartRequirementV1(
                            changed_package_fields=changed
                        ),
                    )
                else:
                    result = PluginUpdateOperationResultV2.succeeded(
                        transition=transition
                    )

        terminal = PluginUpdateOperationEventV2.terminal(
            journal_revision=journal_revision + 1,
            command=command,
            migration_fence=fence,
            result=result,
        )
        self._append_unlocked(terminal)
        return terminal

    def _handoff_retirement(
        self,
        transition: PluginDesiredStateJournalTransition,
    ) -> None:
        intent = self._retirement_intents.request_for(transition)
        if intent is not None:
            self._retirement_sets.open_set(intent)

    def _prepare_update_mutation(
        self,
        command: PluginManagementUpdateCommandV2,
        fence: PluginMigrationFenceV1,
    ) -> tuple[PluginDesiredStateUpdateMutationV1 | None, str | None]:
        snapshot = self._desired_state.snapshot()
        if snapshot.inventory_revision != command.expected_inventory_revision:
            for transition in self._desired_state.transitions():
                if transition.mutation.operation_id != command.operation_id:
                    continue
                if (
                    isinstance(transition, PluginDesiredStateUpdateTransitionV2)
                    and transition.mutation.command == command
                    and transition.mutation.migration_fence == fence
                ):
                    return transition.mutation, None
                raise _corrupt(
                    self._path,
                    "Plugin update operation conflicts with desired-state evidence",
                )
            return None, "plugin_inventory_revision_conflict"
        installation = snapshot.installation(command.installation_key)
        selection = installation.selection
        if selection.desired_state == "absent":
            return None, "plugin_update_not_installed"
        if selection.package_revision != command.expected_package_revision:
            return None, "plugin_update_expected_package_mismatch"
        if command.staged_package_revision == command.expected_package_revision:
            return None, "plugin_update_target_not_new"
        return (
            PluginDesiredStateUpdateMutationV1(
                command=command,
                desired_state=selection.desired_state,
                migration_fence=fence,
            ),
            None,
        )

    def _command_state_error(
        self,
        command: PluginManagementCommandV1,
    ) -> str | None:
        snapshot = self._desired_state.snapshot()
        if snapshot.inventory_revision != command.mutation.expected_inventory_revision:
            return None
        installation = snapshot.installation(command.mutation.installation_key)
        if (
            command.action == "install"
            and installation.selection.desired_state == "installed_enabled"
        ):
            return "plugin_installation_already_enabled"
        return None

    def _existing_operation(
        self,
        replayed: _ReplayedOperations,
        command: PluginManagementCommand,
    ) -> PluginManagementOperationEvent | None:
        operation_for_key = replayed.operation_by_idempotency.get(
            command.idempotency_key
        )
        if operation_for_key is not None:
            event = replayed.latest_by_operation[operation_for_key]
            if event.command != command:
                raise PluginManagementError(
                    "Plugin management idempotency key was reused",
                    code="plugin_management_idempotency_conflict",
                    path=self._path,
                )
            return event
        by_operation = replayed.latest_by_operation.get(command.operation_id)
        if by_operation is not None:
            if by_operation.command != command:
                raise PluginManagementError(
                    "Plugin management operation id was reused",
                    code="plugin_management_operation_conflict",
                    path=self._path,
                )
            return by_operation
        return None

    def _reject_busy_installation(
        self,
        replayed: _ReplayedOperations,
        key: PluginInstallationKeyV1,
    ) -> None:
        if any(
            event.status != "terminal" and _installation_key(event.command) == key
            for event in replayed.latest_by_operation.values()
        ):
            raise PluginManagementError(
                "Plugin Installation has an incomplete management operation",
                code="plugin_management_installation_busy",
                path=self._path,
            )

    def _load_and_replay_unlocked(
        self, *, submitting: str | None = None
    ) -> _ReplayedOperations:
        if not self._path.exists():
            return _empty_replay()
        try:
            snapshot: JsonlSnapshot[None, PluginManagementOperationEvent] = load_jsonl(
                self._path,
                record_codec=PLUGIN_MANAGEMENT_OPERATION_JOURNAL_CODEC,
                format_profile=SORTED_UNICODE_JSONL_FORMAT,
                durability=self._unlocked_durability,
                load_policy=self._load_policy,
            )
        except JournalFileError as exc:
            code = (
                exc.code
                if exc.code
                in {
                    "invalid_plugin_management_record",
                    "unsupported_plugin_management_record_version",
                }
                else "plugin_management_journal_corrupt"
            )
            raise PluginManagementError(
                "Plugin management operation journal cannot be decoded",
                code=code,
                path=self._path,
            ) from exc
        replayed = _replay(snapshot.records, path=self._path)
        self._validate_terminal_results(replayed, submitting=submitting)
        return replayed

    def _append_unlocked(self, event: PluginManagementOperationEvent) -> None:
        with observe_append(self._path):
            append_jsonl_record(
                self._path,
                event,
                record_codec=PLUGIN_MANAGEMENT_OPERATION_JOURNAL_CODEC,
                format_profile=SORTED_UNICODE_JSONL_FORMAT,
                durability=self._unlocked_durability,
            )

    def _validate_terminal_results(
        self, replayed: _ReplayedOperations, *, submitting: str | None = None
    ) -> None:
        desired_by_operation = {
            transition.mutation.operation_id: transition
            for transition in self._desired_state.transitions()
        }
        retirement_snapshot = self._retirement_intents.snapshot()
        retirement_by_operation = {
            intent.source_operation_id: intent for intent in retirement_snapshot.intents
        }
        retirement_by_id = {
            intent.retirement_id: intent for intent in retirement_snapshot.intents
        }
        if (
            submitting is not None
            and submitting not in desired_by_operation
            and submitting not in retirement_by_operation
        ):
            replayed.verified_absent_operation = submitting
        for operation_id, intent in retirement_by_operation.items():
            if desired_by_operation.get(operation_id) != intent.source_transition:
                raise _retirement_corrupt(
                    self._retirement_intents.path,
                    "Plugin retirement intent is not present in desired state",
                )
        for event in replayed.latest_by_operation.values():
            if event.status != "terminal" or event.result is None:
                continue
            desired = desired_by_operation.get(event.command.operation_id)
            if isinstance(event, PluginManagementOperationEventV1):
                committed = event.result.disposition == "succeeded"
            else:
                committed = event.result.disposition in {
                    "succeeded",
                    "restart_required",
                }
            if committed and desired != event.result.transition:
                raise _corrupt(
                    self._path,
                    "Plugin management success is not present in desired state",
                )
            if not committed and desired is not None:
                raise _corrupt(
                    self._path,
                    "Plugin management failure conflicts with desired state",
                )
            expected_retirement = (
                None if desired is None else retirement_intent_for_transition(desired)
            )
            actual_retirement = retirement_by_operation.get(event.command.operation_id)
            if committed and actual_retirement != expected_retirement:
                raise _retirement_corrupt(
                    self._retirement_intents.path,
                    "Plugin management terminal result lacks exact retirement intent",
                )
            if not committed and actual_retirement is not None:
                raise _retirement_corrupt(
                    self._retirement_intents.path,
                    "Plugin management failure conflicts with retirement intent",
                )

        retirement_set_snapshot = self._retirement_sets.snapshot()
        retirement_sets = {
            item.intent.retirement_id: item for item in retirement_set_snapshot.sets
        }
        for retirement_id, retirement_set in retirement_sets.items():
            if retirement_by_id.get(retirement_id) != retirement_set.intent:
                raise _retirement_set_corrupt(
                    self._retirement_sets.path,
                    "Plugin retirement set is not present in retirement intents",
                )
        for event in replayed.latest_by_operation.values():
            if event.status != "terminal" or event.result is None:
                continue
            desired = desired_by_operation.get(event.command.operation_id)
            if isinstance(event, PluginManagementOperationEventV1):
                committed = event.result.disposition == "succeeded"
            else:
                committed = event.result.disposition in {
                    "succeeded",
                    "restart_required",
                }
            expected_retirement = (
                None if desired is None else retirement_intent_for_transition(desired)
            )
            if not committed or expected_retirement is None:
                continue
            expected_set = retirement_sets.get(expected_retirement.retirement_id)
            if expected_set is None or expected_set.intent != expected_retirement:
                raise _retirement_set_corrupt(
                    self._retirement_sets.path,
                    "Plugin management terminal result lacks exact retirement set",
                )


def _empty_replay() -> _ReplayedOperations:
    return _ReplayedOperations(
        events=(),
        latest_by_operation={},
        operation_by_idempotency={},
        accepted_journal_revision={},
    )


def _replay(
    events: tuple[PluginManagementOperationEvent, ...],
    *,
    path: Path,
) -> _ReplayedOperations:
    replayed = _empty_replay()
    for expected_journal_revision, event in enumerate(events, start=1):
        command = event.command
        operation_id = command.operation_id
        if event.journal_revision != expected_journal_revision:
            raise _corrupt(path, "Plugin management journal revision is not contiguous")
        previous = replayed.latest_by_operation.get(operation_id)
        if previous is None:
            if event.status != "accepted":
                raise _corrupt(path, "Plugin management operation must begin accepted")
            existing_operation = replayed.operation_by_idempotency.get(
                command.idempotency_key
            )
            if existing_operation is not None:
                raise _corrupt(
                    path,
                    "Plugin management idempotency key belongs to two operations",
                )
            replayed.operation_by_idempotency[command.idempotency_key] = operation_id
            replayed.accepted_journal_revision[operation_id] = event.journal_revision
        else:
            if event.command != previous.command:
                raise _corrupt(
                    path, "Plugin management command changed during operation"
                )
            if previous.status == "terminal":
                raise _corrupt(
                    path, "Plugin management operation continued after terminal"
                )
            if event.operation_revision != previous.operation_revision + 1:
                raise _corrupt(
                    path, "Plugin management operation state is not contiguous"
                )
        replayed.latest_by_operation[operation_id] = event
    replayed.events = events
    return replayed


def decode_plugin_management_operation_capture(
    raw: str, *, path: Path
) -> tuple[PluginManagementOperationEvent, ...]:
    """Replay captured operation bytes without opening or repairing their source."""

    if not isinstance(raw, str) or not isinstance(path, Path):
        raise TypeError("Plugin management operation capture requires text and path")
    if raw and not raw.endswith("\n"):
        raise PluginManagementError(
            "Plugin management operation capture is incomplete",
            code="plugin_management_journal_corrupt",
            path=path,
        )
    try:
        for line in raw.splitlines():
            if line.strip():
                json.loads(line, object_pairs_hook=_unique_operation_json_object)
        snapshot: JsonlSnapshot[None, PluginManagementOperationEvent] = decode_jsonl(
            raw,
            target=path,
            record_codec=PLUGIN_MANAGEMENT_OPERATION_JOURNAL_CODEC,
            load_policy=JournalLoadPolicy(partial_tail="raise", create_lock=False),
        )
    except (JournalFileError, ValueError) as exc:
        raise PluginManagementError(
            "Plugin management operation capture cannot be decoded",
            code="plugin_management_journal_corrupt",
            path=path,
        ) from exc
    replayed = _replay(snapshot.records, path=path)
    return tuple(
        sorted(
            replayed.latest_by_operation.values(),
            key=lambda event: replayed.accepted_journal_revision[
                event.command.operation_id
            ],
        )
    )


_unique_operation_json_object = _unique_json_object_hook(
    lambda: "Plugin management operation capture has duplicate keys",
)


def _corrupt(path: Path, message: str) -> PluginManagementError:
    return PluginManagementError(
        message,
        code="plugin_management_journal_corrupt",
        path=path,
    )


def _retirement_corrupt(path: Path, message: str) -> PluginRetirementError:
    return PluginRetirementError(
        message,
        code="plugin_retirement_journal_corrupt",
        path=path,
    )


def _retirement_set_corrupt(path: Path, message: str) -> PluginRetirementSetError:
    return PluginRetirementSetError(
        message,
        code="plugin_retirement_set_journal_corrupt",
        path=path,
    )


def _installation_key(
    command: PluginManagementCommand,
) -> PluginInstallationKeyV1:
    if isinstance(command, PluginManagementCommandV1):
        return command.mutation.installation_key
    return command.installation_key


__all__ = [
    "PluginDesiredStateLedgerPort",
    "PluginManagementError",
    "PluginManagementService",
    "decode_plugin_management_operation_capture",
    "PluginRetirementIntentLedgerPort",
    "PluginRetirementSetLedgerPort",
]


def inspect_settled_management_capture(
    raw: bytes,
    *,
    path: Path,
    desired_transitions: tuple[PluginDesiredStateJournalTransition, ...],
    retirements: RetirementCaptureFields | None,
    maximum_bytes: int,
    error_type: type[Exception],
    label: str,
) -> tuple[str, tuple[str, ...]]:
    """Join frozen operation, Desired and retirement captures without opening IO.

    Input quota and Product admission are supplied by the caller. Existing
    decoders retain sole replay ownership; this proof adds no journal or writer.
    """
    if (
        not isinstance(raw, bytes)
        or len(raw) > maximum_bytes
        or not isinstance(path, Path)
    ):
        raise error_type(f"{label} management operation evidence is invalid")
    try:
        latest = decode_plugin_management_operation_capture(
            raw.decode("utf-8"), path=path
        )
    except (UnicodeError, PluginManagementError) as exc:
        raise error_type(f"{label} management operation journal is invalid") from exc
    by_operation = {
        transition.mutation.operation_id: transition
        for transition in desired_transitions
    }
    terminal = {event.command.operation_id: event for event in latest}
    for event in latest:
        if event.status != "terminal" or event.result is None:
            raise error_type(f"{label} management operation is unsettled")
        expected = by_operation.get(event.command.operation_id)
        committed = event.result.disposition in {"succeeded", "restart_required"}
        if (committed and event.result.transition != expected) or (
            not committed and expected is not None
        ):
            raise error_type(f"{label} management operation differs from Desired state")
        if event.result.disposition == "restart_required" and not isinstance(
            expected, PluginDesiredStateUpdateTransitionV2
        ):
            raise error_type(f"{label} management restart is not an update")
    for operation_id in by_operation:
        if operation_id not in terminal:
            raise error_type(f"{label} Desired transition has no management operation")
    updates = tuple(
        transition
        for transition in desired_transitions
        if isinstance(transition, PluginDesiredStateUpdateTransitionV2)
    )
    for transition in updates:
        update_event = terminal.get(transition.mutation.operation_id)
        if (
            update_event is None
            or update_event.status != "terminal"
            or update_event.result is None
            or update_event.result.disposition
            != (
                "restart_required"
                if retirement_intent_for_transition(transition) is not None
                else "succeeded"
            )
            or update_event.result.transition != transition
        ):
            raise error_type(
                f"{label} Desired update has no settled management operation"
            )
    expected_retirements = {
        intent.retirement_id: intent
        for transition in desired_transitions
        if (intent := retirement_intent_for_transition(transition)) is not None
    }
    if retirements is None:
        if expected_retirements:
            raise error_type(f"{label} management retirement evidence is required")
    else:
        if (
            not expected_retirements
            or not isinstance(retirements.intents_raw, bytes)
            or not isinstance(retirements.sets_raw, bytes)
            or len(retirements.intents_raw) > maximum_bytes
            or len(retirements.sets_raw) > maximum_bytes
            or not isinstance(retirements.intents_path, Path)
            or not isinstance(retirements.sets_path, Path)
        ):
            raise error_type(f"{label} retirement capture is invalid")
        try:
            intents = decode_plugin_retirement_intent_capture(
                retirements.intents_raw.decode("utf-8"),
                path=retirements.intents_path,
            )
            sets = decode_plugin_retirement_set_capture(
                retirements.sets_raw.decode("utf-8"),
                path=retirements.sets_path,
                intents=intents,
            )
        except (UnicodeError, PluginRetirementError, PluginRetirementSetError) as exc:
            raise error_type(f"{label} retirement journals are invalid") from exc
        if (
            {item.retirement_id: item for item in intents.intents}
            != expected_retirements
            or {item.intent.retirement_id for item in sets.sets}
            != set(expected_retirements)
            or any(
                item.state != "succeeded"
                or item.plan is None
                or not item.plan.targets
                or len(item.latest_outcomes) != len(item.plan.targets)
                or any(
                    outcome.disposition != "succeeded"
                    for outcome in item.latest_outcomes
                )
                for item in sets.sets
            )
        ):
            raise error_type(f"{label} retirement evidence is not fully settled")
    return sha256(raw).hexdigest(), tuple(
        sorted(item.mutation.operation_id for item in updates)
    )
