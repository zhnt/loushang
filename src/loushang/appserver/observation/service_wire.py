"""Explicit service activity/1 introduction. No app operations in this profile."""

from __future__ import annotations

from dataclasses import dataclass

from ..framing import AsyncioStreamTransportV1, _SizedFramedStream
from ..protocol import InvalidAppMessageError
from . import wire

MODE = b"app/activity/1"


def require(ok: bool) -> None:
    if not ok:
        raise InvalidAppMessageError()


def frames(pipe: AsyncioStreamTransportV1) -> _SizedFramedStream:
    return _SizedFramedStream(pipe, max_payload=wire.MAX_PAYLOAD, io_timeout=wire.TIMEOUT)


@dataclass(frozen=True, repr=False, slots=True)
class Endpoint:
    pid: int
    name: bytes

    def __post_init__(self) -> None:
        require(0 < self.pid < 2**31 and len(self.name) == 16)

    @property
    def address(self) -> bytes:
        return b"\0loushang.service.activity.1." + self.name.hex().encode()

    def encode(self) -> bytes:
        return self.pid.to_bytes(4, "big") + self.name


@dataclass(frozen=True, repr=False, slots=True)
class Introduction:
    endpoint: Endpoint
    value: bytes

    def encode(self) -> bytes:
        require(len(self.value) == 32)
        return self.endpoint.encode() + self.value

    @classmethod
    def parse(cls, data: bytes) -> Introduction:
        require(len(data) == 52)
        return cls(Endpoint(int.from_bytes(data[:4], "big"), data[4:20]), data[20:])
