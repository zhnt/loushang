"""Deterministic Product Wheels for Coding's installed first-party Plugins."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.harness.resources.packages.plugin_lifecycle._exact_product_source import (
    ExactProductSourceFiles,
    InstalledProductWheelRecipe,
    _ExactWheelSourceOperation,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWheelBindingV1,
    PackageProductLocalWheelPolicy,
)

CODING_BASE_PRODUCT_WHEEL_FILENAME = "coding_base-1-py3-none-any.whl"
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


@dataclass(frozen=True, slots=True)
class _BuiltinWheelSpec:
    plugin_id: str
    package_name: str
    members: tuple[str, ...]

    @property
    def filename(self) -> str:
        return f"{self.package_name}-1-py3-none-any.whl"

    @property
    def dist_info(self) -> str:
        return f"{self.package_name}-1.dist-info"

    @property
    def distribution_name(self) -> str:
        return self.package_name.replace("_", "-")

    def bind(
        self,
        artifact: CodingBaseProductWheelArtifactV1 | CodingCapabilityProductWheelArtifactV1,
        *,
        source_root: Path | None = None,
    ) -> PackageProductLocalWheelBindingV1:
        return _product_source_files.bind_installed_wheel(
            self, artifact, source_root=source_root, version="1",
            trust_class="host-equivalent-local",
            label="base" if source_root is None else "Capability",
        )



_BASE_SPEC = _BuiltinWheelSpec("coding.base", _PACKAGE_NAME, _MEMBERS)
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


def _access_base_wheel(
    source_root: Path, operation: _ExactWheelSourceOperation
) -> CodingBaseProductWheelArtifactV1:
    return CodingBaseProductWheelArtifactV1(*_product_source_files.access_installed_wheel(
        source_root, _BASE_SPEC, recipe=_PRODUCT_WHEEL_RECIPE, operation=operation, label="base"
    ))


def _access_capability_wheels(
    source_root: Path, operation: _ExactWheelSourceOperation
) -> tuple[CodingCapabilityProductWheelArtifactV1, ...]:
    return tuple(
        CodingCapabilityProductWheelArtifactV1(
            plugin_id, *_product_source_files.access_installed_wheel(
                source_root, spec, recipe=_PRODUCT_WHEEL_RECIPE,
                operation=operation, label="Capability",
            )
        )
        for plugin_id, spec in _CAPABILITY_SPECS.items()
    )


def coding_base_product_local_wheel_policy(
    artifact: CodingBaseProductWheelArtifactV1,
    *,
    project_scope_id: str,
    resolution_environment_fingerprint: str,
    policy_revision: str,
    quota_profile_revision: str,
    authority_id: str,
) -> PackageProductLocalWheelPolicy:
    """Pin the installed base artifact to the Product's explicit Source policy."""

    if not isinstance(artifact, CodingBaseProductWheelArtifactV1):
        raise ValueError("Coding base Product Wheel evidence is invalid")
    binding = _BASE_SPEC.bind(artifact)
    return PackageProductLocalWheelPolicy(
        product_id="coding",
        project_scope_id=project_scope_id,
        source_root=artifact.path.parent,
        bindings=(binding,),
        policy_revision=policy_revision,
        quota_profile_revision=quota_profile_revision,
        resolution_environment_fingerprint=resolution_environment_fingerprint,
        authority_id=authority_id,
    )


def coding_builtin_product_local_wheel_policy(
    base: CodingBaseProductWheelArtifactV1,
    capabilities: tuple[CodingCapabilityProductWheelArtifactV1, ...],
    *,
    project_scope_id: str,
    resolution_environment_fingerprint: str,
    policy_revision: str,
    quota_profile_revision: str,
    authority_id: str,
) -> PackageProductLocalWheelPolicy:
    """Pin all three inventoried first-party Coding Plugin Sources together."""

    base_policy = coding_base_product_local_wheel_policy(
        base,
        project_scope_id=project_scope_id,
        resolution_environment_fingerprint=resolution_environment_fingerprint,
        policy_revision=policy_revision,
        quota_profile_revision=quota_profile_revision,
        authority_id=authority_id,
    )
    if (
        not isinstance(capabilities, tuple)
        or any(
            not isinstance(item, CodingCapabilityProductWheelArtifactV1)
            for item in capabilities
        )
        or tuple(item.plugin_id for item in capabilities) != tuple(_CAPABILITY_SPECS)
    ):
        raise ValueError("Coding Capability Product Wheel set is incomplete")
    return base_policy.extend_bindings(
        _CAPABILITY_SPECS[artifact.plugin_id].bind(artifact, source_root=base_policy.source_root)
        for artifact in capabilities
    )


def prepare_posix_coding_base_product_wheel(
    source_root: Path,
) -> CodingBaseProductWheelArtifactV1:
    """Publish exact installed bytes in a private Product Source root once."""

    return _access_base_wheel(source_root, operation=_publish_posix_product_wheel)


