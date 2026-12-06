"""Fixed Windows Worker journals over the original Resource custody owner.

Pure record/error/limit bindings carry Product vocabulary. File handles/locks
remain with WindowsJournalFileIO; these programs confer no Product authority.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Generic, Literal, Protocol, TypeVar

from loushang.foundation.windows_private_acl import WindowsPrivateDirectoryAcl
from loushang.harness.journal import JournalRecordCodec
from loushang.harness.resources.packages._windows_journal_file import (
    WindowsJournalFileIO,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.product_activation import (
    ProductWorkerActivationPolicyV1,
    ProductWorkerActivationReceiptV1,
)
from loushang.harness.worker.product_facts import CodingWorkerOptInV1

from ._native_approval import (
    _A,
    _N,
    NATIVE_APPROVAL_JOURNAL_NAME,
    NATIVE_APPROVAL_MAX_BYTES,
    NATIVE_APPROVAL_MAX_EVENTS,
    _NativeFactory,
    _next_native_approval_decision,
    _require_native_approval_command,
    decode_native_approval_history,
)
from ._opt_in import (
    _CODING_OPT_IN_CODEC,
    _MAX_EVENTS,
    _MAX_SEGMENT_BYTES,
    _OPAQUE,
    CodingWorkerOptInDecisionV1,
    CodingWorkerOptInJournalError,
    _OptInDecisionMethods,
    _OptInMutation,
    _OptInValue,
    decode_opt_in_history,
    latest_opt_in_decision,
    require_opt_in_plugin_id,
)
from ._receipts import (
    _CODING_RECEIPT_CODEC,
    _MAX_RECEIPT_SEGMENT_BYTES,
    _MAX_RECEIPTS,
    WORKER_RECEIPT_JOURNAL_NAME,
    CodingWorkerReceiptError,
    CodingWorkerReceiptRecordV1,
    _ReceiptRecordMethods,
    decode_receipt_history,
    latest_receipt_record,
    new_activation_receipt,
    receipt_matches_issuance,
)
from ._receipts import (
    _STRICT_LOAD as _RECEIPT_LOAD_POLICY,
)


class _RecordValue(Protocol):
    def to_dict(self) -> dict[str, object]: ...


_R = TypeVar("_R", bound=_RecordValue)


@dataclass(frozen=True, slots=True)
class _BoundRecordAppend(Generic[_R]):
    acl: WindowsPrivateDirectoryAcl
    lock_handle: BinaryIO
    raw: bytes | None
    initialized: bool
    records: tuple[_R, ...]


class _WindowsRecords(Generic[_R]):
    _name: str
    _label: str
    _scope_pattern: re.Pattern[str] | None
    _failure: Callable[[str], RuntimeError]
    _max_bytes: Callable[[], int]
    _max_events: Callable[[], int]
    _append_error: str
    _root_error: str

    def __init__(self, path: Path, *, scope_id: str) -> None:
        if (
            not isinstance(path, Path)
            or not path.is_absolute()
            or path.name != self._name
        ):
            raise ValueError(f"{self._label} path is invalid")
        if self._scope_pattern is None:
            invalid = not isinstance(scope_id, str) or not 0 < len(scope_id) <= 128
        else:
            invalid = (
                not isinstance(scope_id, str)
                or len(scope_id) > 128
                or self._scope_pattern.fullmatch(scope_id) is None
            )
        if invalid:
            raise ValueError(f"{self._label} scope is invalid")
        self._path = path
        self._scope_id = scope_id
        failure = self._failure
        self._file_io = WindowsJournalFileIO(
            name=self._name,
            max_bytes=self._max_bytes(),
            lock_error=lambda: failure("lock_corrupt"),
            change_error=lambda: failure("changed"),
            stream_error=lambda: failure("stream_invalid"),
            lock_write_error=f"{self._label} lock write failed",
            lock_commit_error=f"{self._label} lock commit failed",
            append_error=self._append_error,
        )

    def _read_records(self, *, directory_fd: int) -> tuple[_R, ...]:
        self._require_root(directory_fd)
        with self._file_io.read_snapshot(
            directory_fd,
            assert_visible_root=lambda: self._assert_visible_root(directory_fd),
            missing_lock_error=lambda: self._failure("lock_missing"),
            orphan_lock_error=lambda: self._failure("orphan_lock"),
        ) as raw:
            return () if raw is None else self._decode(raw)

    def _prepare_lock(self, directory_fd: int, acl: WindowsPrivateDirectoryAcl) -> None:
        self._file_io.prepare_history_lock(
            directory_fd, acl, missing_lock_error=lambda: self._failure("lock_missing")
        )

    def _decode(self, raw: bytes) -> tuple[_R, ...]:
        if not raw or len(raw) > self._max_bytes() or (not raw.endswith(b"\n")):
            raise self._failure("corrupt")
        try:
            events = self._decode_records(raw)
            if raw != b"".join(
                (canonical_json_bytes(event.to_dict()) + b"\n" for event in events)
            ):
                raise ValueError(f"{self._label} bytes changed")
            return events
        except (UnicodeError, ValueError) as exc:
            raise self._failure("corrupt") from exc

    def _decode_records(self, raw: bytes) -> tuple[_R, ...]:
        raise NotImplementedError

    def _assert_visible_root(self, directory_fd: int) -> None:
        self._file_io.assert_visible_parent(
            directory_fd,
            self._path.parent,
            changed_error=lambda: self._failure("state_root_changed"),
        )

    @classmethod
    def _require_root(cls, directory_fd: int) -> None:
        if os.name != "nt" or type(directory_fd) is not int or directory_fd < 0:
            raise OSError(cls._root_error)

    def _bind_record_append(
        self, directory_fd: int, custody: ExitStack
    ) -> _BoundRecordAppend[_R]:
        acl, lock_handle, raw, initialized = self._file_io.bind_append_snapshot(
            directory_fd,
            custody=custody,
            assert_visible_root=lambda: self._assert_visible_root(directory_fd),
            prepare_lock=lambda root, acl: self._prepare_lock(root, acl),
        )
        records = () if raw is None else self._decode(raw)
        return _BoundRecordAppend(acl, lock_handle, raw, initialized, records)

    def _append_bound_record(
        self, directory_fd: int, bound: _BoundRecordAppend[_R], record: _R
    ) -> None:
        line = canonical_json_bytes(record.to_dict()) + b"\n"
        if len(bound.raw or b"") + len(line) > self._max_bytes():
            raise self._failure("capacity")
        if not bound.initialized:
            self._file_io.mark_initialized(bound.lock_handle)
        self._file_io.append(directory_fd, bound.acl, expected=bound.raw, line=line)
        self._assert_visible_root(directory_fd)


_D = TypeVar("_D", bound=_OptInDecisionMethods)
_P = TypeVar("_P", bound=_OptInValue)
_T = TypeVar("_T", bound=_ReceiptRecordMethods)


class WindowsOptInRecords(_WindowsRecords[_D], Generic[_D, _P]):
    _name = "worker-opt-in.jsonl"
    _label = "Windows Worker opt-in"
    _scope_pattern = _OPAQUE
    _max_bytes = staticmethod(lambda: _MAX_SEGMENT_BYTES)
    _max_events = staticmethod(lambda: _MAX_EVENTS)
    _append_error = "Windows Worker opt-in append made no progress"
    _root_error = "Windows Worker opt-in requires a pinned Product root"

    _record_type: type[_D]
    _record_codec: JournalRecordCodec[_D]
    _decode_error: type[RuntimeError]
    _opt_in_type: type[_P]
    _latest = staticmethod(latest_opt_in_decision)

    def _decode_records(self, raw: bytes) -> tuple[_D, ...]:
        return decode_opt_in_history(
            raw,
            path=self._path,
            scope_id=self._scope_id,
            record_codec=self._record_codec,
            error_type=self._decode_error,
            max_events=self._max_events(),
            max_segment_bytes=self._max_bytes(),
        )

    @property
    def path(self) -> Path:
        return self._path

    @staticmethod
    def _require_plugin_id(plugin_id: str) -> None:
        require_opt_in_plugin_id(
            plugin_id, message="Windows Worker opt-in Plugin id is invalid"
        )

    def change(
        self,
        *,
        directory_fd: int,
        plugin_id: str,
        operation_id: str,
        expected_generation: int,
        action: Literal["allow", "revoke"],
        opt_in: _P | None,
    ) -> _D:
        self._require_plugin_id(plugin_id)
        mutation = _OptInMutation(
            plugin_id, operation_id, expected_generation, action, opt_in
        )
        if not mutation.is_valid(lambda: self._opt_in_type):
            raise ValueError("Windows Worker opt-in command is invalid")
        self._require_root(directory_fd)
        with ExitStack() as custody:
            bound = self._bind_record_append(directory_fd, custody)
            events = bound.records

            replay = mutation.replay(events, failure=self._failure)
            if replay is not None:
                self._assert_visible_root(directory_fd)
                return replay
            previous = self._latest(events, plugin_id)
            decision = mutation.next_decision(
                previous,
                record_type=self._record_type,
                journal_revision=len(events) + 1,
                scope_id=self._scope_id,
                failure=self._failure,
                maximum_records=self._max_events,
            )
            self._append_bound_record(directory_fd, bound, decision)
            return decision

    def current(self, plugin_id: str, *, directory_fd: int) -> _D | None:
        self._require_plugin_id(plugin_id)
        events = self.history_read_only(directory_fd=directory_fd)
        return self._latest(events, plugin_id)

    def history_read_only(self, *, directory_fd: int) -> tuple[_D, ...]:
        return self._read_records(directory_fd=directory_fd)


class WindowsReceiptRecords(_WindowsRecords[_T], Generic[_T]):
    _name = WORKER_RECEIPT_JOURNAL_NAME
    _label = "Windows Worker receipt"
    _scope_pattern = None
    _max_bytes = staticmethod(lambda: _MAX_RECEIPT_SEGMENT_BYTES)
    _max_events = staticmethod(lambda: _MAX_RECEIPTS)
    _append_error = "Windows Worker receipt append made no progress"
    _root_error = "Windows Worker receipt requires a pinned Product root"

    _record_type: type[_T]
    _record_codec: JournalRecordCodec[_T]
    _decode_error: type[RuntimeError]

    def _decode_records(self, raw: bytes) -> tuple[_T, ...]:
        return decode_receipt_history(
            raw,
            path=self._path,
            scope_id=self._scope_id,
            load_policy=_RECEIPT_LOAD_POLICY,
            record_codec=self._record_codec,
            error_type=self._decode_error,
            max_receipts=self._max_events(),
            max_segment_bytes=self._max_bytes(),
        )

    def issue(
        self,
        *,
        directory_fd: int,
        policy: ProductWorkerActivationPolicyV1,
        opt_in_decision_digest: str,
    ) -> ProductWorkerActivationReceiptV1:
        if (
            not isinstance(policy, ProductWorkerActivationPolicyV1)
            or type(opt_in_decision_digest) is not str
            or len(opt_in_decision_digest) != 64
            or any((char not in "0123456789abcdef" for char in opt_in_decision_digest))
        ):
            raise ValueError("Windows Worker receipt issue input is invalid")
        self._require_root(directory_fd)
        with ExitStack() as custody:
            bound = self._bind_record_append(directory_fd, custody)
            records = bound.records
            latest = latest_receipt_record(records, policy)
            if latest is not None and receipt_matches_issuance(
                latest, policy, opt_in_decision_digest
            ):
                self._assert_visible_root(directory_fd)
                return latest.receipt
            if len(records) >= self._max_events():
                raise self._failure("capacity")
            receipt = new_activation_receipt(policy, len(records) + 1)
            record = self._record_type.create(
                journal_revision=len(records) + 1,
                scope_id=self._scope_id,
                opt_in_decision_digest=opt_in_decision_digest,
                receipt=receipt,
            )
            self._append_bound_record(directory_fd, bound, record)
            return receipt

    def records(self, *, directory_fd: int) -> tuple[_T, ...]:
        return self._read_records(directory_fd=directory_fd)


class WindowsNativeApprovalRecords(_WindowsRecords[_N], Generic[_A, _N]):
    _name = NATIVE_APPROVAL_JOURNAL_NAME
    _label = "Windows Worker native approval"
    _scope_pattern = _OPAQUE
    _max_bytes = staticmethod(lambda: NATIVE_APPROVAL_MAX_BYTES)
    _max_events = staticmethod(lambda: NATIVE_APPROVAL_MAX_EVENTS)
    _append_error = "Windows Worker native approval append stalled"
    _root_error = "Windows Worker approval requires a pinned Product root"

    _approval_type: type[_A]
    _create_decision: _NativeFactory[_A, _N]
    _codec: Callable[[], JournalRecordCodec[_N]]
    _decode_max_events: Callable[[], int]

    def _decode_records(self, raw: bytes) -> tuple[_N, ...]:
        return decode_native_approval_history(
            raw,
            path=self._path,
            scope_id=self._scope_id,
            codec=self._codec,
            max_events=self._decode_max_events,
            failure=self._failure,
        )

    @property
    def path(self) -> Path:
        return self._path

    def current(self, *, directory_fd: int) -> _N | None:
        events = self.history_read_only(directory_fd=directory_fd)
        return events[-1] if events else None

    def history_read_only(self, *, directory_fd: int) -> tuple[_N, ...]:
        """Replay the exact approval history with its original read-only custody."""
        return self._read_records(directory_fd=directory_fd)

    def change(
        self,
        *,
        directory_fd: int,
        operation_id: str,
        expected_generation: int,
        action: Literal["approve", "revoke"],
        approval: _A | None,
    ) -> _N:
        _require_native_approval_command(
            operation_id, expected_generation, action, approval, self._approval_type,
            invalid="Windows Worker native approval command is invalid",
        )
        self._require_root(directory_fd)
        with ExitStack() as custody:
            bound = self._bind_record_append(directory_fd, custody)
            events = bound.records
            decision, replay = _next_native_approval_decision(
                events,
                operation_id=operation_id,
                expected_generation=expected_generation,
                action=action,
                approval=approval,
                scope_id=self._scope_id,
                max_events=self._max_events,
                create_decision=self._create_decision,
                failure=self._failure,
            )
            if replay:
                self._assert_visible_root(directory_fd)
                return decision
            self._append_bound_record(directory_fd, bound, decision)
            return decision


class CodingWindowsWorkerOptInJournal(
    WindowsOptInRecords[CodingWorkerOptInDecisionV1, CodingWorkerOptInV1]
):
    """Strict append-only decisions under one Product-pinned Windows root."""

    _failure = staticmethod(
        lambda code: CodingWorkerOptInJournalError("coding_worker_opt_in_" + code)
    )
    _decode_error = CodingWorkerOptInJournalError
    _record_codec = _CODING_OPT_IN_CODEC
    _record_type = CodingWorkerOptInDecisionV1
    _opt_in_type = CodingWorkerOptInV1


_restore_identity(
    CodingWindowsWorkerOptInJournal, __name__, "loushang.coding.package_product_worker_windows_opt_in_journal", set(),
)


class CodingWindowsWorkerReceiptJournal(
    WindowsReceiptRecords[CodingWorkerReceiptRecordV1]
):
    """Keep one Product scope's issued receipts under a pinned Windows root."""

    _failure = staticmethod(
        lambda code: CodingWorkerReceiptError("coding_worker_receipt_" + code)
    )
    _decode_error = CodingWorkerReceiptError
    _record_codec = _CODING_RECEIPT_CODEC
    _record_type = CodingWorkerReceiptRecordV1


_restore_identity(
    CodingWindowsWorkerReceiptJournal, __name__, "loushang.coding.package_product_worker_windows_receipt_journal", set(),
)
