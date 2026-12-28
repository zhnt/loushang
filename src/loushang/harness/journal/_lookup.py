"""Rebuildable lookup tables for locked lifecycle journals.

The caller holds the journal's existing exclusive lock across lookup, append
and checkpoint. The journal commits first. A crash, old writer or replacement
invalidates the index, never the journal. No index files enter Package roots.
"""

from __future__ import annotations

import io
import json
import os
import sqlite3
import stat
import struct
import sys
import tempfile
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
from typing import BinaryIO, TypeVar, cast

from loushang.foundation.json import _unique_json_object_hook
from loushang.foundation.platform_paths import resolve_platform_paths
from loushang.harness.journal.codec import JournalRecordCodec
from loushang.harness.journal.jsonl import _sync_parent_directory
from loushang.harness.journal.types import DURABLE_LOCKED_JOURNAL


def decode_index_record(raw: str) -> dict[str, object]:
    """Only accept a single object with unique fields from a lookup row."""
    value = json.loads(
        raw,
        object_pairs_hook=_unique_json_object_hook(
            lambda: "Duplicate field in a journal lookup row"
        ),
    )
    if not isinstance(value, dict):
        raise ValueError("Expected an object in a journal lookup row")
    return value


def _file_identity(st: os.stat_result) -> tuple[int, ...]:
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def _identity(path: Path) -> tuple[int, ...]:
    try:
        st = path.stat()
    except FileNotFoundError:
        return ()
    return _file_identity(st)


def _same_primary_and_paths(previous: list[list[object]], current: list[list[object]]) -> bool:
    return (
        previous[0] == current[0]
        and [item[0] for item in previous] == [item[0] for item in current]
    )


# Only append sites inside their original journal lock may contribute a step.
# A missing step (old writer, recovery, nested command, or repair) invalidates
# the optimization. This scope neither acquires a lock nor grants authority.
_appends: ContextVar[JournalAppends | None] = ContextVar(
    "journal_appends", default=None
)


class JournalAppends:
    def __init__(self) -> None:
        self.changes: dict[Path, tuple[tuple[int, ...], tuple[int, ...]]] = {}
        self.counts: dict[Path, int] = {}
        self.valid = True

    @contextmanager
    def observe(self) -> Iterator[None]:
        token = _appends.set(self)
        try:
            yield
        finally:
            _appends.reset(token)


@contextmanager
def observe_append(path: Path) -> Iterator[None]:
    batch = _appends.get()
    if batch is None or not batch.valid:
        yield
        return
    try:
        before = _identity(path)
    except OSError:
        batch.valid = False
        yield
        return
    yield
    try:
        after = _identity(path)
    except OSError:
        batch.valid = False
        return
    first, previous = batch.changes.get(path, (before, before))
    if (
        previous != before
        or not after
        or (before and (after[:2] != before[:2] or after[2] <= before[2]))
    ):
        batch.valid = False
        return
    batch.changes[path] = first, after
    batch.counts[path] = batch.counts.get(path, 0) + 1


_SPAN = struct.Struct(">QQ32s")


def _span(start: int, data: bytes) -> bytes:
    return _SPAN.pack(start, len(data), sha256(data).digest())


def _read_span(stream: BinaryIO, payload: bytes) -> str:
    start, size, digest = _SPAN.unpack(payload)
    stream.seek(start)
    data = stream.read(size)
    if len(data) != size or sha256(data).digest() != digest:
        raise ValueError("Journal record changed during indexed read")
    return data.decode("utf-8")


def read_captured_record(path: Path, payload: bytes | str) -> str:
    """For speculative reads only. Recheck the locked index before use."""
    if isinstance(payload, str):
        return payload
    with path.open("rb") as stream:
        return _read_span(stream, payload)


class AdmissionCheckpointChanged(RuntimeError):
    """A foreground reader may not recover or import the source journal."""

    def __init__(self) -> None:
        super().__init__(
            "Plugin state changed during session startup. Retry or run "
            "loushang --session-maintenance prepare --workspace ."
        )


