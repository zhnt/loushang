"""Optional JSONL Goal store using the existing Journal and retained root lease."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Awaitable, Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from os import stat_result
from pathlib import Path
from typing import Literal, TypeVar

from loushang.foundation.platform_paths import resolve_platform_home
from loushang.harness.artifacts import SessionBlobStore, resolve_session_blob_data_root
from loushang.harness.journal import (
    FunctionalJournalHeaderCodec,
    FunctionalJournalRecordCodec,
    JournalDurabilityProfile,
    JournalLoadPolicy,
    JsonlJournal,
    decode_jsonl,
)
from loushang.harness.journal.owned import (
    DirectoryWriterLease,
    RootedFileIO,
    borrow_root_io,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.transcript.jsonl_file import _read_stable_regular_file
from loushang.harness.transcript.session_catalog import (
    session_file_authority_fingerprint,
)
from loushang.harness.transcript.source_reader import TranscriptSourceReader
from loushang.harnesswork.cancellation_projection import project_work_cancellations
from loushang.harnesswork.event_log import (
    EventLogEntry,
    JsonlEventLogBackend,
    decode_detached_work_events,
)
from loushang.harnesswork.goal import GoalError, GoalHeader, GoalRecord
from loushang.harnesswork.goal.contracts import (
    GOAL_LOCK_DIRECTORY,
    GOAL_WRITER_HASH_DOMAIN,
    GoalBasis,
    GoalFacts,
)
from loushang.harnesswork.goal.records import (
    GoalHistory,
    GoalState,
    decode_header,
    decode_record,
    encode_header,
    encode_record,
    replay,
)
from loushang.harnesswork.goal.tasks import TASK_POLICY
from loushang.harnesswork.integrations.transcript import (
    WorkTranscriptResolution,
    WorkTranscriptSource,
    project_work_transcript,
    resolve_work_transcript,
)
from loushang.harnesswork.recording import (
    WorkRecording,
    _RecordingObserver,
    project_work_recording,
)
from loushang.harnesswork.run_projection import project_work_runs
from loushang.harnesswork.types import WorkRun

_GOAL_JOURNAL_NAME = re.compile(r"[0-9a-f]{64}\.goal(?:\.work)?\.jsonl")
_MISSING_GOAL_JOURNAL = "unknown Goal: Session has no Goal journal"
_GOAL_STORE_OWNER_ID = "coding-goal"


def is_goal_journal_filename(name: str) -> bool:
    return _GOAL_JOURNAL_NAME.fullmatch(name) is not None


def goal_journal_path(session_dir: Path, session_id: str) -> Path:
    return session_dir / f"{sha256(session_id.encode()).hexdigest()}.goal.jsonl"


def goal_work_log_path(journal_path: Path) -> Path:
    return journal_path.with_suffix(".work.jsonl")


class _GoalWriter(DirectoryWriterLease):
    # Physical exclusion never varies by Product identity or Goal id.
    _lock_directory = GOAL_LOCK_DIRECTORY
    _hash_domain = GOAL_WRITER_HASH_DOMAIN


_HEADER_CODEC = FunctionalJournalHeaderCodec(encode_header, decode_header)
_RECORD_CODEC = FunctionalJournalRecordCodec(encode_record, decode_record)


class JsonlGoalRecordStore:
    """Retain this owner before open; close even an unsuccessful admission."""

    def __init__(
        self, path: Path, header: GoalHeader, *, owner_id: str, read_only: bool = False
    ):
        self.header = header
        self.path = path
        self._owner_id = owner_id
        self._read_only = read_only
        self._lease = _GoalWriter(
            path.parent, owner_id, header.scope_id, create_lock=not read_only
        )
        self._io: RootedFileIO | None = None

    def open(self, *, create: bool = False) -> None:
        if self._read_only or not create:
            try:
                self.path.lstat()
            except FileNotFoundError:
                raise GoalError(_MISSING_GOAL_JOURNAL) from None
        self._lease.acquire()
        self._io = borrow_root_io(
            self._lease,
            root=self.path.parent,
            owner_id=self._owner_id,
            authority_id=self.header.scope_id,
        )
        with self._journal() as journal:
            try:
                assert journal.bound_file is not None
                journal.bound_file.stat()
            except FileNotFoundError:
                if not create or self._read_only:
                    raise GoalError("unknown Goal journal") from None
                journal.rewrite((), header=self.header)
            loaded = journal.load()
            if loaded.header is None:
                raise GoalError("missing Goal header")
            self._check_header(loaded.header)

    @contextmanager
    def _journal(self) -> Iterator[JsonlJournal[GoalHeader, GoalRecord]]:
        self._lease.check_binding(
            owner_id=self._owner_id, authority_id=self.header.scope_id
        )
        if self._io is None:
            raise GoalError("Goal store not open")
        with self._io.bind(self.path) as bound:
            yield JsonlJournal(
                self.path,
                bound_file=bound,
                record_codec=_RECORD_CODEC,
                header_codec=_HEADER_CODEC,
                durability=JournalDurabilityProfile(
                    locking=False, flush=True, fsync=True
                ),
                load_policy=JournalLoadPolicy(header="required", partial_tail="raise"),
            )

    def _check_header(self, actual: GoalHeader) -> None:
        if (actual.scope_id, actual.session_id) != (
            self.header.scope_id,
            self.header.session_id,
        ):
            raise GoalError("Goal scope/Session mismatch")
        if not self._read_only and actual != self.header:
            raise GoalError("unsupported bound Goal policy")

    def load(self) -> tuple[GoalHeader, tuple[GoalRecord, ...]]:
        with self._journal() as journal:
            value = journal.load()
            if value.header is None:
                raise GoalError("missing Goal header")
            self._check_header(value.header)
            return value.header, value.records

    def inspect_goal(
        self, goal_id: str, data_root: Path, *,
        reject: Callable[[GoalHeader, GoalState], _GoalSourceViewT | None],
        project: Callable[
            [GoalHistory, GoalBasis, GoalFacts, JsonlEventLogBackend, SessionBlobStore],
            _GoalSourceViewT,
        ],
    ) -> _GoalSourceViewT:
        """Hold the original journal through admission, Work replay and projection."""
        if not self._read_only:
            raise GoalError("cold Goal inspection requires read-only authority")
        with _read_cold_goal_history(self) as history:
            assert history is not None
            header = history.header
            state = history.goal(goal_id)
            rejected = reject(header, state)
            if rejected is not None:
                return rejected
            log, _, runs, unresolved = _read_goal_work_log(
                goal_work_log_path(self.path), history, header.session_id,
            )
            blobs = SessionBlobStore(data_root.resolve(), header.session_id, read_only=True)
            basis = GoalBasis(header, state, history.sequence)
            facts = GoalFacts(history.batches, runs, unresolved=unresolved)
            return project(history, basis, facts, log, blobs)

    def decode_detached(self, raw: str) -> GoalHistory:
        """Replay an authorized stable read without acquiring a Writer lease."""
        if not self._read_only:
            raise GoalError("detached Goal reads require read-only authority")
        snapshot = decode_jsonl(
            raw, target=self.path, record_codec=_RECORD_CODEC, header_codec=_HEADER_CODEC,
            load_policy=JournalLoadPolicy(header="required", collect_duplicate_keys=True),
        )
        snapshot.require_unique_keys("duplicate Goal journal fields")
        if snapshot.header is None:
            raise GoalError("missing Goal header")
        self._check_header(snapshot.header)
        return replay(snapshot.header, snapshot.records)

    def append(self, expected_sequence: int, record: GoalRecord) -> int:
        if self._read_only:
            raise GoalError("Goal store is read only")
        with self._journal() as journal:
            current = journal.load()
            if current.header != self.header or expected_sequence != len(
                current.records
            ):
                raise GoalError("Goal store sequence or binding changed")
            if (
                record.sequence != expected_sequence + 1
                or record.scope_id != self.header.scope_id
            ):
                raise GoalError("Goal append sequence mismatch")
            journal.append(record)
        return record.sequence

    def close(self) -> None:
        if self._io is not None:
            self._io.cleanup()
        self._lease.close()


def open_goal_transcript_reader(session_file: Path, session_id: str) -> TranscriptSourceReader:
    return TranscriptSourceReader(
        session_file=session_file, conversation_id=session_id,
        store_state_root=resolve_platform_home() / "state/session-stores",
    )


class GoalJournal(JsonlGoalRecordStore):
    """Retain this owner before open; close even an unsuccessful admission."""

    def __init__(
        self, session_dir: Path, header: GoalHeader, *, read_only: bool = False,
    ):
        super().__init__(
            goal_journal_path(session_dir, header.session_id), header,
            owner_id=_GOAL_STORE_OWNER_ID, read_only=read_only,
        )


@dataclass(frozen=True)
class GoalWorkSourceView:
    """One historical batch's source observation, never Goal acceptance."""

    batch_id: str
    operation_id: str
    status: Literal[
        "not_submitted", "unresolved", "not_declared", "complete", "incomplete"
    ]
    recording: WorkRecording | None = None
    resolution: WorkTranscriptResolution | None = None


