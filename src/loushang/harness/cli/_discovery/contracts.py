"""Product operation used after selecting exact local or team bytes."""

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from loushang.harness.host.types import HostActionResult

if TYPE_CHECKING:
    from loushang.harness.cli._discovery.project import Product

BindProject = Callable[[Path], "Product"]
PinnedChange = Callable[[Path, Literal["install", "update"], Path, Callable[[], None], str], HostActionResult]