@dataclass(slots=True)
class _AdmissionScope:
    interactive: bool
    paths: set[Path]
    guard_missing: set[Path] = field(default_factory=set)
    verified: dict[tuple[Path, type, bool], tuple[tuple[int, ...], tuple[object, ...]]] = field(
        default_factory=dict
    )


_scope: ContextVar[_AdmissionScope | None] = ContextVar("admission_scope", default=None)


def interactive_session_start() -> bool:
    """Only the initial no-argument CLI launch and direct resume use scoped admission."""
    scope = _scope.get()
    return scope is not None and scope.interactive


@contextmanager
def admission_read_scope(*, interactive: bool = False) -> Iterator[None]:
    """Constrain only the paths selected by the current interactive operation."""
    scope = _AdmissionScope(interactive, set())
    token = _scope.set(scope)
    try:
        yield
    finally:
        # Also expire references inherited by tasks created during bootstrap.
        scope.interactive = False
        scope.paths.clear()
        scope.guard_missing.clear()
        scope.verified.clear()
        _scope.reset(token)


def require_prepared_journals(*paths: Path) -> None:
    scope = _scope.get()
    if scope is not None:
        scope.paths.update(paths)


def require_prepared_if_missing(path: Path) -> None:
    """Protect an observed checkpoint while allowing repair of present sources."""
    scope = _scope.get()
    if scope is None:
        raise RuntimeError("Missing admission read scope")
    scope.guard_missing.add(path.resolve())


def _guard_missing_source(path: Path) -> bool:
    scope = _scope.get()
    if scope is None or path not in scope.guard_missing:
        return False
    try:
        path.stat()
    except FileNotFoundError:
        return True
    return False


def requires_prepared_journal(path: Path) -> bool:
    scope = _scope.get()
    return scope is not None and path in scope.paths


class JournalIndexRequired(OSError):
    """A budgeted operation cannot safely rebuild a missing checkpoint."""


def _hash_page(
    stream: BinaryIO, start: int, digest: bytes, size: int, budget: int | None
) -> tuple[int, bytes] | None:
    stream.seek(start)
    position = start
    while position < size:
        line = stream.readline(min(size - position, 8 * 1024 * 1024))
        if not line.endswith(b"\n"):
            return None
        digest = sha256(digest + line).digest()
        position += len(line)
        if budget is not None and position - start >= budget:
            break
    return position, digest


_GROWTH_CHECKPOINT_BYTES = 4 * 1024 * 1024


@dataclass(slots=True)
class GrowthVerification:
    """One speculative read. No journal mutation or admission outside the lock."""

    source: BinaryIO | None = None
    binding: tuple[str, int, bytes, int] | None = None
    result: tuple[int, bytes] | None = None

    def verify(self) -> None:
        if self.source is None:
            return
        assert self.binding is not None
        _, start, digest, size = self.binding
        self.result = _hash_page(
            self.source, start, digest, size, _GROWTH_CHECKPOINT_BYTES
        )


def complete_import(
    prepare: Callable[[int, GrowthVerification], tuple[bool, int]],
    *,
    progress: GrowthVerification | None = None,
) -> int:
    """Pin the old journal under lock, then compute its hash without blocking writers."""
    if progress is None:
        progress = GrowthVerification()
    while True:
        try:
            done, revision = prepare(262144, progress)
            if done:
                return revision
            progress.verify()
        finally:
            if progress.source is not None:
                progress.source.close()
                progress.source = None