class GoalWorkSourceCleanupError(GoalError):
    """Retain the owned Goal journal when its close needs an explicit retry.

    Call owner.close() again on this same object. The injected Transcript reader
    is still caller-owned; read_error preserves a failure or cancellation which
    preceded cleanup_error, and is None if the read itself succeeded.
    """

    def __init__(
        self,
        owner: GoalJournal,
        read_error: BaseException | None,
        cleanup_error: BaseException,
    ):
        super().__init__("Goal source journal cleanup pending")
        self.owner = owner
        self.read_error = read_error
        self.cleanup_error = cleanup_error


for _legacy_goal_member, _legacy_goal_module in (
    (GoalWorkSourceView, "loushang.coding.adapters._goal_work_sources"),
    (GoalWorkSourceCleanupError, "loushang.coding.adapters._goal_work_sources"),
):
    _restore_identity(_legacy_goal_member, __name__, _legacy_goal_module, set())


_GoalSourceViewT = TypeVar("_GoalSourceViewT")
_GoalSourceStoreT = TypeVar("_GoalSourceStoreT", bound=JsonlGoalRecordStore)
_GoalRecoveryT = TypeVar("_GoalRecoveryT")


def _cold_goal_store(
    *,
    data_root: Path,
    session_id: str,
    policy_id: str,
    new_read_only_store: Callable[[Path, GoalHeader], _GoalSourceStoreT],
    session_directory: Path | None = None,
) -> tuple[Path, _GoalSourceStoreT]:
    header = GoalHeader(session_id, session_id, policy_id)
    directory = data_root.resolve() / "sessions" if session_directory is None else session_directory
    return directory, new_read_only_store(directory, header)


