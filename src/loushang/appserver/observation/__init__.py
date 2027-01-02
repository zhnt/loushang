"""Revocable local activity views for trusted application consumers."""

from typing import Protocol


class MuxObservationV1(Protocol):
    """Application-loop only. Never transfer to a plugin or remote client."""

    def read(self) -> tuple[int, ...]:
        """Latest observed cursors in fixed member order, not completion facts."""
        ...

    def close(self) -> None:
        """Revoke this grant for all its holders. Safe to repeat."""
        ...
