"""Strict JSONL custody shared by private-data histories."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    ClassVar,
    Concatenate,
    Generic,
    ParamSpec,
    Protocol,
    TypeVar,
)

from loushang.harness.journal import (
    JournalLoadPolicy,
    JournalRecordCodec,
    journal_file_lock,
    journal_file_read_lock,
)
from loushang.harness.journal._path_admission import (
    private_journal_exists,
    private_journal_path,
    require_private_journal_parent,
)
from loushang.harness.journal._record_sequence import (
    _RevisionedRecord,
    read_numbered_records,
)
from loushang.harness.journal.jsonl import (
    _externally_locked_private_records,
    _load_unique_records,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.sdk_surface import _restore_module_identities

if TYPE_CHECKING:
    from loushang.harness.resources.packages._private_receipts_windows import (
        WindowsPrivateReceiptIO,
    )

_DEFAULT_MAX_RECORDS = 4096

_RecordT = TypeVar("_RecordT")
_JournalT = TypeVar("_JournalT")
_JournalContra = TypeVar("_JournalContra", contravariant=True)
_JournalOptions = ParamSpec("_JournalOptions")


class _StateJournalInitializer(Protocol[_JournalContra]):
    def __call__(self, owner: _JournalContra, /, state_root: Path) -> None: ...


def bind_product_state_journal(
    initialize: Callable[Concatenate[_JournalT, Path, _JournalOptions], None],
    filename: str,
    invalid_root: str,
    /,
    *args: _JournalOptions.args,
    **options: _JournalOptions.kwargs,
) -> _StateJournalInitializer[_JournalT]:
    """Bind an existing journal constructor to its file under Product state."""
    def __init__(self: _JournalT, state_root: Path) -> None:
        path = private_journal_path(state_root, filename, invalid_root=invalid_root)
        initialize(self, path, *args, **options)

    __init__.__module__ = bind_product_state_journal.__module__
    return __init__


class _PrivateDataJournalStorage(Generic[_RecordT]):
    """Hold a private log under its original external file lock."""

    _journal_label: ClassVar[str]
    _duplicate_message: ClassVar[str]
    _unsafe_journal: ClassVar[str]
    _unsafe_parent: ClassVar[str]
    _posix_only: ClassVar[bool] = False
    _label: str

    def __init__(
        self, path: Path, *, codec: JournalRecordCodec[_RecordT]
    ) -> None:
        self._path = path
        self._journal = _externally_locked_private_records(path, record_codec=codec)
        self._read_policy = JournalLoadPolicy(partial_tail="raise", create_lock=False)

    @property
    def path(self) -> Path:
        return self._path

    def _read_lock(self, *, check_existing: bool = False) -> AbstractContextManager[object]:
        self._require_private_parent()
        if check_existing:
            self._require_safe_journal()
        return journal_file_read_lock(self._path, "shared", create_lock=False)

    def _write_lock(self) -> AbstractContextManager[object]:
        self._require_private_parent()
        return journal_file_lock(self._path, "exclusive")

    def _load_existing(
        self, policy: JournalLoadPolicy, *, max_bytes: int | None = None
    ) -> tuple[_RecordT, ...] | None:
        if not self._require_safe_journal(max_bytes):
            return None
        return _load_unique_records(
            self._journal, policy,
            duplicate_message=self._duplicate_message.format(label=self._label),
        )

    def _load_bounded(
        self, policy: JournalLoadPolicy, *, max_bytes: int, max_records: Callable[[], int]
    ) -> tuple[_RecordT, ...]:
        records = self._load_existing(policy, max_bytes=max_bytes)
        if records is None:
            return ()
        if len(records) > max_records():
            raise ValueError(f"{self._label} {self._journal_label} journal is full")
        return records

    def _require_safe_journal(self, max_bytes: int | None = None) -> bool:
        return private_journal_exists(
            self._path,
            message=self._unsafe_journal.format(label=self._label),
            posix_only=self._posix_only,
            max_bytes=max_bytes,
        )

    def _require_private_parent(self) -> None:
        require_private_journal_parent(
            self._path, message=self._unsafe_parent.format(label=self._label),
            posix_only=self._posix_only,
        )


class _NumberedPrivateEvent(_RevisionedRecord, Protocol):
    def to_dict(self) -> dict[str, object]: ...


_EventT = TypeVar("_EventT", bound=_NumberedPrivateEvent)


class _WindowsPrivateEventLifetime:
    """Close an owned history view before releasing its native descriptor."""

    __slots__ = ()
    _label: ClassVar[str]
    _event_kind: ClassVar[str]
    _active: bool

    def _close(self) -> None:
        object.__setattr__(self, "_active", False)

    def _require_active(self) -> None:
        if not self._active:
            raise ValueError(f"{self._label} {self._event_kind} transaction is closed")


class _WindowsPrivateEventReader(Generic[_EventT]):
    """Read numbered private events under the caller's lock."""

    __slots__ = ()
    _label: ClassVar[str]
    _event_kind: ClassVar[str]
    _event_prefix: ClassVar[str]
    _max_events: ClassVar[int] = _DEFAULT_MAX_RECORDS
    _max_event_bytes: ClassVar[int]
    _receipt_io: ClassVar[WindowsPrivateReceiptIO]

    @property
    def _state_root(self) -> Path:
        raise NotImplementedError

    def _require_active(self) -> None:
        raise NotImplementedError

    def _scan(self) -> tuple[tuple[_EventT, ...], int | None]:
        raise NotImplementedError

    @classmethod
    def _event_path(cls, state_root: Path, revision: int) -> Path:
        return state_root / f"{cls._event_prefix}{revision:08d}.json"

    @classmethod
    def _read_events(
        cls, names: tuple[str, ...], *,
        state_root: Path,
        decode_record: Callable[[bytes], _EventT],
        validate_record: Callable[[bytes, _EventT], None] | None = None,
        record_changed: str = "revision changed",
        invalid_revision: str = "is invalid",
        invalid_sequence: str = "event sequence is invalid",
    ) -> tuple[tuple[_EventT, ...], int | None]:
        return read_numbered_records(
            names,
            prefix=cls._event_prefix,
            max_records=cls._max_events,
            label=f"{cls._label} {cls._event_kind}",
            read_record=lambda revision: cls._receipt_io.read_private_receipt(
                cls._event_path(state_root, revision), maximum_bytes=cls._max_event_bytes
            ),
            decode_record=decode_record,
            validate_record=validate_record,
            record_changed=record_changed,
            invalid_revision=invalid_revision,
            invalid_sequence=invalid_sequence,
        )

    def events(self) -> tuple[_EventT, ...]:
        """Reject an unpublished event before returning the verified history."""
        events, staged = self._scan()
        if staged is not None:
            raise ValueError(f"{self._label} {self._event_kind} event needs recovery")
        return events


class _WindowsPrivateEventHistory(_WindowsPrivateEventReader[_EventT]):
    """Publish and verify private events under the transaction's lock."""

    __slots__ = ()
    _writer_max_bytes: ClassVar[int | None] = None

    def _append(
        self, before: tuple[_EventT, ...], staged: int | None, event: _EventT
    ) -> _EventT:
        self._require_active()
        label = f"{self._label} {self._event_kind}"
        if len(before) >= self._max_events or staged not in {None, event.revision}:
            raise ValueError(f"{label} event needs recovery")
        payload = canonical_json_bytes(event.to_dict()) + b"\n"
        if len(payload) > self._max_event_bytes:
            raise ValueError(f"{label} event is too large")
        writer_max = self._writer_max_bytes
        self._receipt_io.write_private_receipt(
            self._event_path(self._state_root, event.revision),
            payload,
            maximum_bytes=self._max_event_bytes if writer_max is None else writer_max,
        )
        after, debt = self._scan()
        if after != (*before, event) or debt is not None:
            raise ValueError(f"{label} event changed")
        return event


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management._private_data_journal"
)
