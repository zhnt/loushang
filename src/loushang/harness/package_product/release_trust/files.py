"""Bounded local evidence reads without following a final link."""

from __future__ import annotations

import os
import stat
from pathlib import Path

from .statement import MAX_PROOF, TrustError


def read_file(path: Path, limit: int, *, private: bool = False) -> bytes:
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > limit:
            raise ValueError
        if private and (before.st_uid != os.geteuid() or before.st_mode & 0o077 or before.st_nlink != 1):
            raise ValueError
        body = stream.read(limit + 1)
        after = path.lstat()
        if (len(body) != before.st_size or not os.path.samestat(before, after)
                or before.st_ctime_ns != after.st_ctime_ns):
            raise ValueError
        return body


def sidecar(source: Path) -> Path:
    return source.with_name(source.name + ".jws")


def read_proof(source: Path) -> str | None:
    try:
        path = sidecar(source)
        try:
            path.lstat()
        except FileNotFoundError:
            return None
        return read_file(path, MAX_PROOF).decode("ascii")
    except (OSError, ValueError):
        raise TrustError("invalid_proof") from None
