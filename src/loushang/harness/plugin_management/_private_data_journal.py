"""Strict private-data JSONL custody shared by restore and expiry histories."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from pathlib import Path
from typing import ClassVar, Generic, TypeVar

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

_RecordT = TypeVar("_RecordT")


class _PrivateDataJournalStorage(Generic[_RecordT]):
    """Hold a private log under its original external file lock."""

    _record_label: ClassVar[str]
    _journal_label: ClassVar[str]
    _root_label: ClassVar[str]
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

    def _read_lock(self) -> AbstractContextManager[object]:
        self._require_private_parent()
        return journal_file_read_lock(self._path, "shared", create_lock=False)

    def _write_lock(self) -> AbstractContextManager[object]:
        self._require_private_parent()
        return journal_file_lock(self._path, "exclusive")

    def _load_bounded(
        self, policy: JournalLoadPolicy, *, max_bytes: int, max_records: Callable[[], int]
    ) -> tuple[_RecordT, ...]:
        if not self._require_safe_journal(max_bytes):
            return ()
        records = _load_unique_records(
            self._journal, policy,
            duplicate_message=f"{self._label} {self._record_label} repeats a field",
        )
        if len(records) > max_records():
            raise ValueError(f"{self._label} {self._journal_label} journal is full")
        return records

    def _require_safe_journal(self, max_bytes: int) -> bool:
        return private_journal_exists(
            self._path,
            message=f"{self._label} {self._journal_label} journal is unsafe",
            posix_only=False,
            max_bytes=max_bytes,
        )

    def _require_private_parent(self) -> None:
        require_private_journal_parent(
            self._path, message=f"{self._label} {self._root_label} is not private",
            posix_only=False,
        )
