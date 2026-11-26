"""Strict JSONL custody shared by private-data histories."""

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
