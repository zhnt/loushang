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


class _Reads(local):
    current: _Parsed | None


_reads = _Reads()


@contextmanager
def catalog_manifest_reads() -> Iterator[None]:
    """Keep nested synchronous assemblies separate, including on failure."""
    outer = hasattr(_reads, "current")
    previous = getattr(_reads, "current", None)
    _reads.current = None
    try:
        yield
    finally:
        if outer:
            _reads.current = previous
        else:
            del _reads.current


def parse_selected_files(
    root: PackageProductSelectedRootSnapshotV1, files: _Files, path: str,
) -> InertPluginFileManifest:
    """Match exact immutable inputs, never a caller's claimed digest or manifest."""
    if not hasattr(_reads, "current"):
        return PluginManifestParser().parse_file_set(dict(files), manifest_logical_path=path)
    last = _reads.current
    if (last is not None and last.root is root and last.files is files
            and type(path) is str and last.path == path):
        return last.independent_value()

    _reads.current = None
    parsed = PluginManifestParser().parse_file_set(dict(files), manifest_logical_path=path)
    if type(path) is not str or type(files) is not tuple or not all(
        type(pair) is tuple and type(pair[0]) is str and type(pair[1]) is bytes
        for pair in files
    ):
        return parsed
    entry = _Parsed(root, files, path, parsed)
    result = entry.independent_value()
    _reads.current = entry
    return result
