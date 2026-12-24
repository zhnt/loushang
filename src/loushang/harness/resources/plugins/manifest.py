"""Compatibility exports for existing callers."""

from loushang.plugin.offline.manifest import (
    InertPluginFileManifest,
    PluginManifestError,
    PluginManifestParser,
)

__all__ = ["InertPluginFileManifest", "PluginManifestError", "PluginManifestParser"]
