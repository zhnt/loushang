"""Product operation used after selecting exact local or team bytes."""

from collections.abc import Callable
from pathlib import Path
from typing import Literal

from loushang.harness.host.types import HostActionResult

PinnedChange = Callable[[Path, Literal["install", "update"], Path, Callable[[], None], str], HostActionResult]