def inspect_cold_goal(
    *,
    data_root: Path,
    session_id: str,
    goal_id: str,
    policy_id: str,
    new_read_only_store: Callable[[Path, GoalHeader], JsonlGoalRecordStore],
    reject: Callable[[GoalHeader, GoalHeader, GoalState], _GoalSourceViewT | None],
    project: Callable[
        [Path, GoalHistory, GoalBasis, GoalFacts, JsonlEventLogBackend, SessionBlobStore],
        _GoalSourceViewT,
    ],
    session_directory: Path | None = None,
) -> _GoalSourceViewT:
    """Read from the original Goal and Work paths under one read-only owner."""
    directory, store = _cold_goal_store(
        data_root=data_root, session_id=session_id, policy_id=policy_id,
        new_read_only_store=new_read_only_store, session_directory=session_directory,
    )
    return store.inspect_goal(
        goal_id, data_root,
        reject=lambda actual, state: reject(store.header, actual, state),
        project=lambda history, basis, facts, log, blobs: project(
            directory, history, basis, facts, log, blobs,
        ),
    )


def inspect_goal_in_session(
    *, session, goal_id: str, inspect: Callable[..., _GoalSourceViewT],
) -> _GoalSourceViewT:
    """Use the original Session's data and workspace for an independent read."""
    manager = session.session_manager
    directory = Path(manager.get_session_dir()).resolve()
    return inspect(
        workspace=Path(manager.get_cwd()), data_root=resolve_session_blob_data_root(directory),
        session_id=session.session_id, goal_id=goal_id, session_directory=directory,
    )