def prepare_posix_coding_capability_product_wheels(
    source_root: Path,
) -> tuple[CodingCapabilityProductWheelArtifactV1, ...]:
    """Publish the exact checked-in LSP and Arch packages into Product Source."""

    return _access_capability_wheels(
        source_root, operation=_publish_posix_product_wheel
    )


def inspect_posix_coding_base_product_wheel(
    source_root: Path,
) -> CodingBaseProductWheelArtifactV1:
    """Verify an already published built-in Wheel without publishing it."""

    return _access_base_wheel(source_root, operation=_inspect_posix_product_wheel)


def inspect_posix_coding_capability_product_wheels(
    source_root: Path,
) -> tuple[CodingCapabilityProductWheelArtifactV1, ...]:
    """Verify all first-party Capability Sources without creating files."""

    return _access_capability_wheels(
        source_root, operation=_inspect_posix_product_wheel
    )


def prepare_windows_coding_base_product_wheel(
    source_root: Path,
) -> CodingBaseProductWheelArtifactV1:
    """Publish exact installed base bytes under the private Windows Source."""

    return _access_base_wheel(source_root, operation=_publish_windows_product_wheel)


def prepare_windows_coding_capability_product_wheels(
    source_root: Path,
) -> tuple[CodingCapabilityProductWheelArtifactV1, ...]:
    """Publish exact first-party Capability bytes under the Windows Source."""

    return _access_capability_wheels(
        source_root, operation=_publish_windows_product_wheel
    )


def inspect_windows_coding_base_product_wheel(
    source_root: Path,
) -> CodingBaseProductWheelArtifactV1:
    return _access_base_wheel(source_root, operation=_inspect_windows_product_wheel)


def inspect_windows_coding_capability_product_wheels(
    source_root: Path,
) -> tuple[CodingCapabilityProductWheelArtifactV1, ...]:
    return _access_capability_wheels(
        source_root, operation=_inspect_windows_product_wheel
    )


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
_inspect_windows_product_wheel = _product_source_files.inspect_windows
_publish_windows_product_wheel = _product_source_files.publish_windows
_inspect_posix_product_wheel = _product_source_files.inspect_posix
_publish_posix_product_wheel = _product_source_files.publish_posix


_PRODUCT_WHEEL_RECIPE = InstalledProductWheelRecipe(
    module_file=lambda: __file__,
    package_directory="../_plugins",
    version="1",
    metadata_version="2.1",
    wheel_metadata=(
        b"Wheel-Version: 1.0\n"
        b"Generator: loushang-coding-product\n"
        b"Root-Is-Purelib: true\n"
        b"Tag: py3-none-any\n\n"
    ),
    maximum_member_bytes=lambda: _MAX_MEMBER_BYTES,
)


def build_coding_base_product_wheel() -> bytes:
    """Freeze only the installed Product-owned files into a repeatable Wheel."""

    return _product_source_files.build_installed_wheel(_BASE_SPEC, recipe=_PRODUCT_WHEEL_RECIPE)


def build_coding_capability_product_wheel(plugin_id: str) -> bytes:
    """Freeze one exact first-party executable Capability package."""
    spec = _capability_wheel_spec(plugin_id)
    return _product_source_files.build_installed_wheel(spec, recipe=_PRODUCT_WHEEL_RECIPE)


def _capability_wheel_spec(plugin_id: str) -> _BuiltinWheelSpec:
    try:
        return _CAPABILITY_SPECS[plugin_id]
    except (KeyError, TypeError) as exc:
        raise ValueError("Unknown Coding Capability Product Plugin") from exc


def _matches_installed_coding_wheel(plugin_id: str, artifact_digest: str) -> bool:
    spec = _BASE_SPEC if plugin_id == _BASE_SPEC.plugin_id else _capability_wheel_spec(plugin_id)
    return _product_source_files.matches_installed_wheel_digest(
        spec, artifact_digest, recipe=_PRODUCT_WHEEL_RECIPE
    )


def _read_member(root: Path, relative: str) -> bytes:
    return _product_source_files.read_installed_member(
        root, relative, maximum_bytes=lambda: _MAX_MEMBER_BYTES
    )


__all__ = [
    "CODING_BASE_PRODUCT_WHEEL_FILENAME",
    "CodingBaseProductWheelArtifactV1",
    "CodingCapabilityProductWheelArtifactV1",
    "build_coding_base_product_wheel",
    "build_coding_capability_product_wheel",
    "coding_base_product_local_wheel_policy",
    "coding_builtin_product_local_wheel_policy",
    "prepare_posix_coding_base_product_wheel",
    "prepare_posix_coding_capability_product_wheels",
    "prepare_windows_coding_base_product_wheel",
    "prepare_windows_coding_capability_product_wheels",
    "inspect_posix_coding_base_product_wheel",
    "inspect_posix_coding_capability_product_wheels",
    "inspect_windows_coding_base_product_wheel",
    "inspect_windows_coding_capability_product_wheels",
]
