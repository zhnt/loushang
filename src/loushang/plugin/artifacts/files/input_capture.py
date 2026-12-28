"""Bounded capture of local Plugin author inputs."""

from __future__ import annotations

import os
import stat
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from loushang.plugin.artifacts.files.streams import (
    borrowed_binary_stream,
    closing_descriptor,
)


def _file_id(st: os.stat_result) -> tuple[int, ...]:
    return st.st_dev, st.st_ino


def _sized_file(st: os.stat_result) -> tuple[int, ...]:
    return st.st_dev, st.st_ino, st.st_size


def _revision(st: os.stat_result) -> tuple[int, ...]:
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def _full_revision(st: os.stat_result) -> tuple[int, ...]:
    return (*_revision(st), st.st_mode)


_Identity = Callable[[os.stat_result], tuple[int, ...]]


@dataclass(frozen=True, slots=True)
class _CaptureChecks:
    on_open: _Identity
    after_read: _Identity | None
    visible_after_close: _Identity | None = None
    minimum_bytes: int = 1
    exact_length: bool = False


OPENED_DOCUMENT = _CaptureChecks(_file_id, None, minimum_bytes=0)
DESCRIPTOR_REVISION = _CaptureChecks(_sized_file, _revision)
VISIBLE_FILE = _CaptureChecks(_sized_file, _revision, _file_id, exact_length=True)
VISIBLE_REVISION = _CaptureChecks(_full_revision, _full_revision, _full_revision)


def capture_authoring_input(
    path: Path,
    *,
    maximum_bytes: int,
    invalid_input: str,
    changed_before_read: str,
    changed_during_read: str,
    require_visible_source: bool = False,
    checks: _CaptureChecks = DESCRIPTOR_REVISION,
    refusal: type[ValueError] = ValueError,
) -> bytes:
    """Read one bounded regular file and recheck the identities its caller requires."""
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or not (
        checks.minimum_bytes <= before.st_size <= maximum_bytes
    ):
        raise refusal(invalid_input)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with (
        closing_descriptor(os.open(path, flags)) as descriptor,
        borrowed_binary_stream(descriptor, "rb") as stream,
    ):
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode) or checks.on_open(opened) != checks.on_open(
            before
        ):
            raise refusal(changed_before_read)
        body = stream.read(maximum_bytes + 1)
        after = os.fstat(descriptor) if checks.after_read is not None else opened
    if checks.visible_after_close is not None:
        visible = path.lstat()
        if checks.visible_after_close(visible) != checks.visible_after_close(opened):
            raise refusal(changed_during_read)
    if (
        not checks.minimum_bytes <= len(body) <= maximum_bytes
        or (checks.exact_length and len(body) != opened.st_size)
        or (
            checks.after_read is not None
            and checks.after_read(after) != checks.after_read(opened)
        )
    ):
        raise refusal(changed_during_read)
    if require_visible_source and (
        len(body) != before.st_size or path.stat().st_ino != before.st_ino
    ):
        raise refusal(changed_during_read)
    return body