def _goal_work_facts(
    history: GoalHistory,
    entries: Sequence[EventLogEntry],
    session_id: str,
) -> tuple[tuple[WorkRun, ...], bool]:
    """Use the same historical association checks for business and source reads."""
    runs = tuple(project_work_runs(entries, mark_incomplete_orphaned=True))
    by_operation = {run.operation_id: run for run in runs}
    cancellations = {r.run_id: r for r in project_work_cancellations(entries)}
    unresolved = False
    for batch in history.batches:
        found = by_operation.get(batch.operation_id)
        if batch.not_submitted:
            if found is not None:
                raise GoalError("not_submitted contradicts original Work")
            continue
        if found is None:
            unresolved = True
            continue
        if found.session_id != session_id or (
            batch.run_receipt and batch.run_receipt != found.run_id
        ):
            raise GoalError("Goal/Work association mismatch")
        observation = cancellations.get(found.run_id)
        if (
            found.status == "orphaned"
            or observation is None
            or observation.status
            not in {
                "not_requested",
                "settled",
            }
        ):
            unresolved = True
    return runs, unresolved


def _read_goal_work_log(
    path: Path, history: GoalHistory, session_id: str,
) -> tuple[JsonlEventLogBackend, Sequence[EventLogEntry], tuple[WorkRun, ...], bool]:
    """Read the Work journal once and check its original Goal associations."""
    log = JsonlEventLogBackend(path)
    entries = log.query()
    runs, unresolved = _goal_work_facts(history, entries, session_id)
    return log, entries, runs, unresolved


@contextmanager
def _hold_cold_goal_source(
    store: _GoalSourceStoreT,
    cleanup_error_factory: Callable[[_GoalSourceStoreT, BaseException | None, BaseException], BaseException] | None,
) -> Iterator[None]:
    read_error: BaseException | None = None
    try:
        yield
    except BaseException as error:
        read_error = error
        raise
    finally:
        try:
            store.close()
        except BaseException as cleanup_error:
            if cleanup_error_factory is None:
                raise
            raise cleanup_error_factory(store, read_error, cleanup_error) from cleanup_error


@contextmanager
def _read_cold_goal_history(
    store: _GoalSourceStoreT,
    *,
    missing_ok: bool = False,
    supported_headers: Callable[[], Sequence[GoalHeader]] | None = None,
    cleanup_error_factory: Callable[
        [_GoalSourceStoreT, BaseException | None, BaseException], BaseException
    ] | None = None,
) -> Iterator[GoalHistory | None]:
    """Replay the admitted journal and hold it through the caller's projection."""
    with _hold_cold_goal_source(store, cleanup_error_factory):
        try:
            store.open()
        except GoalError as error:
            if not missing_ok or str(error) != _MISSING_GOAL_JOURNAL:
                raise
        else:
            header, records = store.load()
            if supported_headers is not None and header not in supported_headers():
                raise GoalError("unsupported Goal source policy")
            yield replay(header, records)
            return
        yield None


def read_session_goal_history(
    *, session_id: str, session_directory: Path, policy_id: str,
    new_read_only_store: Callable[[Path, GoalHeader], JsonlGoalRecordStore],
    missing_ok: bool = False,
) -> GoalHistory | None:
    """Borrow only a read lease on the original Session's Goal journal."""
    header = GoalHeader(session_id, session_id, policy_id)
    store = new_read_only_store(session_directory, header)
    with _read_cold_goal_history(store, missing_ok=missing_ok) as history:
        return history


def read_task_history(session, *, missing_ok: bool = False) -> GoalHistory | None:
    """Read an interactive task from its original Session's Goal journal."""
    return read_session_goal_history(
        session_id=session.session_id,
        session_directory=Path(session.session_manager.get_session_dir()),
        policy_id=TASK_POLICY,
        new_read_only_store=partial(GoalJournal, read_only=True),
        missing_ok=missing_ok,
    )