class JournalIndex:
    def __init__(
        self,
        db: sqlite3.Connection,
        target: Path,
        paths: tuple[Path, ...],
        gate: object,
    ) -> None:
        self.target = target
        self.seal = target.with_suffix(".stamp")
        self.db = db
        self.paths = paths
        gate_path = getattr(gate, "path", None)
        self.gate_path = (
            str(gate_path.resolve()) if isinstance(gate_path, Path) else None
        )
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS checkpoint "
            "(stamp TEXT, revision INTEGER, offset INTEGER, digest BLOB)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS entries (kind TEXT, key TEXT, rev INTEGER, "
            "payload TEXT NOT NULL, PRIMARY KEY(kind,key,rev)) WITHOUT ROWID"
        )
        row = db.execute(
            "SELECT stamp,revision,offset,digest FROM checkpoint WHERE rowid=1"
        ).fetchone()
        verified = (
            row is not None
            and self.seal.is_file()
            and not self.seal.is_symlink()
            and self.seal.read_bytes() == self._seal_bytes()
        )
        self._sealed_head = (row[0], row[1]) if verified and not row[2] else None
        # Only a sealed, complete primary journal may be revalidated against
        # changed secondary sources. A staged prefix always restarts instead.
        # Digest and revision belong to the same checkpoint. A growth
        # candidate uses the old digest solely to verify its entire prefix.
        self._digest: bytes | None = None
        self._page_stamp: str | None = None
        self._repair_size: int | None = None
        self.dependencies_changed = False
        self._growth: tuple[int, int, str] | None = None
        if verified:
            self._digest = row[3]
            stamp = self.source_stamp()
            if row[0] != stamp:
                verified = False
                old_gate, previous = json.loads(row[0])
                _, current = json.loads(stamp)
                old, new = previous[0][1], current[0][1]
                if (
                    old_gate == self.gate_path
                    and previous[1:] == current[1:]
                    and previous[0][0] == current[0][0]
                    and old
                    and new
                    and old[:2] == new[:2]
                    and 0 < old[2] < new[2]
                    and 0 <= row[2] <= old[2]
                ):
                    # A partial import has validated only through its offset.
                    # Verify precisely that prefix, then decode the entire
                    # remaining suffix, including bytes from the old file.
                    self._growth = row[2] or old[2], row[1], stamp
                self.dependencies_changed = (
                    not row[2]
                    and len(paths) > 1
                    and old_gate == self.gate_path
                    and _same_primary_and_paths(previous, current)
                )
        if not (verified or self.dependencies_changed or self._growth):
            self._digest = None
        self.offset = row[2] if verified else 0
        self._staged_stamp = row[0] if self.offset else None
        self.current = verified and self.offset == 0
        self.revision = row[1] if verified or self.dependencies_changed else 0

    @property
    def committed_digest(self) -> bytes | None:
        """Return the completed prefix digest for offline verification."""
        if not self.current:
            raise JournalIndexRequired("Expected a complete journal checkpoint")
        return self._digest

    def source_stamp(self) -> str:
        sources = [(str(path), _identity(path)) for path in self.paths]
        self.source_identities = tuple(identity for _, identity in sources)
        identity = sources[0][1]
        self.source_identity = identity
        self.source_size = identity[2] if identity else 0
        return json.dumps([self.gate_path, sources])

    def bind_replay_sources(self) -> str:
        """Require the next checkpoint to match the sources about to be read."""
        self._page_stamp = self.source_stamp()
        return self._page_stamp

    def follows_appends(self, batch: JournalAppends, expected_revision: int) -> bool:
        """Match both ends of each append against a complete, sealed checkpoint."""
        if not batch.valid or not self._sealed_head:
            return False
        previous, revision = self._sealed_head
        if revision != expected_revision:
            return False
        stamp = self.source_stamp()
        gate, sources = json.loads(stamp)
        for path, source in zip(self.paths, sources, strict=True):
            change = batch.changes.get(path)
            if change is not None:
                before, after = change
                if tuple(source[1]) != after:
                    return False
                source[1] = list(before)
        if json.dumps([gate, sources]) != previous:
            return False
        # checkpoint() checks again, including dependencies with other writers.
        self._page_stamp = stamp
        return True

    def matches_open_source(self, descriptor: int | None) -> bool:
        """Bind a complete index to the caller's independently admitted handle."""
        if not self.current:
            return False
        if descriptor is None:
            return not self.source_identity
        st = os.fstat(descriptor)
        return self.source_identity == (
            st.st_dev,
            st.st_ino,
            st.st_size,
            st.st_mtime_ns,
            st.st_ctime_ns,
        )

    def resume_growth(
        self, budget: int | None = None, progress: GrowthVerification | None = None
    ) -> bool:
        """Return False when the caller must yield before importing the suffix.

        Keep the old checkpoint unchanged until the entire old prefix matches.
        A verification cursor is only a hash in progress, never a journal offset
        from which readers can decode or publish state. Rebind it on every open.
        """
        if self._growth is None:
            return True
        size, revision, stamp = self._growth
        self._growth = None
        expected = self._digest
        if expected is None:
            return True
        if stamp != self.source_stamp():
            raise OSError("Journal sources changed before prefix verification")
        digest = bytes(32)
        start = 0
        rows = self.get("growth-check", "")
        if rows:
            saved_stamp, position, saved_digest = json.loads(rows[0])
            if saved_stamp == stamp and 0 < position < size:
                start = position
                digest = bytes.fromhex(saved_digest)
        if progress is None:
            # A standalone --index-page persists its own caller-sized slice.
            with self.paths[0].open("rb") as stream:
                result = _hash_page(stream, start, digest, size, budget)
        else:
            binding = (stamp, start, digest, size)
            if progress.binding != binding:
                # The source, dependencies or previous committed cursor may
                # have changed while the lock was released. Discard stale work.
                progress.binding = binding
                progress.result = None
                progress.source = self.paths[0].open("rb")
                return False
            result = progress.result
            progress.binding = None
            progress.result = None
        if stamp != self.source_stamp():
            raise OSError("Journal changed during prefix verification")
        if rows:
            self.remove("growth-check", "", 0)
        if result is None or (result[0] == size and result[1] != expected):
            if budget is None:
                return True
            # A changed line boundary or bad digest invalidates the entire
            # prefix. The next call must start at zero, not retry this hash.
            self.db.execute("DELETE FROM checkpoint")
            self._commit_and_seal()
            return False
        position, digest = result
        if position < size:
            self.put("growth-check", "", json.dumps([stamp, position, digest.hex()]))
            self._commit_and_seal()
            return False
        self.offset = size
        self._staged_stamp = stamp
        self.revision = revision
        if budget is not None:
            # This is now a trusted staging prefix. Import the suffix on
            # the next lock acquisition, still subject to source validation.
            self._page_stamp = stamp
            self.checkpoint(revision, offset=size)
            return False
        return True

    def _extend_prefix(self, start: int, data: bytes) -> None:
        digest = self._digest if start else bytes(32)
        if digest is None:
            return
        for line in io.BytesIO(data):
            digest = sha256(digest + line).digest()
        self._digest = digest

    def record_spans(self, raw: str) -> Iterator[bytes]:
        """Match decode_jsonl's nonblank LF records on a verified source page."""
        start = self.offset
        for line in raw.split("\n"):
            data = line.encode("utf-8")
            if line.strip():
                yield _span(start, data)
            start += len(data) + 1

    def appended_span(self) -> bytes:
        """Called under the same lock after one durable JSONL append."""
        with self.paths[0].open("rb") as stream:
            stream.seek(self.source_size)
            line = stream.readline()
            if not line.endswith(b"\n") or stream.read(1):
                raise OSError("Expected a single journal append")
            self._extend_prefix(self.source_size, line)
            return _span(self.source_size, line[:-1])

    def _seal_bytes(self) -> bytes:
        return json.dumps(_identity(self.target)).encode("ascii")

    def put(self, kind: str, key: str, value: str | bytes, rev: int = 0) -> None:
        self.db.execute("INSERT INTO entries VALUES(?,?,?,?)", (kind, key, rev, value))

    def remove(self, kind: str, key: str, rev: int) -> None:
        self.db.execute(
            "DELETE FROM entries WHERE kind=? AND key=? AND rev=?", (kind, key, rev)
        )

    def get(self, kind: str, key: str) -> list[str]:
        rows = self.db.execute(
            "SELECT payload FROM entries WHERE kind=? AND key=? ORDER BY rev",
            (kind, key),
        ).fetchall()
        if all(isinstance(row[0], str) for row in rows):
            return [row[0] for row in rows]
        result = []
        with self.paths[0].open("rb") as stream:
            for (payload,) in rows:
                if isinstance(payload, str):
                    result.append(payload)
                    continue
                result.append(_read_span(stream, payload))
        return result

    def iter_records(self, kind: str, key: str) -> Iterator[str]:
        """Stream an offline proof without materializing a second event list."""
        with self.paths[0].open("rb") as stream:
            for (payload,) in self.db.execute(
                "SELECT payload FROM entries WHERE kind=? AND key=? ORDER BY rev",
                (kind, key),
            ):
                yield (
                    payload if isinstance(payload, str) else _read_span(stream, payload)
                )

    def contains(self, kind: str, key: str) -> bool:
        return (
            self.db.execute(
                "SELECT 1 FROM entries WHERE kind=? AND key=? LIMIT 1", (kind, key)
            ).fetchone()
            is not None
        )

    def source_page(
        self, budget: int, *, repair_tail: bool = False
    ) -> tuple[str, int] | None:
        """Stage whole LF/CRLF lines, retaining their original byte offsets.

        A torn final line is never decoded as committed. Defer any replacement
        until the caller has validated the page and its domain invariants.
        """
        self._page_stamp = self.source_stamp()
        if self.offset and self._page_stamp != self._staged_stamp:
            raise OSError("Journal changed before continuing a staged import")
        path = self.paths[0]
        if not path.exists():
            return "", 0
        with path.open("rb") as stream:
            stream.seek(self.offset)
            data = b"".join(stream.readlines(budget))
            end = stream.tell()
            more = bool(stream.read(1))
            if b"\r" in data and b"\r" in data.replace(b"\r\n", b""):
                # Bare CR uses the compatibility reader's universal newlines.
                self._page_stamp = None
                self._digest = None
                return None
            if data and not data.endswith(b"\n"):
                committed = data.rfind(b"\n") + 1
                tail = data[committed:].decode("utf-8")
                if not repair_tail or more or not tail.strip() or os.name != "posix":
                    self._page_stamp = None
                    self._digest = None
                    return None
                self._repair_size = self.offset + committed
                data = data[:committed]
            self._extend_prefix(self.offset, data)
            return data.decode("utf-8"), end if more else 0

    def _repair_validated_prefix(self, size: int) -> str:
        """Atomically retain the exact validated bytes under the source lock."""
        path = self.paths[0]
        prior = path.lstat()
        if (
            not stat.S_ISREG(prior.st_mode)
            or prior.st_nlink != 1
            or _file_identity(prior) != self.source_identity
            or not 0 <= size < prior.st_size
        ):
            raise OSError("Invalid journal repair source")
        tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
        try:
            with tmp, path.open("rb") as source:
                if _file_identity(os.fstat(source.fileno())) != self.source_identity:
                    raise OSError("Journal changed before repair")
                remaining = size
                while remaining:
                    chunk = source.read(min(remaining, 256 * 1024))
                    if not chunk:
                        raise OSError("Short journal prefix during repair")
                    tmp.write(chunk)
                    remaining -= len(chunk)
                tmp.flush()
                os.fsync(tmp.fileno())
                replacement = _file_identity(os.fstat(tmp.fileno()))
            if self.source_stamp() != self._page_stamp or (
                _file_identity(Path(tmp.name).lstat()) != replacement
            ):
                raise OSError("Journal changed during repair")
            os.replace(tmp.name, path)
            _sync_parent_directory(path, DURABLE_LOCKED_JOURNAL)
            # Rename can change ctime. All other fields and every dependency
            # must still agree before publishing offsets into the replacement.
            stamp = self.source_stamp()
            assert self._page_stamp is not None
            gate, old = json.loads(self._page_stamp)
            new_gate, new = json.loads(stamp)
            if (
                gate != new_gate
                or old[1:] != new[1:]
                or self.source_identity[:4] != replacement[:4]
            ):
                raise OSError("Journal changed after repair")
            return stamp
        finally:
            Path(tmp.name).unlink(missing_ok=True)

    def checkpoint(
        self,
        revision: int,
        *,
        offset: int = 0,
        expected_identities: tuple[tuple[int, ...], ...] | None = None,
    ) -> None:
        stamp = self.source_stamp()
        if (
            expected_identities is not None
            and tuple(tuple(identity) for _, identity in json.loads(stamp)[1])
            != expected_identities
        ):
            raise OSError("Journal sources changed before checkpoint")
        if self._page_stamp is not None and stamp != self._page_stamp:
            raise OSError("Journal sources changed during page import")
        if self._repair_size is not None:
            if offset or self._page_stamp is None:
                raise OSError("Cannot repair an incomplete journal page")
            stamp = self._repair_validated_prefix(self._repair_size)
            self._repair_size = None
        self._page_stamp = None
        self.db.execute(
            "INSERT OR REPLACE INTO checkpoint(rowid, stamp, revision, offset, digest) "
            "VALUES(1,?,?,?,?)",
            (stamp, revision, offset, self._digest),
        )
        self._commit_and_seal()
        self.revision = revision
        self.offset = offset
        self._staged_stamp = stamp if offset else None
        self.dependencies_changed = False
        self.current = not offset

    def _commit_and_seal(self) -> None:
        self.db.commit()
        # Cache eviction, replacement or editing must invalidate even a
        # syntactically valid database (e.g. a missing receipt row).
        tmp = tempfile.NamedTemporaryFile(dir=self.target.parent, delete=False)
        try:
            with tmp:
                tmp.write(self._seal_bytes())
            os.replace(tmp.name, self.seal)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def _derived_path(
    path: Path, schema: bytes, admission: bool, existing_only: bool
) -> Path:
    platform = resolve_platform_paths()
    # Keep workspace admission projections across cache eviction.
    # Temporary sessions and offline proof queues stay disposable.
    if admission and path.is_relative_to(platform.state):
        if platform.state.is_symlink():
            raise PermissionError(platform.state)
        root = platform.state / "session-admission-v1"
    else:
        root = platform.cache / "session-journals-v11"
    if not existing_only:
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.is_symlink() or (
        os.name == "posix"
        and (root.stat().st_uid != os.geteuid() or root.stat().st_mode & 0o077)
    ):
        raise PermissionError(root)
    # Scope incompatible projections independently. A writer using
    # an earlier layout must never open a new index as its own.
    name = sha256(os.fsencode(path) + schema).hexdigest()
    return root / name


