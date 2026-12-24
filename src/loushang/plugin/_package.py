"""Compatibility exports for existing callers."""

from loushang.plugin.offline.package import (
    PluginPackageArtifact,
    PluginPackageSpec,
    package,
)
from loushang.plugin.offline.package import (
    compile_resource_artifacts as compile_resource_artifacts,
)

__all__ = ["PluginPackageArtifact", "PluginPackageSpec", "package"]