@dataclass(frozen=True, slots=True)
class DetachedGoalWorkFacts:
    goal: GoalState
    batch_count: int
    run_counts: Counter[str]
    execution_unresolved: bool


def _recovery_fingerprint(path: Path) -> str | None:
    try:
        return session_file_authority_fingerprint(path)
    except FileNotFoundError:
        return None


def _read_recovery_journal(path: Path, stamp: str, *, max_bytes: int) -> str:
    return _read_stable_regular_file(
        path, max_bytes=max_bytes, expected_source_fingerprint=stamp,
    ).decode()


def _recovery_sources_current(
    directory: Path, root: stat_result, *inputs: tuple[Path, str | None],
) -> bool:
    try:
        current = directory.lstat()
        return (
            (root.st_dev, root.st_ino) == (current.st_dev, current.st_ino)
            and all(_recovery_fingerprint(path) == stamp for path, stamp in inputs)
        )
    except OSError:
        return False


def _project_recovered_goal_work(
    history: GoalHistory, session_id: str, entries: Sequence[EventLogEntry],
) -> DetachedGoalWorkFacts:
    if any(entry.session_id != session_id for entry in entries):
        raise GoalError("Work belongs to a different Session")
    runs, unresolved = _goal_work_facts(history, entries, session_id)
    attempted = {batch.operation_id for batch in history.batches if not batch.not_submitted}
    matched = tuple(run for run in runs if run.operation_id in attempted)
    recordings = _RecordingObserver(entries)
    for run in matched:
        if recordings.get(run.run_id) is None:
            raise GoalError("missing associated Work recording")
    goal, = history.goals.values()
    return DetachedGoalWorkFacts(
        goal=goal,
        batch_count=len(history.batches),
        run_counts=Counter(run.status for run in matched),
        execution_unresolved=unresolved or any(
            command.outcome == "pending" for command in history.commands.values()
        ),
    )


def observe_detached_goal_work(
    directory: Path,
    session_id: str,
    *,
    owner_id: str,
    max_bytes: int,
    project: Callable[[DetachedGoalWorkFacts], _GoalRecoveryT],
) -> _GoalRecoveryT | Literal[
    "source_changed", "goal_journal_invalid", "unsupported_goal", "no_goal",
    "ambiguous_goal", "work_log_invalid",
]:
    """Observe the original interactive Goal and associated Work without opening a Writer."""
    try:
        if not directory.is_absolute() or directory.resolve(strict=True) != directory or not directory.is_dir():
            return "source_changed"
        root = directory.stat()
    except (OSError, RuntimeError):
        return "source_changed"

    path = goal_journal_path(directory, session_id)
    try:
        stamp = _recovery_fingerprint(path)
        header = GoalHeader(session_id, session_id, TASK_POLICY)
        history = None
        if stamp is not None:
            journal = JsonlGoalRecordStore(path, header, owner_id=owner_id, read_only=True)
            history = journal.decode_detached(_read_recovery_journal(path, stamp, max_bytes=max_bytes))
    except (OSError, ValueError, RuntimeError):
        return "goal_journal_invalid"

    if not _recovery_sources_current(directory, root, (path, stamp)):
        return "source_changed"
    if history is not None and history.header != header:
        return "unsupported_goal"
    if history is None or not history.goals:
        return "no_goal"
    if len(history.goals) != 1:
        return "ambiguous_goal"

    work_path = goal_work_log_path(path)
    try:
        work_stamp = _recovery_fingerprint(work_path)
        entries = () if work_stamp is None else decode_detached_work_events(
            _read_recovery_journal(work_path, work_stamp, max_bytes=max_bytes), work_path,
        )
        result = project(_project_recovered_goal_work(history, session_id, entries))
    except (OSError, ValueError, RuntimeError):
        return "work_log_invalid"
    if not _recovery_sources_current(directory, root, (path, stamp), (work_path, work_stamp)):
        return "source_changed"
    return result


