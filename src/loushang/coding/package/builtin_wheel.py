"""Deterministic Product Wheels for Coding's installed first-party Plugins."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.harness.resources.packages.plugin_lifecycle._exact_product_source import (
    ExactProductSourceFiles,
    InstalledProductWheelInventory,
    InstalledProductWheelRecipe,
    InstalledProductWheelSpec,
    product_wheel_metadata,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)

_PACKAGE_NAME = "coding_base"
_MAX_MEMBER_BYTES = 256 * 1024
_MAX_WHEEL_BYTES = 2 * 1024 * 1024
_MEMBERS = (
    "__init__.py",
    "declarations/plugin.json",
    "plugin.json",
    "prompts/standard.md",
    "skills/standard/SKILL.md",
)
_CAPABILITY_MEMBERS = (
    "__init__.py",
    "declarations/tools.json",
    "definition.py",
    "plugin.json",
)


@compatibility_record
class _BuiltinWheelSpec(InstalledProductWheelSpec):
    version = "1"


_BASE_SPEC = _BuiltinWheelSpec("coding.base", _PACKAGE_NAME, _MEMBERS)
CODING_BASE_PRODUCT_WHEEL_FILENAME = _BASE_SPEC.filename
_CAPABILITY_SPECS = {
    "coding.arch.default": _BuiltinWheelSpec(
        "coding.arch.default", "coding_arch_default", _CAPABILITY_MEMBERS
    ),
    "coding.lsp.default": _BuiltinWheelSpec(
        "coding.lsp.default", "coding_lsp_default", _CAPABILITY_MEMBERS
    ),
}


@dataclass(frozen=True, slots=True)
class CodingBaseProductWheelArtifactV1:
    path: Path
    artifact_digest: str
    byte_count: int


@dataclass(frozen=True, slots=True)
class CodingCapabilityProductWheelArtifactV1:
    plugin_id: str
    path: Path
    artifact_digest: str
    byte_count: int


# Exact v1 variants published by the provider declaration refactor in a06aec91e.
# Fresh publication uses the original v1 files. Reopen retains the digest already
# selected by the workspace's Product.
_product_source_files = ExactProductSourceFiles(
    "Coding",
    lambda: _MAX_WHEEL_BYTES,
    retained_identities={
        _CAPABILITY_SPECS["coding.arch.default"].filename: (
            5524, "539a12e96cb39388c6e30aa3fe0d8cc5c451973cb84f4a58a266a88a55706c87"
        ),
        _CAPABILITY_SPECS["coding.lsp.default"].filename: (
            5536, "30563a8c46adac6a6ede97108ccf79009d1bbbc0a75200bd044951187b1a11e5"
        ),
    },
)


_PRODUCT_WHEEL_RECIPE = InstalledProductWheelRecipe(
    module_file=lambda: __file__,
    package_directory="../_plugins",
    metadata_version="2.1",
    wheel_metadata=product_wheel_metadata("loushang-coding-product"),
    maximum_member_bytes=lambda: _MAX_MEMBER_BYTES,
)

_INSTALLED_WHEELS = InstalledProductWheelInventory(
    files=_product_source_files,
    recipe=_PRODUCT_WHEEL_RECIPE,
    base=_BASE_SPEC,
    capabilities=_CAPABILITY_SPECS,
    product_id="coding",
    trust_class="host-equivalent-local",
)


def build_coding_base_product_wheel() -> bytes:
    """Freeze only the installed Product-owned files into a repeatable Wheel."""

    return _INSTALLED_WHEELS.build_base()


def build_coding_capability_product_wheel(plugin_id: str) -> bytes:
    """Freeze one exact first-party executable Capability package."""
    return _INSTALLED_WHEELS.build_capability(plugin_id)


__all__ = [
    "CODING_BASE_PRODUCT_WHEEL_FILENAME",
    "CodingBaseProductWheelArtifactV1",
    "CodingCapabilityProductWheelArtifactV1",
    "build_coding_base_product_wheel",
    "build_coding_capability_product_wheel",
]
