"""Retain partial progress for the original preparation and its temporary roots."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, Protocol, TypeVar

from loushang.harness.session._cleanup import ExplicitTemporaryDirectory


class _PreparedStartupPlugin(Protocol):
    state_cleanup: Callable[[], None] | None
    private_state_cleanup: Callable[[], None] | None

    def close(self) -> None: ...


_PreparationT = TypeVar("_PreparationT", bound=_PreparedStartupPlugin)


@dataclass(slots=True)
class PreparationRootCustody(Generic[_PreparationT]):
    """One partial-progress authority for a preparation and its two roots."""

    state_root: ExplicitTemporaryDirectory | None = None
    private_root: ExplicitTemporaryDirectory | None = None
    preparation: _PreparationT | None = None
    started: bool = False

    def begin_once(self, message: str) -> None:
        if self.started:
            raise RuntimeError(message)
        self.started = True

    def prepare_roots(
        self,
        *,
        state_prefix: str | None,
        private_prefix: str | None,
        persistent_root: Callable[[], Path],
    ) -> Path:
        self.state_root = (
            ExplicitTemporaryDirectory(prefix=state_prefix) if state_prefix is not None else None
        )
        self.private_root = (
            ExplicitTemporaryDirectory(prefix=private_prefix)
            if private_prefix is not None
            else None
        )
        return (
            Path(self.state_root.name)
            if self.state_root is not None
            else persistent_root()
        )

    def attach_cleanup(self, preparation: _PreparationT) -> None:
        preparation.state_cleanup = self.state_cleanup
        preparation.private_state_cleanup = self.private_cleanup

    @property
    def state_cleanup(self) -> Callable[[], None] | None:
        return self.state_root.cleanup if self.state_root is not None else None

    @property
    def private_cleanup(self) -> Callable[[], None] | None:
        return self.private_root.cleanup if self.private_root is not None else None

    def cleanup_preparation_sequentially(self) -> None:
        if self.preparation is not None:
            self.preparation.close()
        self.cleanup_roots_sequentially()

    def cleanup_roots_sequentially(self) -> None:
        if self.state_root is not None:
            self.state_root.cleanup()
        if self.private_root is not None:
            self.private_root.cleanup()
