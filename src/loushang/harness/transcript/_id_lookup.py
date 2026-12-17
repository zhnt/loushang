"""Disposable negative ID hints for a private, explicitly refreshed catalog.

Old writers can use any name and rewrite in place. Discovery must still stat
every candidate. A changed partition, a possible prefix hit or a filename
match always goes through the ordinary header reader. No restore authority
or transcript bytes live here.
"""

from __future__ import annotations

import os
import stat
import tempfile
from bisect import bisect_left
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager, suppress
from hashlib import sha256
from pathlib import Path
from typing import BinaryIO

from loushang.foundation.file_identity import file_status_fingerprint, same_file_status
from loushang.foundation.platform_paths import resolve_platform_paths

_PARTS = 64
_KEY = 64
_HASH = 32
_ROW = _KEY + 2 * _HASH
_HEADER = (_PARTS + 2) * _HASH
_MAX = 4096
_MAX_ENTRIES = 131072
_VECTOR_BATCH = 1024
_MAX_DISPLACED = 128


def _private(path: Path, *, directory: bool) -> None:
    info = path.lstat()
    if (
        info.st_uid != os.geteuid()
        or info.st_mode & 0o077
        or not (
            stat.S_ISDIR(info.st_mode)
            if directory
            else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
        )
    ):
        raise PermissionError(path)


def _target(root: Path, *, create: bool) -> Path:
    paths = resolve_platform_paths()
    if os.name != "posix" or not root.is_relative_to(paths.home) or root == paths.home:
        raise PermissionError(root)
    _private(paths.home, directory=True)
    _private(root, directory=True)
    cache = paths.cache / "session-ids-v1"
    for parent in (paths.cache, cache):
        if create:
            parent.mkdir(mode=0o700, exist_ok=True)
        _private(parent, directory=True)
    # Bounded direct-mapped slots. A different root can only cause a miss.
    slot = sha256(os.fsencode(root)).hexdigest()[:2]
    return cache / slot


def _token(path: Path | str, fingerprint: str) -> bytes:
    return sha256(os.fsencode(path) + b"\0" + fingerprint.encode("ascii")).digest()


def _partition_digests(tokens: Mapping[Path, bytes]) -> bytes:
    groups = [sha256() for _ in range(_PARTS)]
    for token in sorted(tokens.values()):
        groups[token[0] % _PARTS].update(token)
    return b"".join(group.digest() for group in groups)


def publish(root: Path, observations: Mapping[Path, tuple[str, str]]) -> None:
    """Only called after successful full validation, never by a reader."""
    if not observations or len(observations) > _MAX:
        return
    try:
        target = _target(root, create=True)
        tokens = {p: _token(p, fp) for p, (fp, _) in observations.items()}
        _write(
            root,
            target,
            [
                _record(identifier, tokens[path])
                for path, (_, identifier) in observations.items()
            ],
            _partition_digests(tokens),
        )
    except (OSError, ValueError, RuntimeError):
        return


def _record(identifier: str, token: bytes) -> bytes:
    return identifier.encode()[:_KEY].ljust(_KEY, b"\0") + token


def _write(
    root: Path,
    target: Path,
    records: list[bytes],
    partitions: bytes,
    vector: bytes = b"",
) -> None:
    records.sort()
    # Bind each seek to the generation and rank so a torn or misplaced
    # row cannot turn a hit into a negative result during binary search.
    header = partitions + sha256(b"".join(records)).digest()
    seal = sha256(os.fsencode(root) + len(records).to_bytes(4) + header).digest()
    tmp = tempfile.NamedTemporaryFile(dir=target.parent, delete=False)
    try:
        with tmp:
            tmp.write(header + seal)
            tmp.write(vector)
            for i, record in enumerate(records):
                tmp.write(record + sha256(seal + i.to_bytes(4) + record).digest())
        os.replace(tmp.name, target)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def _members(stream: BinaryIO, count: int, digest: bytes) -> Iterator[bytes]:
    stream.seek(_HEADER)
    check = sha256()
    while count:
        batch = min(count, _VECTOR_BATCH)
        data = stream.read(batch * _HASH)
        if len(data) != batch * _HASH:
            raise ValueError("Incomplete ID membership vector")
        check.update(data)
        for offset in range(0, len(data), _HASH):
            yield data[offset : offset + _HASH]
        count -= batch
    if check.digest() != digest:
        raise ValueError("Invalid ID membership vector")


