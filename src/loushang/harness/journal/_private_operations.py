"""Generation-checked selection and rollback over one private JSONL owner.

Sync and async exits retain their original lock and exception scopes.
"""

from __future__ import annotations

import asyncio
import os
import re
import stat
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from contextlib import AbstractContextManager, asynccontextmanager, contextmanager
from dataclasses import replace
from pathlib import Path
from typing import ClassVar, Generic, Literal, Self, TypeVar, cast

from .codec import JournalCodecError, JournalRecordCodec
from .jsonl import (
    JournalFileError,
    JournalLockUnavailable,
    append_jsonl_record,
    journal_file_lock,
    load_jsonl,
)
from .types import (
    DURABLE_LOCKED_JOURNAL,
    SORTED_UNICODE_JSONL_FORMAT,
    JournalFormatProfile,
    JournalLoadPolicy,
    JsonlSnapshot,
)

_SELECTION_RECORD_VERSION = 1
_SelectionOperation = Literal["enable", "rollback"]
_SelectionCommand = Literal["status", "run", "rollback", "enable"]
_SelectionState = Literal["unconfigured", "enabled", "disabled"]
_OPERATION_ID = re.compile(r"[0-9a-f]{32}\Z")


class _SelectionRecordMethods:
    """Validation and wire format for one immutable selection transition."""

    __slots__ = ()
    _control_label: ClassVar[str]
    operation: _SelectionOperation
    state: Literal["enabled", "disabled"]
    selection_generation: int
    record_revision: int
    operation_id: str
    record_version: int

    def __post_init__(self) -> None:
        expected_state = "enabled" if self.operation == "enable" else "disabled"
        if self.operation not in {"enable", "rollback"} or self.state != expected_state:
            raise ValueError(f"{self._control_label} control transition is invalid")
        if type(self.selection_generation) is not int or self.selection_generation < 1:
            raise ValueError(f"{self._control_label} selection generation is invalid")
        if type(self.record_revision) is not int or self.record_revision < 1:
            raise ValueError(f"{self._control_label} control revision is invalid")
        if _OPERATION_ID.fullmatch(self.operation_id) is None:
            raise ValueError(f"{self._control_label} control operation is invalid")
        if (
            type(self.record_version) is not int
            or self.record_version != _SELECTION_RECORD_VERSION
        ):
            raise ValueError(f"{self._control_label} control record is unsupported")

    def to_dict(self) -> dict[str, object]:
        return {
            "operation": self.operation,
            "operationId": self.operation_id,
            "recordRevision": self.record_revision,
            "recordVersion": self.record_version,
            "selectionGeneration": self.selection_generation,
            "state": self.state,
        }

    @classmethod
    def from_dict(cls, value: object) -> Self:
        if not isinstance(value, dict) or set(value) != {
            "operation",
            "operationId",
            "recordRevision",
            "recordVersion",
            "selectionGeneration",
            "state",
        }:
            raise ValueError(f"{cls._control_label} control record fields are invalid")
        operation = value["operation"]
        state = value["state"]
        operation_id = value["operationId"]
        generation = value["selectionGeneration"]
        revision = value["recordRevision"]
        version = value["recordVersion"]
        if (
            operation not in {"enable", "rollback"}
            or state not in {"enabled", "disabled"}
            or not isinstance(operation_id, str)
            or type(generation) is not int
            or type(revision) is not int
            or type(version) is not int
        ):
            raise ValueError(f"{cls._control_label} control record is invalid")
        return cast(Callable[..., Self], cls)(
            operation=cast(_SelectionOperation, operation),
            state=cast(Literal["enabled", "disabled"], state),
            selection_generation=generation,
            record_revision=revision,
            operation_id=operation_id,
            record_version=version,
        )


