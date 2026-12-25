"""Compatibility exports for existing callers."""

from loushang.plugin.artifacts.packages.spec import (
    PluginPackageArtifact,
    PluginPackageSpec,
)
from loushang.plugin.authoring.compiler import (
    compile_resource_artifacts as compile_resource_artifacts,
)
from loushang.plugin.authoring.compiler import package

__all__ = ["PluginPackageArtifact", "PluginPackageSpec", "package"]