def bind_goal_work_source_reader(
    *,
    policy_id: str,
    supported_policy_ids: Callable[[], Sequence[str]],
    selection_decoder: Callable[[], Callable[..., object]],
    binding_namespace: str,
) -> Callable[..., Awaitable[tuple[GoalWorkSourceView, ...]]]:
    """Bind a Product's historical policy and delegated evidence to the original reader."""
    async def read_goal_work_sources(
        *,
        data_root: Path,
        session_id: str,
        goal_id: str,
        reader: TranscriptSourceReader,
    ) -> tuple[GoalWorkSourceView, ...]:
        """Cold-read original sources after stopping all writers.

        The caller owns the authorized reader and must await its aclose(), retaining
        it and its dependencies for retry if cleanup fails. This entry does not
        create or close the reader and never starts a Session or executor.
        GoalWorkSourceCleanupError retains the journal if closing that owner fails.
        Retry its owner.close() before reopening.
        """
        return await _read_cold_goal_work_sources(
            data_root=data_root, session_id=session_id, goal_id=goal_id, reader=reader,
            policy_id=policy_id, supported_policy_ids=supported_policy_ids,
            selection_decoder=selection_decoder, binding_namespace=binding_namespace,
        )

    return read_goal_work_sources


async def _read_cold_goal_work_sources(
    *,
    data_root: Path,
    policy_id: str,
    session_id: str,
    goal_id: str,
    reader: TranscriptSourceReader,
    supported_policy_ids: Callable[[], Sequence[str]],
    selection_decoder: Callable[[], Callable[..., object]],
    binding_namespace: str,
) -> tuple[GoalWorkSourceView, ...]:
    """Read historical sources and settle this store, borrowing the reader."""
    if reader.conversation_id != session_id:
        raise GoalError("Goal source reader conversation mismatch")
    directory, store = _cold_goal_store(
        data_root=data_root, session_id=session_id, policy_id=policy_id,
        new_read_only_store=lambda directory, header: GoalJournal(directory, header, read_only=True),
        session_directory=data_root.resolve() / "sessions",
    )

    def supported_headers() -> tuple[GoalHeader, ...]:
        return tuple(GoalHeader(session_id, session_id, policy) for policy in supported_policy_ids())

    with _read_cold_goal_history(
        store, supported_headers=supported_headers, cleanup_error_factory=GoalWorkSourceCleanupError,
    ) as history:
        assert history is not None
        history.goal(goal_id)
        _, entries, runs, _ = _read_goal_work_log(
            goal_work_log_path(goal_journal_path(directory, session_id)), history, session_id,
        )
        by_operation = {run.operation_id: run for run in runs}
        views = []
        for batch in history.batches:
            if batch.goal_id != goal_id:
                continue
            identity = (batch.id, batch.operation_id)
            if batch.not_submitted:
                views.append(GoalWorkSourceView(*identity, "not_submitted"))
                continue
            run = by_operation.get(batch.operation_id)
            if run is None:
                views.append(GoalWorkSourceView(*identity, "unresolved"))
                continue
            recording = project_work_recording(entries, run.run_id)
            if recording is None:
                raise GoalError("Goal Work recording disappeared")
            decode_selection = selection_decoder()

            selected = decode_selection(
                batch, run, [e for e in entries if e.operation_id == batch.operation_id]
            )
            handoffs = project_work_transcript(recording, entries)
            if selected is not None and handoffs is not None:
                raise GoalError(
                    "delegated child cannot declare a parent Transcript source"
                )
            if handoffs is None:
                views.append(GoalWorkSourceView(*identity, "not_declared", recording))
                continue
            if handoffs.binding_id != f"{binding_namespace}:{session_id}":
                raise GoalError("Goal source binding mismatch")
            source = await WorkTranscriptSource.bind(
                reader,
                binding_id=handoffs.binding_id,
                retained_until=handoffs.retained_until,
            )
            resolved = await resolve_work_transcript(recording, entries, source=source)
            views.append(
                GoalWorkSourceView(
                    *identity,
                    "complete" if resolved.handoffs.complete else "incomplete",
                    recording,
                    resolved,
                )
            )
        return tuple(views)
