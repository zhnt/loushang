"""Exact restore and result-confirmation histories over the existing Journal.

Product supplies the persisted identity/record codec and limits. These owners
retain the original POSIX action contracts; Windows uses only the explicit
history validator and keeps its native publication/transaction admission.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Generic, Literal, Self, TypeVar

from loushang.harness.journal import (
    JournalLoadPolicy,
    JournalRecordCodec,
    journal_file_lock,
    journal_file_read_lock,
)
from loushang.harness.journal._path_admission import (
    private_journal_exists,
    require_private_journal_parent,
)
from loushang.harness.journal.jsonl import (
    _externally_locked_private_records,
    _load_unique_records,
)

from ._private_data_records import (
    PrivateDataRestoreRecordWire,
    _matches_restore_source,
    _valid_digest,
    private_data_identity_digest,
)
from .records import PluginInstallationKeyV1


@dataclass(frozen=True, init=False, repr=False, eq=False)
class PrivateDataRestoreEvent(PrivateDataRestoreRecordWire):
    __slots__ = ()
    _plugin_id: ClassVar[str]

    revision: int
    phase: Literal["started", "completed"]
    installation_key: PluginInstallationKeyV1
    backup_id: str
    deletion_receipt_id: str
    restore_id: str
    record_digest: str
    record_version: int = 1

    _unsigned_order = (
        "backupId",
        "deletionReceiptId",
        "installationKey",
        "phase",
        "recordVersion",
        "restoreId",
        "revision",
    )

    def __post_init__(self) -> None:
        if (
            type(self.revision) is not int
            or self.revision < 1
            or self.phase not in {"started", "completed"}
            or not _matches_restore_source(
                self.installation_key,
                self.backup_id,
                self.deletion_receipt_id,
                plugin_id=self._plugin_id,
            )
            or self.restore_id
            != self._restore_id_for(
                self.installation_key, self.backup_id, self.deletion_receipt_id
            )
            or self.record_version != 1
            or self.record_digest != self._digest_document(self._unsigned())
        ):
            raise ValueError(f"{self._label} restore event is invalid")

    @classmethod
    def create(
        cls,
        *,
        revision: int,
        phase: Literal["started", "completed"],
        installation_key: PluginInstallationKeyV1,
        backup_id: str,
        deletion_receipt_id: str,
    ) -> Self:
        return cls._seal(
            revision=revision,
            phase=phase,
            installation_key=installation_key,
            backup_id=backup_id,
            deletion_receipt_id=deletion_receipt_id,
            restore_id=cls._restore_id_for(
                installation_key, backup_id, deletion_receipt_id
            ),
            record_version=1,
        )


_CONFIRMATION_FIELDS = (
    "backupId",
    "deletionReceiptId",
    "installationKey",
    "restoreCompletionDigest",
    "restoredTargetId",
    "restoreId",
)


@dataclass(frozen=True, init=False, repr=False, eq=False)
class PrivateDataRestoreConfirmation(PrivateDataRestoreRecordWire):
    __slots__ = ()
    _plugin_id: ClassVar[str]
    _confirmation_prefix: ClassVar[str]
    _confirmation_domain: ClassVar[bytes]

    revision: int
    installation_key: PluginInstallationKeyV1
    backup_id: str
    deletion_receipt_id: str
    restore_id: str
    restore_completion_digest: str
    restored_target_id: str
    confirmation_id: str
    record_digest: str
    record_version: int = 1

    _unsigned_order = (
        *_CONFIRMATION_FIELDS,
        "confirmationId",
        "recordVersion",
        "revision",
    )

    def __post_init__(self) -> None:
        if (
            type(self.revision) is not int
            or self.revision < 1
            or not _matches_restore_source(
                self.installation_key,
                self.backup_id,
                self.deletion_receipt_id,
                plugin_id=self._plugin_id,
            )
            or not isinstance(self.restore_id, str)
            or self.restore_id
            != self._restore_id_for(
                self.installation_key, self.backup_id, self.deletion_receipt_id
            )
            or not _valid_digest(self.restore_completion_digest)
            or not isinstance(self.restored_target_id, str)
            or not self.restored_target_id.startswith("present:")
            or self.record_version != 1
            or self.confirmation_id != self._expected_id()
            or self.record_digest != self._digest_document(self._unsigned())
        ):
            raise ValueError(f"{self._label} restore confirmation is invalid")

    @classmethod
    def create(
        cls,
        *,
        revision: int,
        installation_key: PluginInstallationKeyV1,
        backup_id: str,
        deletion_receipt_id: str,
        restore_id: str,
        restore_completion_digest: str,
        restored_target_id: str,
    ) -> Self:
        values: dict[str, object] = {
            "installation_key": installation_key,
            "backup_id": backup_id,
            "deletion_receipt_id": deletion_receipt_id,
            "restore_id": restore_id,
            "restore_completion_digest": restore_completion_digest,
            "restored_target_id": restored_target_id,
        }
        return cls._seal(
            **values,
            revision=revision,
            record_version=1,
            confirmation_id=cls._confirmation_id(cls._encode_values(values)),
        )

    def _facts(self) -> dict[str, object]:
        document = self._unsigned()
        return {key: document[key] for key in _CONFIRMATION_FIELDS}

    def _expected_id(self) -> str:
        return self._confirmation_id(self._facts())

    def matches_restore_result(self, other: Self) -> bool:
        return (
            self.to_dict()
            == {
                **other.to_dict(),
                "revision": self.revision,
                "recordDigest": self.record_digest,
            }
            and self.confirmation_id == other.confirmation_id
        )

    @classmethod
    def _confirmation_id(cls, facts: dict[str, object]) -> str:
        return cls._confirmation_prefix + private_data_identity_digest(
            cls._confirmation_domain, facts
        )


_EventT = TypeVar("_EventT", bound=PrivateDataRestoreEvent)
_ConfirmationT = TypeVar("_ConfirmationT", bound=PrivateDataRestoreConfirmation)


def validate_restore_history(
    events: tuple[PrivateDataRestoreEvent, ...],
    *,
    bind_deletion_backup: bool,
    revision_error: str,
    starts_error: str,
    completion_error: str,
) -> None:
    """Check the original two-phase history, with explicit Windows binding."""
    pending: PrivateDataRestoreEvent | None = None
    seen: set[str] = set()
    consumed: dict[tuple[PluginInstallationKeyV1, str], str] = {}
    for revision, event in enumerate(events, 1):
        if event.revision != revision:
            raise ValueError(revision_error)
        if event.phase == "started":
            prior_backup = (
                consumed.get((event.installation_key, event.deletion_receipt_id))
                if bind_deletion_backup
                else None
            )
            if (
                pending is not None
                or event.restore_id in seen
                or (prior_backup is not None and prior_backup != event.backup_id)
            ):
                raise ValueError(starts_error)
            pending = event
            seen.add(event.restore_id)
            if bind_deletion_backup:
                consumed[(event.installation_key, event.deletion_receipt_id)] = (
                    event.backup_id
                )
        elif (
            pending is None
            or event.restore_id != pending.restore_id
            or event.installation_key != pending.installation_key
            or event.backup_id != pending.backup_id
            or event.deletion_receipt_id != pending.deletion_receipt_id
        ):
            raise ValueError(completion_error)
        else:
            pending = None


class PrivateDataRestoreJournal(Generic[_EventT]):
    """Keep exact begin/complete retries; native effects remain with Resources."""

    def __init__(
        self,
        path: Path,
        *,
        event_type: type[_EventT],
        codec: JournalRecordCodec[_EventT],
        identity_for: Callable[[PluginInstallationKeyV1, str, str], str],
        label: str,
        max_events: int,
        max_bytes: int,
    ) -> None:
        self._path = path
        self._event_type = event_type
        self._identity_for = identity_for
        self._label = label
        self._max_events = max_events
        self._max_bytes = max_bytes
        self._journal = _externally_locked_private_records(path, record_codec=codec)
        self._load_policy = JournalLoadPolicy(partial_tail="raise", create_lock=False)

    @property
    def path(self) -> Path:
        return self._path

    def events(self) -> tuple[_EventT, ...]:
        self._require_private_parent()
        with journal_file_read_lock(self._path, "shared", create_lock=False):
            return self._load_unlocked()

    def require_started(self, restore_id: str, *, error: str) -> None:
        """Require prior publication intent while retaining read-only access."""
        if not any(event.restore_id == restore_id for event in self.events()):
            raise ValueError(error)

    def completed_for(self, restore_id: str) -> _EventT:
        """Find the exact completion while retaining the global unfinished barrier."""
        events = self.events()
        completion = next(
            (
                item
                for item in reversed(events)
                if item.restore_id == restore_id and item.phase == "completed"
            ),
            None,
        )
        if completion is None or (events and events[-1].phase == "started"):
            raise ValueError(f"{self._label} restore is not completed")
        return completion

    def begin(
        self,
        *,
        key: PluginInstallationKeyV1,
        backup_id: str,
        deletion_receipt_id: str,
    ) -> _EventT:
        restore_id = self._identity_for(key, backup_id, deletion_receipt_id)
        self._require_private_parent()
        with journal_file_lock(self._path, "exclusive"):
            events = self._load_unlocked()
            if any(
                item.deletion_receipt_id == deletion_receipt_id
                and item.installation_key == key
                and item.restore_id != restore_id
                for item in events
            ):
                raise ValueError(f"{self._label} deletion has another restore")
            if (
                events
                and events[-1].phase == "started"
                and events[-1].restore_id != restore_id
            ):
                raise ValueError(f"Another {self._label} restore is unfinished")
            existing = next(
                (item for item in reversed(events) if item.restore_id == restore_id),
                None,
            )
            if existing is not None:
                return existing
            if len(events) >= self._max_events:
                raise ValueError(f"{self._label} restore journal is full")
            started = self._event_type.create(
                revision=len(events) + 1,
                phase="started",
                installation_key=key,
                backup_id=backup_id,
                deletion_receipt_id=deletion_receipt_id,
            )
            self._append(started)
            return started

    def complete(self, started: _EventT) -> _EventT:
        if started.phase != "started":
            raise ValueError(f"{self._label} restore start is required")
        self._require_private_parent()
        with journal_file_lock(self._path, "exclusive"):
            events = self._load_unlocked()
            if (
                events
                and events[-1].phase == "completed"
                and events[-1].restore_id == started.restore_id
            ):
                return events[-1]
            if not events or events[-1] != started or len(events) >= self._max_events:
                raise ValueError(f"{self._label} restore start changed")
            completed = self._event_type.create(
                revision=len(events) + 1,
                phase="completed",
                installation_key=started.installation_key,
                backup_id=started.backup_id,
                deletion_receipt_id=started.deletion_receipt_id,
            )
            self._append(completed)
            return completed

    def _append(self, event: _EventT) -> None:
        self._journal.append(event)

    def _load_unlocked(self) -> tuple[_EventT, ...]:
        if not self._require_safe_journal():
            return ()
        events = _load_unique_records(
            self._journal, self._load_policy,
            duplicate_message=f"{self._label} restore event repeats a field",
        )
        if len(events) > self._max_events:
            raise ValueError(f"{self._label} restore journal is full")
        validate_restore_history(
            events,
            bind_deletion_backup=False,
            revision_error=f"{self._label} restore revisions changed",
            starts_error=f"{self._label} restore starts changed",
            completion_error=f"{self._label} restore completion changed",
        )
        return events

    def _require_safe_journal(self) -> bool:
        return private_journal_exists(
            self._path,
            message=f"{self._label} restore journal is unsafe",
            posix_only=False,
            max_bytes=self._max_bytes,
        )

    def _require_private_parent(self) -> None:
        require_private_journal_parent(
            self._path,
            message=f"{self._label} restore Product state is not private",
            posix_only=False,
        )


class PrivateDataRestoreConfirmationJournal(Generic[_ConfirmationT]):
    """Record one exact verified tree result per completed restore."""

    def __init__(
        self,
        path: Path,
        *,
        record_type: type[_ConfirmationT],
        codec: JournalRecordCodec[_ConfirmationT],
        label: str,
        max_records: int,
        max_bytes: int,
    ) -> None:
        self._path = path
        self._record_type = record_type
        self._label = label
        self._max_records = max_records
        self._max_bytes = max_bytes
        self._journal = _externally_locked_private_records(path, record_codec=codec)
        self._load_policy = JournalLoadPolicy(partial_tail="raise", create_lock=False)

    @property
    def path(self) -> Path:
        return self._path

    def records(self) -> tuple[_ConfirmationT, ...]:
        self._require_private_parent()
        with journal_file_read_lock(self._path, "shared", create_lock=False):
            return self._load_unlocked()

    def revision_for(self, restore_id: str) -> int:
        records = self.records()
        previous = self._result_for(records, restore_id)
        return len(records) + 1 if previous is None else previous.revision

    def require_current(
        self,
        confirmation_id: str,
        key: PluginInstallationKeyV1,
        backup_id: str,
        completion: PrivateDataRestoreEvent,
        target_id: str,
        *,
        message: str,
    ) -> _ConfirmationT:
        matched = next(
            (
                item
                for item in reversed(self.records())
                if item.confirmation_id == confirmation_id
            ),
            None,
        )
        if (
            matched is None
            or matched.installation_key != key
            or matched.backup_id != backup_id
            or matched.restore_id != completion.restore_id
            or matched.deletion_receipt_id != completion.deletion_receipt_id
            or matched.restore_completion_digest != completion.record_digest
            or matched.restored_target_id != target_id
        ):
            raise ValueError(message)
        return matched

    def record(self, confirmation: _ConfirmationT) -> _ConfirmationT:
        if not isinstance(confirmation, self._record_type):
            raise TypeError(f"{self._label} restore confirmation is required")
        self._require_private_parent()
        with journal_file_lock(self._path, "exclusive"):
            records = self._load_unlocked()
            previous = self._result_for(records, confirmation.restore_id)
            if previous is not None:
                if not previous.matches_restore_result(confirmation):
                    raise ValueError(f"{self._label} restore confirmation changed")
                return previous
            if (
                len(records) >= self._max_records
                or confirmation.revision != len(records) + 1
            ):
                raise ValueError(f"{self._label} restore confirmation revision changed")
            self._journal.append(confirmation)
            return confirmation

    @staticmethod
    def _result_for(
        records: tuple[_ConfirmationT, ...], restore_id: str
    ) -> _ConfirmationT | None:
        return next(
            (item for item in reversed(records) if item.restore_id == restore_id),
            None,
        )

    def _load_unlocked(self) -> tuple[_ConfirmationT, ...]:
        if not private_journal_exists(
            self._path,
            message=f"{self._label} restore confirmation journal is unsafe",
            posix_only=False,
            max_bytes=self._max_bytes,
        ):
            return ()
        records = _load_unique_records(
            self._journal, self._load_policy,
            duplicate_message=f"{self._label} restore confirmation repeats a field",
        )
        if len(records) > self._max_records:
            raise ValueError(f"{self._label} restore confirmation journal is full")
        seen: set[str] = set()
        for revision, record in enumerate(records, 1):
            if record.revision != revision or record.restore_id in seen:
                raise ValueError(f"{self._label} restore confirmations changed")
            seen.add(record.restore_id)
        return records

    def _require_private_parent(self) -> None:
        require_private_journal_parent(
            self._path,
            message=f"{self._label} restore confirmation root is not private",
            posix_only=False,
        )
