"""Immutable package files shared by the compiler and directory writer."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PluginPackageArtifact:
    """One canonical package-relative file generated from author intent."""

    path: str
    content: bytes


@dataclass(frozen=True, slots=True)
class PluginPackageSpec:
    """Immutable generated files for one independently selectable Plugin."""

    plugin_id: str
    version: str
    artifacts: tuple[PluginPackageArtifact, ...]

    def read(self, path: str) -> bytes:
        matches = tuple(item.content for item in self.artifacts if item.path == path)
        if len(matches) != 1:
            raise KeyError(path)
        return matches[0]
