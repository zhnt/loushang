"""Provider contract for language-extensible import graph extraction."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from loushang.harness.tools.workspace.import_graph.cache import ImportFactCache
from loushang.harness.tools.workspace.import_graph.model import ImportProviderScan


class ImportGraphProvider(Protocol):
    """Extract normalized import facts for one programming language."""

    @property
    def language(self) -> str: ...

    def supports(self, root: Path) -> bool: ...

    def scan(
        self,
        root: Path,
        *,
        package_prefix: str | None = None,
        excludes: tuple[str, ...] = (),
        cache: ImportFactCache | None = None,
        refresh_cache: bool = False,
    ) -> ImportProviderScan: ...


__all__ = ["ImportGraphProvider"]
