"""Compatibility exports for existing callers."""

from loushang.plugin.artifacts.packages.manifest import (
    InertPluginFileManifest,
    PluginManifestError,
    PluginManifestParser,
)

__all__ = ["InertPluginFileManifest", "PluginManifestError", "PluginManifestParser"]
