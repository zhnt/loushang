from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from types import MappingProxyType
from typing import Literal

from loushang.plugin.protocol.declarations import (
    PluginContributionIndex,
    PluginDeclarationCodecError,
)
from loushang.plugin.protocol.engine import inspect_plugin_engine_contract


@dataclass(frozen=True)
class PluginManifest:
    name: str
    root: Path
    version: str | None = None
    enabled: bool = True
    package_root: Path | None = None
    metadata: Mapping[str, object] | None = None


@dataclass(frozen=True)
class PluginSource:
    path: Path | None = None
    url: str | None = None
    kind: Literal["local", "remote"] = "local"
    enabled: bool = True


@dataclass(frozen=True)
class ResolvedPluginPackage:
    """Canonical inert descriptor produced by the manifest parser."""

    root: Path
    package_root: Path
    manifest: PluginManifest
    source: PluginSource
    manifest_path: Path | None = None
    manifest_digest: str | None = None
    package_root_relative: Path = Path(".")
    root_identity: tuple[int, int] | None = None
    package_root_identity: tuple[int, int] | None = None
    contribution_index: PluginContributionIndex = field(
        default_factory=PluginContributionIndex
    )


class PluginManifestError(ValueError):
    """Structured failure emitted by the canonical Plugin manifest parser."""

    def __init__(self, message: str, *, code: str, path: Path) -> None:
        super().__init__(message)
        self.code = code
        self.path = path


@dataclass(frozen=True, slots=True)
class InertPluginFileManifest:
    """Parsed Plugin metadata over a verified files-only tree, with no host path."""

    root_relative_path: PurePosixPath
    package_root_relative_path: PurePosixPath
    name: str
    version: str
    enabled: bool
    metadata: Mapping[str, object]
    contribution_index: PluginContributionIndex
    manifest_digest: str


def require_engine_contract(
    payload: Mapping[object, object],
    *,
    path: Path,
    contribution_index: PluginContributionIndex | None = None,
) -> None:
    _contract, diagnostics = inspect_plugin_engine_contract(
        payload,
        contribution_index=contribution_index,
    )
    if diagnostics:
        diagnostic = diagnostics[0]
        raise PluginManifestError(
            f"{diagnostic.message}: {path}",
            code=diagnostic.code,
            path=path,
        )


def package_root_value(payload: Mapping[str, object], *, manifest_path: Path) -> object:
    camel_present = "packageRoot" in payload
    snake_present = "package_root" in payload
    if (
        camel_present
        and snake_present
        and payload["packageRoot"] != payload["package_root"]
    ):
        raise PluginManifestError(
            "Plugin packageRoot aliases must have the same value",
            code="invalid_plugin_manifest",
            path=manifest_path,
        )
    return payload["packageRoot"] if camel_present else payload.get("package_root", ".")


def enabled_value(
    payload: Mapping[str, object],
    manifest_path: Path,
) -> bool:
    value = payload.get("enabled", True)
    if not isinstance(value, bool):
        raise PluginManifestError(
            f"Plugin enabled must be a boolean: {manifest_path}",
            code="invalid_plugin_manifest",
            path=manifest_path,
        )
    return value


def manifest_string(
    payload: Mapping[str, object],
    field: str,
    manifest_path: Path,
    *,
    default: str | None,
) -> str | None:
    if field not in payload:
        return default
    value = payload[field]
    if not isinstance(value, str):
        raise PluginManifestError(
            f"Plugin {field} must be a non-empty string: {manifest_path}",
            code="invalid_plugin_manifest",
            path=manifest_path,
        )
    normalized = value.strip()
    if not normalized:
        raise PluginManifestError(
            f"Plugin {field} must be a non-empty string: {manifest_path}",
            code="invalid_plugin_manifest",
            path=manifest_path,
        )
    return normalized


def canonical_metadata(
    payload: Mapping[str, object],
    *,
    name: str,
    version: str | None,
) -> Mapping[str, object]:
    normalized = dict(payload)
    if "name" in normalized:
        normalized["name"] = name
    if "version" in normalized:
        normalized["version"] = version
    if "package_root" in normalized:
        alias = normalized.pop("package_root")
        normalized.setdefault("packageRoot", alias)
    return _freeze_mapping(normalized)


def decode_contribution_index(
    payload: Mapping[str, object], *, manifest_path: Path
) -> PluginContributionIndex:
    value = payload.get("contributionIndex")
    if value is None:
        return PluginContributionIndex()
    try:
        index = PluginContributionIndex.from_dict(value)
    except PluginDeclarationCodecError as exc:
        raise PluginManifestError(
            f"Invalid Plugin contribution index: {manifest_path}: {exc}",
            code=exc.code,
            path=manifest_path,
        ) from exc
    except (TypeError, ValueError) as exc:
        raise PluginManifestError(
            f"Invalid Plugin contribution index: {manifest_path}: {exc}",
            code="invalid_plugin_contribution_index",
            path=manifest_path,
        ) from exc
    return index


def _freeze_mapping(value: Mapping[str, object]) -> Mapping[str, object]:
    return MappingProxyType({key: _freeze_value(item) for key, item in value.items()})


def _freeze_value(value: object) -> object:
    if isinstance(value, Mapping):
        return _freeze_mapping(value)
    if isinstance(value, list | tuple):
        return tuple(_freeze_value(item) for item in value)
    return value