def _index_location(
    path: Path,
    schema: bytes,
    admission: bool,
    existing_only: bool,
) -> tuple[Path, os.stat_result | None]:
    target = _derived_path(path, schema, admission, existing_only).with_suffix(".sqlite")
    try:
        original = target.lstat()
    except FileNotFoundError:
        if existing_only:
            raise
        original = None
    if original and (
        not stat.S_ISREG(original.st_mode)
        or original.st_nlink != 1
        or (os.name == "posix" and original.st_uid != os.geteuid())
    ):
        raise PermissionError(target)
    return target, original


def inspect_admission_index(
    path: Path,
    *dependencies: Path,
    gate: Path | None = None,
    schema: bytes = b"",
    seal_only: bool = False,
    seal_on_absence: bool = False,
) -> dict[str, str | int]:
    """Observe a checkpoint under its existing journal lock, never recover or grant."""
    try:
        target, original = _index_location(path, schema, True, True)
        assert original is not None
        if any(
            os.path.lexists(str(target) + ext) for ext in ("-journal", "-wal", "-shm")
        ):
            return {"state": "unsettled"}
        seal = target.with_suffix(".stamp")
        stamp = seal.lstat()
        expected = json.dumps(_file_identity(original)).encode("ascii")
        if (
            not stat.S_ISREG(stamp.st_mode)
            or stamp.st_nlink != 1
            or stamp.st_size != len(expected)
            or seal.read_bytes() != expected
        ):
            return {"state": "unsealed"}
        if seal_only:
            # On interactive entry, even a replacement with restored mtime
            # can need recovery. A tie or missing primary merits an exact
            # observation. Time never substitutes for the locked reader.
            if not interactive_session_start():
                return {"state": "sealed"}
            try:
                primary = path.lstat()
            except FileNotFoundError:
                if seal_on_absence:
                    return {"state": "sealed"}
            else:
                if primary.st_ctime_ns < stamp.st_ctime_ns:
                    return {"state": "sealed"}
        sources = [(str(item), _identity(item)) for item in (path, *dependencies)]
        binding = json.dumps(
            [str(gate.resolve()) if gate is not None else None, sources]
        )
        with closing(
            sqlite3.connect(target.as_uri() + "?mode=ro", uri=True, timeout=0)
        ) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            row = db.execute(
                "SELECT stamp,revision,offset FROM checkpoint WHERE rowid=1"
            ).fetchone()
        if (
            not row
            or row[0] != binding
            or _identity(target) != _file_identity(original)
        ):
            # A complete primary checkpoint can be reused when only control
            # dependencies changed. A changed primary needs prefix verification
            # or import, which belongs to maintenance on interactive startup.
            if row and not row[2] and _identity(target) == _file_identity(original):
                try:
                    previous_gate, previous = json.loads(row[0])
                    current_gate, current = json.loads(binding)
                    if (
                        previous_gate == current_gate
                        and _same_primary_and_paths(previous, current)
                    ):
                        return {"state": "stale", "dependencies_only": 1}
                except (ValueError, TypeError, IndexError, KeyError):
                    pass
            return {"state": "stale"}
        revision, offset = row[1:]
        size = sources[0][1][2] if sources[0][1] else 0
        if (
            type(revision) is not int
            or type(offset) is not int
            or revision < 0
            or not 0 <= offset <= size
        ):
            return {"state": "invalid"}
        return dict(
            state="partial" if offset else "current",
            revision=revision,
            offset=offset,
            source_bytes=size,
        )
    except FileNotFoundError:
        return {"state": "missing"}
    except (sqlite3.Error, OSError, ValueError):
        return {"state": "unavailable"}


