"""AI message operations for the original delegated Session history proof."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Sequence
from hashlib import sha256

from loushang.ai.context import (
    MessagePairingError,
    strict_message_pairing_preserves_history,
)
from loushang.ai.json_codec import deserialize_message, serialize_message
from loushang.ai.types import Message


def delegated_message_digest(
    messages: Iterable[Message], *, canonical: Callable[[object], str]
) -> str:
    payload = canonical([serialize_message(message) for message in messages])
    return sha256(payload.encode()).hexdigest()


def detach_delegated_message(
    message: Message, *, canonical: Callable[[object], str]
) -> Message:
    return deserialize_message(json.loads(canonical(serialize_message(message))))


def require_strict_delegated_history(
    messages: Sequence[object], *, repair_error: Callable[[], ValueError]
) -> None:
    try:
        unchanged = strict_message_pairing_preserves_history(messages)
    except MessagePairingError as error:
        raise repair_error() from error
    if not unchanged:
        raise repair_error()
