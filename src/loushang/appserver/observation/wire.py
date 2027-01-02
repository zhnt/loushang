"""Closed pull protocol on a private, single-recipient process channel."""

from __future__ import annotations

from ..protocol import InvalidAppMessageError

HELLO = b"loushang.mux-observation/v1"
MAX_PAYLOAD = 544
TIMEOUT = 5.0
_RECEIPT = 16
_PREFIX = 1 + _RECEIPT
_MAX_MEMBERS = 64
_WIDTH = 8


def ready(receipt: bytes) -> bytes:
    return b"H" + receipt


def parse_ready(payload: bytes) -> bytes:
    if len(payload) != _PREFIX or payload[:1] != b"H":
        raise InvalidAppMessageError()
    return payload[1:]


def request(receipt: bytes) -> bytes:
    return b"R" + receipt


def _validate(values: tuple[int, ...], previous: tuple[int, ...] | None) -> None:
    if (
        type(values) is not tuple or len(values) > _MAX_MEMBERS
        or any(type(value) is not int or not 0 <= value < 2**64 for value in values)
        or previous is not None and (
            len(values) != len(previous)
            or any(new < old for new, old in zip(values, previous, strict=True))
        )
    ):
        raise InvalidAppMessageError()


def data(
    receipt: bytes, values: tuple[int, ...], previous: tuple[int, ...] | None,
) -> bytes:
    _validate(values, previous)
    return b"D" + receipt + b"".join(value.to_bytes(_WIDTH, "big") for value in values)


def parse_data(
    payload: bytes, previous: tuple[int, ...] | None,
) -> tuple[bytes, tuple[int, ...]]:
    if len(payload) < _PREFIX or payload[:1] != b"D" or (len(payload) - _PREFIX) % _WIDTH:
        raise InvalidAppMessageError()
    values = tuple(
        int.from_bytes(payload[i:i + _WIDTH], "big")
        for i in range(_PREFIX, len(payload), _WIDTH)
    )
    _validate(values, previous)
    return payload[1:_PREFIX], values