@contextmanager
def journal_index(
    path: Path,
    *dependencies: Path,
    gate: object = None,
    schema: bytes = b"",
    existing_only: bool = False,
    admission: bool = False,
) -> Iterator[JournalIndex | None]:
    """Never retry a caller's side effects after a failed index write."""
    db = None
    # Existing-only callers advance best-effort projections after a commit.
    # Their source may already have changed and they never import it here.
    guarded = admission and not existing_only and (
        requires_prepared_journal(path) or _guard_missing_source(path)
    )
    try:
        try:
            target, original = _index_location(path, schema, admission, existing_only or guarded)
            root, name = target.parent, target.stem
            if guarded:
                if any(os.path.lexists(str(target) + ext) for ext in ("-journal", "-wal", "-shm")):
                    raise AdmissionCheckpointChanged()
                db = sqlite3.connect(target.as_uri() + "?mode=rw", uri=True, timeout=0)
            else:
                db = sqlite3.connect(target, timeout=0)
            try:
                index = JournalIndex(db, target, (path, *dependencies), gate)
            except sqlite3.DatabaseError as exc:
                # Only quarantine physical corruption before yielding. Leave
                # busy databases and interrupted SQLite recovery untouched.
                db.close()
                db = None
                if (
                    guarded
                    or not original
                    or (getattr(exc, "sqlite_errorcode", 0) & 0xFF)
                    not in (sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB)
                    or any(
                        os.path.lexists(str(target) + suffix)
                        for suffix in ("-wal", "-shm", "-journal")
                    )
                    or _file_identity(target.lstat()) != _file_identity(original)
                ):
                    raise
                with tempfile.NamedTemporaryFile(
                    dir=root, prefix=name + ".", suffix=".corrupt", delete=False
                ) as quarantine:
                    pass
                try:
                    os.replace(target, quarantine.name)
                except OSError:
                    Path(quarantine.name).unlink(missing_ok=True)
                    raise
                db = sqlite3.connect(target, timeout=0)
                index = JournalIndex(db, target, (path, *dependencies), gate)
        except (OSError, sqlite3.Error):
            index = None
        if guarded and (index is None or not (index.current or index.dependencies_changed)):
            raise AdmissionCheckpointChanged()
        yield index
    finally:
        if db is not None:
            db.close()


