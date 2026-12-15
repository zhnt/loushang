"""Private adaptation between raw command chunks and tool preview callbacks."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from loushang.harness.tools.execution import ToolUpdateCallback


@dataclass(frozen=True, slots=True)
class CommandUpdates:
    preview: ToolUpdateCallback | None
    user: bool = False
    chunk: Callable[[str, str], None] | None = None

    def __call__(self, update: object) -> Awaitable[None] | None:
        return self.preview(update) if self.preview is not None else None