class _SelectionSnapshotMethods:
    """A configured selection is valid only with a durable generation."""

    __slots__ = ()
    _control_label: ClassVar[str]
    state: _SelectionState
    selection_generation: int
    record_revision: int

    def __post_init__(self) -> None:
        if self.state not in {"unconfigured", "enabled", "disabled"}:
            raise ValueError(f"{self._control_label} control state is invalid")
        if type(self.selection_generation) is not int or self.selection_generation < 0:
            raise ValueError(f"{self._control_label} selection generation is invalid")
        if type(self.record_revision) is not int or self.record_revision < 0:
            raise ValueError(f"{self._control_label} control revision is invalid")
        if self.state == "unconfigured":
            if self.selection_generation != 0 or self.record_revision != 0:
                raise ValueError("Unconfigured canary control must be generation zero")
        elif self.selection_generation < 1 or self.record_revision < 1:
            raise ValueError("Configured canary control must have durable identity")


RecordT = TypeVar("RecordT", bound=_SelectionRecordMethods)
SnapshotT = TypeVar("SnapshotT", bound=_SelectionSnapshotMethods)
_SelectionResultT = TypeVar("_SelectionResultT")
_JournalFailure = Literal["busy", "corrupt", "unsafe", "write_failed"]


class _PrivateJournalOperations(Generic[RecordT, SnapshotT]):
    """Serialize a durable selection and its rollback using one private Journal."""

    _storage_label: str
    _timeout_message: str
    _control_label: str
    _code_prefix: str
    _record_type: Callable[..., RecordT]
    _snapshot_type: Callable[..., SnapshotT]
    _format_profile: JournalFormatProfile = SORTED_UNICODE_JSONL_FORMAT
    _domain_error_type: type[Exception]

    def __init__(self, path: str | Path) -> None:
        self._path = Path(os.path.abspath(Path(path).expanduser()))
        self._unlocked_durability = replace(DURABLE_LOCKED_JOURNAL, locking=False)
        self._load_policy = JournalLoadPolicy(partial_tail="raise")

    @property
    def _record_codec(self) -> JournalRecordCodec[RecordT]:
        raise NotImplementedError

    def _journal_error(self, kind: _JournalFailure, *, context: int = 0) -> Exception:
        suffix = {
            "busy": "control_busy",
            "corrupt": "control_corrupt",
            "unsafe": "control_storage_unsafe",
            "write_failed": "control_write_failed",
        }[kind]
        return self._error(f"{self._code_prefix}_{suffix}", selection_generation=context)

    def _error(self, code: str, *, selection_generation: int = 0) -> Exception:
        return cast(Callable[..., Exception], self._domain_error_type)(
            code=code, path=self._path, selection_generation=selection_generation
        )

    def enable(self, *, operation_id: str) -> SnapshotT:
        return self._transition("enable", operation_id=operation_id)

    def rollback(self, *, operation_id: str) -> SnapshotT:
        return self._transition("rollback", operation_id=operation_id)

    async def enable_async(
        self,
        *,
        operation_id: str,
        timeout_seconds: float,
    ) -> SnapshotT:
        return await self._transition_async(
            "enable",
            operation_id=operation_id,
            timeout_seconds=timeout_seconds,
        )

    async def rollback_async(
        self,
        *,
        operation_id: str,
        timeout_seconds: float,
    ) -> SnapshotT:
        return await self._transition_async(
            "rollback",
            operation_id=operation_id,
            timeout_seconds=timeout_seconds,
        )

    async def execute_selection_command(
        self,
        operation: _SelectionCommand,
        *,
        timeout_seconds: float,
        new_operation_id: Callable[[], str],
        run_admitted: Callable[[SnapshotT], Awaitable[_SelectionResultT]],
        report_selection: Callable[[_SelectionCommand, SnapshotT], _SelectionResultT],
        report_failure: Callable[[_SelectionCommand, str, int], _SelectionResultT],
    ) -> _SelectionResultT:
        """Serialize control changes, reads and the admitted operation."""
        try:
            if operation == "status":
                snapshot = await self.snapshot_async(timeout_seconds=timeout_seconds)
            elif operation == "enable":
                snapshot = await self.enable_async(
                    operation_id=new_operation_id(), timeout_seconds=timeout_seconds,
                )
            elif operation == "rollback":
                snapshot = await self.rollback_async(
                    operation_id=new_operation_id(), timeout_seconds=timeout_seconds,
                )
            else:
                async with self.admitted_run_async(timeout_seconds=timeout_seconds) as snapshot:
                    return await run_admitted(snapshot)
            return report_selection(operation, snapshot)
        except self._domain_error_type as error:
            return report_failure(
                operation, getattr(error, "code"), getattr(error, "selection_generation"),
            )

    def _transition(
        self,
        operation: _SelectionOperation,
        *,
        operation_id: str,
    ) -> SnapshotT:
        self._require_operation_id(operation_id)
        with self._private_lock(create=True, mode="exclusive"):
            return self._apply_transition(operation, operation_id=operation_id)

    async def _transition_async(
        self,
        operation: _SelectionOperation,
        *,
        operation_id: str,
        timeout_seconds: float,
    ) -> SnapshotT:
        self._require_operation_id(operation_id)
        context = await self._acquire_private_lock_async(
            create=True, mode="exclusive", timeout_seconds=timeout_seconds
        )
        try:
            return self._apply_transition(operation, operation_id=operation_id)
        finally:
            context.__exit__(None, None, None)

    def _require_operation_id(self, operation_id: str) -> None:
        if _OPERATION_ID.fullmatch(operation_id) is None:
            raise ValueError(f"{self._control_label} operation id is invalid")

    def _apply_transition(
        self,
        operation: _SelectionOperation,
        *,
        operation_id: str,
    ) -> SnapshotT:
        records = self._load_unlocked()
        target_state: Literal["enabled", "disabled"] = (
            "enabled" if operation == "enable" else "disabled"
        )
        current = self._project_snapshot(records)
        if current.state == target_state:
            return current
        record = self._record_type(
            operation=operation,
            state=target_state,
            selection_generation=current.selection_generation + 1,
            record_revision=current.record_revision + 1,
            operation_id=operation_id,
        )
        try:
            append_jsonl_record(
                self._path,
                record,
                record_codec=self._record_codec,
                format_profile=self._format_profile,
                durability=self._unlocked_durability,
            )
        except (JournalCodecError, JournalFileError, OSError) as error:
            raise self._journal_error(
                "write_failed", context=current.selection_generation
            ) from error
        return self._project_snapshot((record,))

    def _validate_records(self, records: tuple[RecordT, ...]) -> None:
        prior_state: str | None = None
        operation_ids: set[str] = set()
        for expected, record in enumerate(records, start=1):
            if (
                record.record_revision != expected
                or record.selection_generation != expected
                or record.state == prior_state
                or record.operation_id in operation_ids
            ):
                raise ValueError(f"{self._control_label} control history is invalid")
            prior_state = record.state
            operation_ids.add(record.operation_id)

    def _project_snapshot(self, records: tuple[RecordT, ...]) -> SnapshotT:
        if not records:
            return self._snapshot_type("unconfigured", 0, 0)
        current = records[-1]
        return self._snapshot_type(
            state=current.state,
            selection_generation=current.selection_generation,
            record_revision=current.record_revision,
        )

    def _require_admitted(self, snapshot: SnapshotT) -> None:
        if snapshot.state != "enabled":
            raise self._error(
                f"{self._code_prefix}_disabled",
                selection_generation=snapshot.selection_generation,
            )

    @property
    def path(self) -> Path:
        return self._path

    def snapshot(self) -> SnapshotT:
        """Read the current projection without creating storage."""
        if not self._path.exists():
            return self._project_snapshot(())
        try:
            with self._private_lock(create=False, mode="shared"):
                return self._snapshot_unlocked()
        except FileNotFoundError:
            return self._project_snapshot(())

    async def snapshot_async(self, *, timeout_seconds: float) -> SnapshotT:
        """Read the projection with asynchronous lock acquisition."""
        if not self._path.exists():
            return self._project_snapshot(())
        context = await self._acquire_private_lock_async(
            create=False, mode="shared", timeout_seconds=timeout_seconds
        )
        try:
            return self._snapshot_unlocked()
        finally:
            context.__exit__(None, None, None)

    @contextmanager
    def admitted_run(self) -> Iterator[SnapshotT]:
        """Hold the admitted snapshot until the operation has settled."""
        with self._private_lock(create=True, mode="exclusive"):
            snapshot = self._snapshot_unlocked()
            self._require_admitted(snapshot)
            yield snapshot

    @asynccontextmanager
    async def admitted_run_async(
        self, *, timeout_seconds: float
    ) -> AsyncIterator[SnapshotT]:
        """Wait asynchronously for admission and retain the lock through use."""
        context = await self._acquire_private_lock_async(
            create=True, mode="exclusive", timeout_seconds=timeout_seconds
        )
        try:
            snapshot = self._snapshot_unlocked()
            self._require_admitted(snapshot)
            yield snapshot
        finally:
            context.__exit__(None, None, None)

    async def _acquire_private_lock_async(
        self,
        *,
        create: bool,
        mode: Literal["exclusive", "shared"],
        timeout_seconds: float,
    ) -> AbstractContextManager[None]:
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or timeout_seconds <= 0
        ):
            raise ValueError(self._timeout_message)
        loop = asyncio.get_running_loop()
        deadline = loop.time() + float(timeout_seconds)
        while True:
            candidate = self._private_lock(create=create, mode=mode, blocking=False)
            try:
                candidate.__enter__()
            except JournalLockUnavailable:
                remaining = deadline - loop.time()
                if remaining <= 0:
                    raise self._journal_error("busy") from None
                await asyncio.sleep(min(0.01, remaining))
            else:
                return candidate

    def _snapshot_unlocked(self) -> SnapshotT:
        return self._project_snapshot(self._load_unlocked())

    def _load_unlocked(self) -> tuple[RecordT, ...]:
        if not self._path.exists():
            return ()
        try:
            snapshot: JsonlSnapshot[None, RecordT] = load_jsonl(
                self._path,
                record_codec=self._record_codec,
                format_profile=self._format_profile,
                durability=self._unlocked_durability,
                load_policy=self._load_policy,
            )
            records = snapshot.records
            self._validate_records(records)
            return records
        except (JournalCodecError, JournalFileError, OSError, ValueError) as error:
            raise self._journal_error("corrupt") from error

    def _private_lock(
        self,
        *,
        create: bool,
        mode: Literal["exclusive", "shared"],
        blocking: bool = True,
    ) -> AbstractContextManager[None]:
        return self._private_lock_context(create=create, mode=mode, blocking=blocking)

    @contextmanager
    def _private_lock_context(
        self,
        *,
        create: bool,
        mode: Literal["exclusive", "shared"],
        blocking: bool,
    ) -> Iterator[None]:
        try:
            if create:
                self._path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            _assert_private_storage(
                self._path, require_parent=create, label=self._storage_label
            )
            with journal_file_lock(
                self._path,
                mode,
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                blocking=blocking,
                create=create,
            ):
                _assert_private_storage(
                    self._path, require_parent=True, label=self._storage_label
                )
                yield
        except self._domain_error_type:
            raise
        except JournalLockUnavailable:
            raise
        except OSError as error:
            raise self._journal_error("unsafe") from error


