"""The admitted workspace paths and live default for a hosted Session."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, init=False, repr=False, eq=False)
class HostedWorkspace:
    __slots__ = ()

    cwd: Path
    anchor: Path
    legacy_plugin_origin: Path | None
    project_cwd: Path | None
    roots: tuple[Path, ...]
    private_roots: tuple[Path, ...]
    current_roots: Callable[[], tuple[Path, ...]]
    current_default: Callable[[], Path | None]

    def available_cwd(self) -> Path:
        return self.current_default() or self.anchor
