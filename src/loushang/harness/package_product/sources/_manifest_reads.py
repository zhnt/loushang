"""Reuse only inert parsing during one synchronous fenced catalog assembly."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from threading import local

from loushang.harness.plugin_management.package_product import (
    PackageProductSelectedRootSnapshotV1,
)
from loushang.harness.resources.plugins.manifest import (
    InertPluginFileManifest,
    PluginManifestParser,
)

_Files = tuple[tuple[str, bytes], ...]


@dataclass(frozen=True, slots=True)
class _Parsed:
    root: PackageProductSelectedRootSnapshotV1
    files: _Files
    path: str
    manifest: InertPluginFileManifest

    def independent_value(self) -> InertPluginFileManifest:
        # The parser freezes JSON recursively. Only these mapping proxies can
        # be shared. Never expose the reference records used for comparison.
        frozen = {id(self.manifest.metadata): self.manifest.metadata}
        for item in self.manifest.contribution_index.items:
            frozen[id(item.configuration)] = item.configuration
        return deepcopy(self.manifest, frozen)


# Retention limits only. Larger captures still go through the original parser.
_MAX_ROOTS = 8
_MAX_BYTES_PER_ROOT = 1024 * 1024


class _Reads(local):
    current: dict[int, _Parsed] | None = None


_reads = _Reads()


@contextmanager
def catalog_manifest_reads() -> Iterator[None]:
    """Keep nested synchronous assemblies separate, including on failure."""
    previous = _reads.current
    _reads.current = {}
    try:
        yield
    finally:
        _reads.current = previous


def _retainable(files: _Files) -> bool:
    if type(files) is not tuple or len(files) > 64:
        return False
    total = 0
    for pair in files:
        if (type(pair) is not tuple or len(pair) != 2
                or type(pair[0]) is not str or type(pair[1]) is not bytes):
            return False
        total += len(pair[1])
    return total <= _MAX_BYTES_PER_ROOT


def parse_selected_files(
    root: PackageProductSelectedRootSnapshotV1, files: _Files, path: str,
) -> InertPluginFileManifest:
    """Match exact immutable inputs, never a caller's claimed digest or manifest."""
    scope = _reads.current
    if scope is not None:
        last = scope.get(id(root))
        if (last is not None and last.root is root and last.files is files
                and type(path) is str and last.path == path):
            return last.independent_value()
        scope.pop(id(root), None)

    parsed = PluginManifestParser().parse_file_set(dict(files), manifest_logical_path=path)
    if scope is None or type(path) is not str or not _retainable(files):
        return parsed
    entry = _Parsed(root, files, path, parsed)
    result = entry.independent_value()
    if len(scope) >= _MAX_ROOTS:
        del scope[next(iter(scope))]
    scope[id(root)] = entry
    return result
