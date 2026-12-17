"""Bounded positive completion proofs for immutable, already checked journal heads."""

from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
from collections.abc import Callable, Iterable
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path

from ._lookup import (
    _derived_path,
    _file_identity,
    _index_location,
    interactive_session_start,
)
from .jsonl import journal_file_lock


def _head(paths: tuple[Path, ...], context: tuple[str, ...]) -> bytes:
    sources = []
    for path in paths:
        info = path.lstat()
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_uid != os.geteuid()
            or info.st_mode & 0o022
            or not info.st_size
        ):
            raise OSError("Expected a private journal")
        sources.append((str(path), _file_identity(info)))
    return sha256(json.dumps((context, sources)).encode()).digest()


def _read_marker(marker: Path, size: int) -> bytes | None:
    try:
        fd = os.open(marker, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if (
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_nlink == 1
            and not info.st_mode & 0o077
            and info.st_size == size
        ):
            payload = stream.read(size)
            if len(payload) == size:
                return payload
    return None


def _matches(marker: Path, expected: bytes) -> bool:
    return _read_marker(marker, len(expected)) == expected


def terminal_check(
    name: str,
    paths: tuple[Path, ...],
    context: tuple[str, ...],
    verify: Callable[[], bool],
    *,
    prepare: bool = False,
) -> bool:
    """Reuse only positive historical facts. Never confer current use or GC rights.

    The normal verifier takes its own locks and may repair a tail. Do not nest
    those locks or repeat its effects if storing the derived proof fails.
    """
    if sys.platform != "linux" or not (prepare or interactive_session_start()):
        return verify()

    def lock_sources(stack: ExitStack) -> None:
        for path in paths:
            stack.enter_context(journal_file_lock(path, "shared", blocking=False, create=False))

    try:
        location, _ = _index_location(paths[0], b"terminal-v1:" + name.encode(), True, False)
        marker = location.with_suffix(".verified")
        with ExitStack() as locks:
            lock_sources(locks)
            before = _head(paths, (name, *context))
            if _matches(marker, before) and before == _head(paths, (name, *context)):
                return True
    except OSError:
        return verify()

    if not verify():
        return False
    try:
        with ExitStack() as locks:
            lock_sources(locks)
            if before != _head(paths, (name, *context)):
                raise RuntimeError("Package journals changed during Session verification")
            with tempfile.NamedTemporaryFile(dir=marker.parent, delete=False) as temp:
                locks.callback(Path(temp.name).unlink, missing_ok=True)
                temp.write(before)
            os.replace(temp.name, marker)
    except OSError:
        pass
    return True

def _tail_witness(path: Path, domain: str) -> tuple[bytes, bytes]:
    """Read two complete lines from a bounded suffix of a private journal."""
    head = _head((path,), (domain,))
    with path.open("rb") as stream:
        size = os.fstat(stream.fileno()).st_size
        stream.seek(max(0, size - 16384))
        raw = stream.read(16384)
    lines = raw.rsplit(b"\n", 3)
    if len(lines) != 4 or lines[-1] or not lines[1] or not lines[2]:
        raise OSError("Expected a complete journal suffix")
    tail = lines[1] + b"\n" + lines[2] + b"\n"
    if _head((path,), (domain,)) != head:
        raise OSError("Journal changed while reading the suffix")
    return tail, sha256(head + tail).digest()


def verified_tail(path: Path, domain: str) -> bytes | None:
    """A proof only skips prefix validation. Always read the actual final records."""
    try:
        marker = _derived_path(path, domain.encode(), True, True).with_suffix(".verified")
        if not marker.is_file():
            return None
        tail, witness = _tail_witness(path, domain)
        if _matches(marker, witness):
            return tail
    except OSError:
        pass
    return None


def remember_tail(
    path: Path, domain: str, expected: bytes, identity: tuple[int, ...],
    *, prefix: Iterable[bytes] | None = None,
) -> None:
    """Publish a disposable witness under the authority's existing writer lock."""
    try:
        tail, witness = _tail_witness(path, domain)
        if tail != expected or _file_identity(path.lstat()) != identity:
            return
        if prefix is not None:
            # A new publication changes the source stamp. Require the entire
            # validated prefix and the exact suffix on that same open file.
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, "rb") as stream:
                if _file_identity(os.fstat(fd)) != identity:
                    return
                if any(stream.read(len(line)) != line for line in prefix):
                    return
                if stream.read(len(expected) + 1) != expected:
                    return
                if _file_identity(os.fstat(fd)) != identity:
                    return
        marker = _derived_path(path, domain.encode(), True, False).with_suffix(".verified")
        _publish_marker(marker, witness)
    except OSError:
        pass


def _publish_marker(marker: Path, payload: bytes) -> None:
    with ExitStack() as cleanup:
        with tempfile.NamedTemporaryFile(dir=marker.parent, delete=False) as temp:
            cleanup.callback(Path(temp.name).unlink, missing_ok=True)
            temp.write(payload)
        os.replace(temp.name, marker)


def remember_idle_revision(
    path: Path, domain: str, identity: tuple[int, ...], revision: int
) -> None:
    """Under the writer lock, bind a verified empty set to an exact source version."""
    if sys.platform != "linux" or not 0 < revision < 2**64:
        return
    try:
        head = _head((path,), (domain,))
        if _file_identity(path.lstat()) != identity:
            return
        marker = _derived_path(path, domain.encode(), True, False).with_suffix(".idle")
        value = revision.to_bytes(8, "big")
        _publish_marker(marker, value + sha256(head + value).digest())
    except OSError:
        pass


def verified_idle_revision(path: Path, domain: str, identity: tuple[int, ...]) -> int | None:
    """Return an exact empty head only. Any append invalidates the entire proof."""
    if sys.platform != "linux":
        return None
    try:
        marker = _derived_path(path, domain.encode(), True, True).with_suffix(".idle")
        payload = _read_marker(marker, 40)
        if payload is None:
            return None
        head = _head((path,), (domain,))
        if (
            sha256(head + payload[:8]).digest() == payload[8:]
            and _file_identity(path.lstat()) == identity
        ):
            return int.from_bytes(payload[:8], "big") or None
    except OSError:
        pass
    return None