@contextmanager
def _open_index(
    root: Path, *, large: bool
) -> Iterator[tuple[BinaryIO, int, bytes, bytes]]:
    target = _target(root, create=False)
    if large:
        target = target.with_suffix(".large")
    _private(target, directory=False)
    with os.fdopen(
        os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK),
        "rb",
        buffering=0,
    ) as stream:
        before = os.fstat(stream.fileno())
        row_size = _ROW + _HASH if large else _ROW
        count, extra = divmod(before.st_size - _HEADER, row_size)
        maximum = _MAX_ENTRIES if large else _MAX
        if not 0 < count <= maximum or extra or not stat.S_ISREG(before.st_mode):
            raise ValueError("Invalid ID index")
        data = stream.read(_HEADER)
        header, seal = data[:-_HASH], data[-_HASH:]
        if (
            len(data) != _HEADER
            or sha256(os.fsencode(root) + count.to_bytes(4) + header).digest() != seal
        ):
            raise ValueError("Invalid ID index")

        yield stream, count, header, seal
        if not same_file_status(before, target.lstat()):
            raise ValueError("Invalid ID index")


def _checked_record(raw: bytes, seal: bytes, rank: int) -> bytes:
    record = raw[:-_HASH]
    if (
        len(raw) != _ROW
        or sha256(seal + rank.to_bytes(4) + record).digest() != raw[-_HASH:]
    ):
        raise ValueError("Invalid ID lookup record")
    return record


def _previous_records(root: Path) -> dict[bytes, bytes]:
    """Reuse only a complete generation of verified path and status bindings."""
    with _open_index(root, large=True) as (stream, count, header, seal):
        pending = set(_members(stream, count, header[:_HASH]))
        result = {}
        digest = sha256()
        for start in range(0, count, _VECTOR_BATCH):
            size = min(count - start, _VECTOR_BATCH)
            data = stream.read(size * _ROW)
            for i in range(size):
                record = _checked_record(
                    data[i * _ROW : (i + 1) * _ROW], seal, start + i
                )
                token = record[_KEY:]
                if token not in pending:
                    raise ValueError("Invalid ID index membership")
                pending.remove(token)
                digest.update(record)
                result[token] = record
        if digest.digest() != header[-_HASH:]:
            raise ValueError("Invalid ID index contents")
    return result


@contextmanager
def _search(
    root: Path, prefix: str, *, large: bool
) -> Iterator[tuple[bytes, set[bytes], Iterator[bytes]]]:
    with _open_index(root, large=large) as (stream, count, header, seal):
        offset = _HEADER + (count * _HASH if large else 0)

        def read(i: int) -> bytes:
            stream.seek(offset + i * _ROW)
            return _checked_record(stream.read(_ROW), seal, i)

        key = prefix.encode()[:_KEY]
        start = bisect_left(range(count), key, key=read)
        hits = set()
        for i in range(start, count):
            if i - start > _MAX:
                raise ValueError("ID range exceeds the candidate budget")
            row = read(i)
            if not row.startswith(key):
                break
            hits.add(row[_KEY:])
        members = _members(stream, count, header[:_HASH]) if large else iter(())
        yield header, hits, members
        # Always exhaust the vector before handing any exclusions to callers.
        for _ in members:
            pass


def exclusions(root: Path, fingerprints: Mapping[Path, str], prefix: str) -> set[Path]:
    """Read only the search path and prefix range from the sorted ID table."""
    if not prefix or not fingerprints or len(fingerprints) > _MAX:
        return set()
    try:
        with _search(root, prefix, large=False) as (header, hits, _):
            tokens = {p: _token(p, fp) for p, fp in fingerprints.items()}
            current = _partition_digests(tokens)
            same = {
                i // _HASH
                for i in range(0, len(current), _HASH)
                if current[i : i + _HASH] == header[i : i + _HASH]
            }
            return {
                path
                for path, token in tokens.items()
                if token[0] % _PARTS in same
                and token not in hits
                and path.name != prefix
            }
    except (OSError, ValueError, RuntimeError):
        return set()


