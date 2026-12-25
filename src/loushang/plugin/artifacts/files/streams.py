"""Bounded file consumption shared by observation and verified transfer."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from typing import BinaryIO, Literal, cast


@contextmanager
def borrowed_binary_stream(
    descriptor: int, mode: Literal["rb", "r+b", "wb"]
) -> Iterator[BinaryIO]:
    """Close the wrapper; its caller retains raw FD custody even on construction failure."""
    with os.fdopen(descriptor, mode, closefd=False) as stream:
        yield cast(BinaryIO, stream)


@contextmanager
def closing_descriptor(descriptor: int) -> Iterator[int]:
    """Close one caller-owned descriptor at the end of its original scope."""
    try:
        yield descriptor
    finally:
        os.close(descriptor)