def update_index(
    index: JournalIndex | None, write: Callable[[JournalIndex], None]
) -> None:
    if index is not None:
        try:
            if (
                not index.current
                and not index.offset
                and not index.dependencies_changed
            ):
                index.db.execute("DELETE FROM entries")
            write(index)
        except (sqlite3.Error, OSError):
            # Authoritative append already succeeded. The prior stamp is stale.
            index.current = False
            index.offset = 0
            index.db.rollback()


@contextmanager
def advance_projection(
    path: Path,
    revision: int,
    write: Callable[[JournalIndex], None],
    *,
    gate: object = None,
    admission: bool = False,
) -> Iterator[None]:
    """Advance only a previously prepared projection under the source lock.

    A concurrent legacy append or a failed checkpoint requires full validation.
    Never certify stale rows by merely stamping them with the new revision.
    """
    with journal_index(
        path, gate=gate, existing_only=True, admission=admission
    ) as index:
        yield
        if index is None or not index.current or index.revision != revision - 1:
            return

        def advance(target: JournalIndex) -> None:
            write(target)
            target.checkpoint(revision)

        update_index(index, advance)

_Record = TypeVar("_Record")


def verified_session_records(
    path: Path,
    record_type: type[_Record],
    read_only: bool,
    load: Callable[[], tuple[_Record, ...]],
) -> tuple[_Record, ...]:
    """Share immutable validated records only within one interactive admission."""
    scope = _scope.get()
    if sys.platform != "linux" or scope is None or not scope.interactive:
        return load()
    try:
        info = path.lstat()
    except OSError:
        return load()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not info.st_size:
        return load()
    before = _file_identity(info)
    key = (path, record_type, read_only)
    previous = scope.verified.get(key)
    if previous and previous[0] == before:
        return cast(tuple[_Record, ...], previous[1])
    records = load()
    if records and before == _identity(path):
        scope.verified[key] = before, records
    return records