def _entry_status(entry: os.DirEntry[str]) -> os.stat_result:
    return entry.stat(follow_symlinks=False)


def _entries(
    root: Path, accept: Callable[[str], bool]
) -> Iterable[tuple[os.DirEntry[str], os.stat_result]]:
    before = root.lstat()
    if not stat.S_ISDIR(before.st_mode):
        raise ValueError("Invalid session directory")
    with os.scandir(root) as entries:
        for i, entry in enumerate(entries):
            if i >= _MAX_ENTRIES:
                raise ValueError("Session directory exceeds the metadata budget")
            if accept(entry.name):
                status = _entry_status(entry)
                if stat.S_ISREG(status.st_mode):
                    yield entry, status
    if not same_file_status(before, root.lstat()):
        raise ValueError("Session directory changed during discovery")


def rebuild_large(
    root: Path,
    accept: Callable[[str], bool],
    read_id: Callable[[Path, str], str],
    *,
    incremental: bool = False,
) -> int:
    """Explicit offline maintenance. Never replace a valid generation on error."""
    target = _target(root, create=True).with_suffix(".large")
    previous: dict[bytes, bytes] = {}
    generation = None
    if incremental:
        # Never mix a partial generation into a rebuild.
        with suppress(OSError, ValueError, RuntimeError):
            generation = target.lstat()
            previous = _previous_records(root)
    original_size = len(previous)
    records = []
    for entry, status in _entries(root, accept):
        fp = file_status_fingerprint(status)
        token = _token(entry.path, fp)
        record = previous.pop(token, None)
        if record is None:
            record = _record(read_id(Path(entry.path), fp), token)
        records.append(record)
    if len(records) <= _MAX:
        raise ValueError("Use the normal index refresh for small directories")
    if not previous and len(records) == original_size and generation is not None:
        # Each pop consumed a distinct verified token. Reordering is harmless.
        with suppress(FileNotFoundError):
            if same_file_status(generation, target.lstat()):
                return len(records)
    del previous
    vector = b"".join(row[_KEY:] for row in records)
    partitions = sha256(vector).digest().ljust(_PARTS * _HASH, b"\0")
    _write(root, target, records, partitions, vector)
    return len(records)


def large_candidates(
    root: Path, prefix: str, accept: Callable[[str], bool], limit: int
) -> dict[Path, os.stat_result] | None:
    """Only verified nonmatches can be skipped. Never return a partial selection."""
    try:
        selected: dict[Path, os.stat_result] = {}
        # The vector was written in directory order, but that order is not a
        # contract. Cancel displaced matches in either direction. Only retain
        # the full remaining token set for a heavily reordered directory.
        unmatched: dict[bytes, tuple[str, os.stat_result]] = {}
        known: set[bytes] = set()
        with _search(root, prefix, large=True) as (_, hits, members):
            for entry, status in _entries(root, accept):
                token = _token(entry.path, file_status_fingerprint(status))
                expected = next(members, None)
                hit = token in hits or entry.name == prefix
                if token != expected:
                    if expected is not None and unmatched.pop(expected, None) is None:
                        known.add(expected)
                    if token in known:
                        known.remove(token)
                    elif not hit:
                        unmatched[token] = (entry.path, status)
                if hit:
                    selected[Path(entry.path)] = status
                if len(unmatched) > _MAX_DISPLACED:
                    known.update(members)
                    for key, (path, info) in unmatched.items():
                        if key not in known:
                            selected[Path(path)] = info
                    unmatched.clear()
                if len(selected) > limit:
                    return None
            for remaining in members:
                unmatched.pop(remaining, None)
            if len(selected) + len(unmatched) > limit:
                return None
            selected.update((Path(path), info) for path, info in unmatched.values())
        return selected
    except (OSError, ValueError, RuntimeError):
        return None
