"""Loop-local command facts. No process handles or launch authority leave this scope."""

from __future__ import annotations

import asyncio
import contextlib
import time
from collections import deque
from dataclasses import dataclass
from uuid import uuid4

_TAIL_BYTES = 64 * 1024
_TAIL_CHUNKS = 256
_ACTIVE = 4
_HISTORY = 32


@dataclass(frozen=True, slots=True)
class Output:
    cursor: int
    stream: str
    text: str


@dataclass(frozen=True, slots=True)
class Snapshot:
    key: str
    origin: str
    status: str
    version: int
    elapsed: float
    timeout: float | None
    quiet: float | None
    exit_code: int | None
    cursor: int
    gap: bool
    chunks: tuple[Output, ...]


class Command:
    def __init__(self, origin: str, request: str, digest: str, timeout: float | None):
        self.key = uuid4().hex
        self.origin = origin
        self.request = request
        self.digest = digest
        self.timeout = timeout
        self.started = time.monotonic()
        self.ended: float | None = None
        self.last_output: float | None = None
        self.status = "running"
        self.exit_code: int | None = None
        self.version = 1
        self.cursor = 0
        self._bytes = 0
        self._tail: deque[tuple[Output, int]] = deque()
        self._changed = asyncio.Event()
        self.aborted = False

    @property
    def done(self) -> bool:
        return self.ended is not None

    def _publish(self) -> None:
        self.version += 1
        self._changed.set()
        self._changed = asyncio.Event()

    def append(self, stream: str, text: str) -> None:
        if self.done or not text:
            return
        self.last_output = time.monotonic()
        data = text.encode("utf-8", errors="replace")
        if len(data) > _TAIL_BYTES:
            self.cursor += 1  # skipped prefix is a visible gap
            data = data[-_TAIL_BYTES:]
        self.cursor += 1
        output = Output(self.cursor, stream, data.decode("utf-8", errors="ignore"))
        self._tail.append((output, len(data)))
        self._bytes += len(data)
        while self._bytes > _TAIL_BYTES or len(self._tail) > _TAIL_CHUNKS:
            self._bytes -= self._tail.popleft()[1]
        self._publish()

    def stop(self) -> None:
        if not self.done and not self.aborted:
            self.aborted = True
            self.status = "stopping"
            self._publish()

    def finish(self, status: str, exit_code: int | None) -> None:
        if self.done:
            return
        self.ended = time.monotonic()
        self.exit_code = exit_code
        self.status = "cancelled" if self.aborted and status != "lost" else status
        self._publish()

    async def wait(self, version: int, timeout: float | None) -> None:
        changed = self._changed
        if version == self.version and not self.done:
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(changed.wait(), timeout)

    def snapshot(self, after: int = 0) -> Snapshot:
        now = self.ended or time.monotonic()
        if not 0 <= after <= self.cursor:
            raise ValueError("invalid output cursor")
        return Snapshot(
            self.key, self.origin, self.status, self.version, now - self.started,
            self.timeout, None if self.last_output is None else now - self.last_output,
            self.exit_code, self.cursor,
            bool(self._tail and after + 1 < self._tail[0][0].cursor),
            tuple(chunk for chunk, _ in self._tail if chunk.cursor > after),
        )


class CommandBook:
    """A session owns one book. Admission and observations never await a reader."""

    def __init__(self) -> None:
        self._records: dict[str, Command] = {}
        self._closed = False

    def reserve(
        self, origin: str, request: str, digest: str, timeout: float | None,
        *, busy: bool = False,
    ) -> Command:
        if self._closed:
            raise RuntimeError("Command admission closed")
        for record in self._records.values():
            if record.origin == origin and record.request == request:
                if record.digest != digest:
                    raise ValueError("Mismatched command retry")
                return record
        if busy:
            raise RuntimeError("A workspace command is still running")
        if sum(not entry.done for entry in self._records.values()) >= _ACTIVE:
            raise RuntimeError("Command capacity reached")
        finished = [k for k, entry in self._records.items() if entry.done]
        # Reserve a history slot for every live command before starting it.
        for key in finished[:max(0, len(self._records) - _HISTORY + 1)]:
            del self._records[key]
        record = Command(origin, request, digest, timeout)
        self._records[record.key] = record
        return record

    def snapshots(self) -> tuple[Snapshot, ...]:
        return tuple(entry.snapshot(entry.cursor) for entry in self._records.values())

    def read(self, key: str, after: int = 0) -> Snapshot:
        return self._records[key].snapshot(after)

    def stop(self, key: str) -> Snapshot:
        entry = self._records[key]
        entry.stop()
        return entry.snapshot(entry.cursor)

    def mark_lost(self, key: str) -> None:
        self._records[key].finish("lost", None)

    def close(self) -> None:
        self._closed = True
        for entry in self._records.values():
            entry.stop()
