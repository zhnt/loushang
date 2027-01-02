"""Exact deletion action history over the original Journal and pathname admission.

Confirmed POSIX execution borrows the Product fence through receipt publication.
The lower-level history operations use the caller's existing authority.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from functools import partial
from pathlib import Path
from typing import Generic, TypeVar

from loushang.harness.journal import (
    JournalLoadPolicy,
    JournalRecordCodec,
)
from loushang.harness.plugin_management.model.records import PluginInstallationKeyV1
from loushang.harness.plugin_management.private_data.confirmation import (
    PRIVATE_DATA_CONFIRMATION_JOURNAL_NAME,
    PluginPrivateDataConfirmationJournal,
)
from loushang.harness.plugin_management.private_data.deletion import (
    PluginPrivateDataConfirmationAuthorityPort,
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionEventV1,
    PluginPrivateDataDeletionPlanV1,
    PluginPrivateDataDeletionReceiptV1,
    PrivateDataDeletionDisposition,
    PrivateDataDeletionTarget,
    _find_deletion_completion,
    _same_deletion_operation,
    _validate_deletion_sequence,
    remove_started_private_tree,
    require_confirmed_deletion_command,
)
from loushang.harness.plugin_management.private_data.journal import (
    _PrivateDataJournalStorage,
)
from loushang.harness.plugin_management.state.ledger import PluginDesiredStateSnapshotV1
from loushang.harness.resources.packages._private_tree_posix import PrivatePosixTreeIO
from loushang.harness.sdk_surface import _restore_module_identities

PRIVATE_DATA_DELETION_JOURNAL_NAME = "private-data-deletions.jsonl"
_DeletionJournalT = TypeVar("_DeletionJournalT")


def bind_private_data_journals(
    state_root: Path, deletion_journal: Callable[[Path], _DeletionJournalT],
) -> tuple[PluginPrivateDataConfirmationJournal, _DeletionJournalT]:
    """Bind the confirmation and deletion histories to the same Product state root."""
    return (
        PluginPrivateDataConfirmationJournal(state_root / PRIVATE_DATA_CONFIRMATION_JOURNAL_NAME),
        deletion_journal(state_root),
    )


_TargetT = TypeVar("_TargetT", bound=PrivateDataDeletionTarget)
_EventT = TypeVar(
    "_EventT", bound=PluginPrivateDataDeletionEventV1[PrivateDataDeletionTarget]
)


class PrivateDataDeletionJournal(
    _PrivateDataJournalStorage[_EventT], Generic[_TargetT, _EventT]
):
    """Own exact deletion phases and replay; the caller retains the Product fence."""

    _duplicate_message = "Private-data deletion record has a duplicate JSON key"
    _unsafe_journal = "{label} journal is unsafe"
    _unsafe_parent = "{label} Product state is not private"
    _posix_only = True

    def __init__(
        self,
        path: Path,
        *,
        event_type: type[_EventT],
        codec: JournalRecordCodec[_EventT],
        label: str,
    ) -> None:
        super().__init__(path, codec=codec)
        self._event_type = event_type
        self._label = label
        self._write_policy = JournalLoadPolicy(partial_tail="repair")

    def events(self) -> tuple[_EventT, ...]:
        with self._read_lock(check_existing=True):
            return self._load_unlocked(self._read_policy)

    def started_for(self, plan: PluginPrivateDataDeletionPlanV1) -> _EventT | None:
        events = self.events()
        for index in range(len(events) - 1, -1, -1):
            event = events[index]
            if event.plan.installation_key == plan.installation_key:
                if event.phase == "completed":
                    return None
                return event if event.plan == plan else None
        return None

    def current_start(self) -> _EventT | None:
        return _open_start(self.events())

    def preview_plan(
        self,
        key: PluginInstallationKeyV1,
        *,
        owner_id: str,
        capture_target: Callable[[], _TargetT],
    ) -> PluginPrivateDataDeletionPlanV1:
        """Return pending work or observe a new target with the caller's fence held."""
        pending = self.current_start()
        if pending is not None:
            if pending.plan.installation_key != key:
                raise ValueError("Another private-data deletion is unfinished")
            return pending.plan
        return PluginPrivateDataDeletionPlanV1(
            installation_key=key, owner_id=owner_id, target_id=capture_target().target_id
        )

    def receipt_for(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> PluginPrivateDataDeletionReceiptV1 | None:
        event = _find_deletion_completion(self.events(), plan, confirmation)
        return None if event is None else event.receipt

    def execute_deletion(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
        *,
        capture_target: Callable[[], _TargetT],
        remove_started: Callable[
            [_EventT], tuple[PrivateDataDeletionDisposition, _EventT]
        ],
        receipt_id: Callable[[], str],
        stale_message: str,
        unfinished_message: str,
    ) -> PluginPrivateDataDeletionReceiptV1:
        """Execute original checkpoints inside the caller's admitted offline fence."""
        replay = self.receipt_for(plan, confirmation)
        if replay is not None:
            return replay
        started = self.current_start()
        if started is None:
            target = capture_target()
            if plan.target_id != target.target_id:
                raise ValueError(stale_message)
            started = self.record_start(plan, confirmation, target)
        elif started.plan != plan or started.confirmation != confirmation:
            raise ValueError(unfinished_message)
        disposition, terminal_start = remove_started(started)
        receipt = PluginPrivateDataDeletionReceiptV1._from_confirmed_plan(
            plan, confirmation, receipt_id=receipt_id, disposition=disposition
        )
        self.record_completion(terminal_start, receipt)
        return receipt

    def execute_confirmed_posix(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
        *,
        hold_target: Callable[[PluginInstallationKeyV1], AbstractContextManager[Path]],
        owner_id: str,
        io: PrivatePosixTreeIO,
        capture: Callable[[Path], _TargetT],
        confirmations: PluginPrivateDataConfirmationAuthorityPort,
        desired_snapshot: Callable[[], PluginDesiredStateSnapshotV1],
        tombstone_name: Callable[[_EventT], str],
        receipt_id: Callable[[], str],
    ) -> PluginPrivateDataDeletionReceiptV1:
        """Admit the command and keep Product quiescence through its receipt."""
        require_confirmed_deletion_command(
            plan, confirmation, owner_id=owner_id,
            invalid=f"{io.label} private-data deletion command is invalid",
        )
        with hold_target(plan.installation_key) as root:
            if not confirmations.is_confirmed(plan, confirmation):
                raise ValueError(f"{io.label} private-data confirmation is missing")
            installation = desired_snapshot().installation(plan.installation_key)
            if installation.selection.desired_state != "absent":
                raise ValueError(f"{io.label} Installation must be removed first")

            def remove_started(
                started: _EventT,
            ) -> tuple[PrivateDataDeletionDisposition, _EventT]:
                return remove_started_private_tree(
                    root, started, io=io, capture=capture,
                    make_tombstone_name=partial(tombstone_name, started),
                    record_renamed=self.record_renamed,
                )

            return self.execute_deletion(
                plan, confirmation, capture_target=partial(capture, root),
                remove_started=remove_started, receipt_id=receipt_id,
                stale_message=f"{io.label} private-data deletion plan is stale",
                unfinished_message="Another private-data deletion is unfinished",
            )

    def record_start(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
        target: _TargetT,
    ) -> _EventT:
        with self._write_lock():
            events = self._load_unlocked(self._write_policy)
            open_start = _open_start(events)
            if open_start is not None:
                if (
                    open_start.plan == plan
                    and open_start.confirmation == confirmation
                    and open_start.target == target
                ):
                    return open_start
                raise ValueError("Another private-data deletion is unfinished")
            if any(
                event.phase == "completed"
                and event.confirmation.confirmation_id == confirmation.confirmation_id
                for event in events
            ):
                raise ValueError("Private-data confirmation was already consumed")
            event = self._event_type(
                revision=len(events) + 1,
                phase="started",
                plan=plan,
                confirmation=confirmation,
                target=target,
            )
            self._append(event)
            return event

    def record_completion(
        self,
        started: _EventT,
        receipt: PluginPrivateDataDeletionReceiptV1,
    ) -> _EventT:
        if started.phase not in {"started", "renamed"}:
            raise ValueError("Private-data deletion start is required")
        if (started.target.root_identity is None) != (started.phase == "started"):
            raise ValueError("Private-data deletion rename evidence is required")
        with self._write_lock():
            events = self._load_unlocked(self._write_policy)
            if not events or _open_start(events) != started:
                replay = _find_deletion_completion(
                    events, started.plan, started.confirmation
                )
                if replay is not None and replay.receipt == receipt:
                    return replay
                raise ValueError("Private-data deletion start changed")
            event = self._event_type(
                revision=len(events) + 1,
                phase="completed",
                plan=started.plan,
                confirmation=started.confirmation,
                target=started.target,
                receipt=receipt,
            )
            self._append(event)
            return event

    def record_renamed(self, started: _EventT) -> _EventT:
        if (
            started.phase not in {"started", "renamed"}
            or started.target.root_identity is None
        ):
            raise ValueError("Present private-data deletion start is required")
        with self._write_lock():
            events = self._load_unlocked(self._write_policy)
            current = _open_start(events)
            if current is None or not _same_deletion_operation(current, started):
                raise ValueError("Private-data deletion start changed")
            if current.phase == "renamed":
                return current
            event = self._event_type(
                revision=len(events) + 1,
                phase="renamed",
                plan=started.plan,
                confirmation=started.confirmation,
                target=started.target,
            )
            self._append(event)
            return event

    def _append(self, event: _EventT) -> None:
        self._journal.append(event)

    def _load_unlocked(self, policy: JournalLoadPolicy) -> tuple[_EventT, ...]:
        events = self._load_existing(policy)
        if events is None:
            return ()
        _validate_deletion_sequence(
            events,
            revision_error="Private-data deletion revisions are inconsistent",
            start_error="Private-data deletion starts are inconsistent",
            rename_error="Private-data deletion rename has no exact start",
            completion_error="Private-data deletion completion has no exact start",
        )
        return events

class PosixProductDeletionJournal(PrivateDataDeletionJournal[_TargetT, _EventT]):
    """Apply the same Product target and identity policy on preview and execution."""

    _posix_owner_id: str
    _posix_capture: Callable[..., _TargetT]
    _posix_tombstone_name: Callable[[_EventT], str]
    _posix_receipt_id: Callable[
        [PluginPrivateDataDeletionPlanV1, PluginPrivateDataDeletionConfirmationV1], str
    ]

    def preview_target(
        self, key: PluginInstallationKeyV1, root: Path, *, private_base: Path
    ) -> PluginPrivateDataDeletionPlanV1:
        return self.preview_plan(
            key,
            owner_id=self._posix_owner_id,
            capture_target=partial(self._posix_capture, root, private_base=private_base),
        )

    def execute_bound_posix(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
        *,
        hold_target: Callable[[PluginInstallationKeyV1], AbstractContextManager[Path]],
        private_base: Path,
        io: PrivatePosixTreeIO,
        confirmations: PluginPrivateDataConfirmationAuthorityPort,
        desired_snapshot: Callable[[], PluginDesiredStateSnapshotV1],
    ) -> PluginPrivateDataDeletionReceiptV1:
        return self.execute_confirmed_posix(
            plan, confirmation, owner_id=self._posix_owner_id, io=io,
            hold_target=hold_target, capture=partial(self._posix_capture, private_base=private_base),
            confirmations=confirmations, desired_snapshot=desired_snapshot,
            tombstone_name=self._posix_tombstone_name,
            receipt_id=partial(self._posix_receipt_id, plan, confirmation),
        )


def _open_start(
    events: tuple[_EventT, ...],
) -> _EventT | None:
    if events and events[-1].phase in {"started", "renamed"}:
        return events[-1]
    return None


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.private_data_deletion_journal"
)