def _assert_private_storage(path: Path, *, require_parent: bool, label: str) -> None:
    parent = path.parent
    try:
        parent_metadata = parent.lstat()
    except FileNotFoundError:
        if require_parent:
            raise
        return
    if (
        not stat.S_ISDIR(parent_metadata.st_mode)
        or parent.is_symlink()
        or (os.name == "posix" and parent_metadata.st_mode & 0o077)
        or not _owned_by_current_user(parent_metadata)
    ):
        raise OSError(f"{label} parent is not private")
    _assert_private_regular_file(path, required=False, label=label)
    _assert_private_regular_file(
        path.with_name(f"{path.name}{DURABLE_LOCKED_JOURNAL.lock_suffix}"),
        required=False,
        label=label,
    )


def _assert_private_regular_file(path: Path, *, required: bool, label: str) -> None:
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        if required:
            raise
        return
    if (
        not stat.S_ISREG(metadata.st_mode)
        or path.is_symlink()
        or metadata.st_nlink != 1
        or (os.name == "posix" and metadata.st_mode & 0o077)
        or not _owned_by_current_user(metadata)
    ):
        raise OSError(f"{label} file is not private")


def _owned_by_current_user(metadata: os.stat_result) -> bool:
    getuid = getattr(os, "geteuid", None)
    return not callable(getuid) or metadata.st_uid == getuid()