def session_records_for(
    path: Path,
    domain: str,
    key: tuple[str, ...],
    codec: JournalRecordCodec[_Record],
    load: Callable[[], tuple[_Record, ...]],
    select: Callable[[_Record], bool],
    *,
    first_only: bool = False,
) -> tuple[_Record, ...]:
    """Remember only requested rows from a verified head under its journal lock.

    Different selections can share a checkpoint. Any source change discards
    the whole projection, including earlier evidence about GC tombstones.
    """
    def matching(records: tuple[_Record, ...]) -> tuple[_Record, ...]:
        if first_only:
            return next(((item,) for item in records if select(item)), ())
        return tuple(item for item in records if select(item))

    if sys.platform != "linux" or not interactive_session_start() or not path.exists():
        return matching(load())

    encoded = json.dumps(key)
    with journal_index(path, schema=b"session-records-v1:" + domain.encode()) as index:
        if index is None:
            return matching(load())
        if index.current:
            rows = index.get("selected", encoded)
            if rows:
                selected = tuple(codec.decode_record(decode_index_record(raw)) for raw in rows)
                if not all(select(item) for item in selected):
                    raise ValueError("Session journal selection changed")
                return selected
        index.bind_replay_sources()
        records = load()
        selected = matching(records)

        def remember(target: JournalIndex) -> None:
            for n, item in enumerate(selected):
                target.put("selected", encoded, json.dumps(codec.encode_record(item)), n)
            target.checkpoint(len(records))

        if selected:
            update_index(index, remember)
        return selected
