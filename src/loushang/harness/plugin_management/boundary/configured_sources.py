"""Product configured Plugin Sources projected into the management read model."""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Literal, Protocol, runtime_checkable

from loushang.harness.plugin_management.boundary.application import (
    PluginManagementSourceRecordV1,
    PluginManagementSourceSnapshotV1,
)
from loushang.harness.plugin_management.model.records import PluginInstallationKeyV1
from loushang.harness.resources.plugins import (
    PluginResolutionAuthority,
    PluginSource,
    is_remote_plugin_source,
    remote_plugin_name,
)
from loushang.harness.resources.plugins._strict_json import StrictPluginJsonCodec
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


class ConfiguredPluginSourceIdentityConflict(ValueError):
    def __init__(self, plugin_id: str) -> None:
        super().__init__(f"multiple configured Plugin Sources resolve to {plugin_id}")
        self.plugin_id = plugin_id


@dataclass(frozen=True, slots=True)
class ConfiguredPluginSourceProfile:
    """The Product supplied identity, root and current configured sources."""

    product_id: str
    installation_scope: Literal["process", "tenant", "workspace"]
    scope_id: str
    workspace_root: Path
    source_strings: tuple[str, ...]
    owner_revision_namespace: str

    def __post_init__(self) -> None:
        for value, name in (
            (self.product_id, "Product id"),
            (self.scope_id, "scope id"),
            (self.owner_revision_namespace, "Configured Source revision namespace"),
        ):
            if not isinstance(value, str) or not value:
                raise ValueError(f"{name} must be non-empty")
        if self.installation_scope not in {"process", "tenant", "workspace"}:
            raise ValueError("Unsupported Plugin Installation scope")
        if (
            not isinstance(self.workspace_root, Path)
            or not self.workspace_root.is_absolute()
        ):
            raise ValueError("Configured Source workspace root must be absolute")
        if not isinstance(self.source_strings, tuple) or any(
            not isinstance(value, str) or not value for value in self.source_strings
        ):
            raise ValueError("Configured Plugin Sources must be non-empty strings")


class ConfiguredPluginSourceProjection:
    """Read one settings snapshot and project its Sources for management."""

    __slots__ = ()
    settings_manager: object | None
    scope_id: str
    workspace_root: Path
    _product_id: ClassVar[str]
    _installation_scope: ClassVar[Literal["process", "tenant", "workspace"]]
    _owner_revision_namespace: ClassVar[str]
    _settings_port: ClassVar[type]

    @staticmethod
    def _source_error(message: str, reason: str) -> Exception:
        raise NotImplementedError

    def snapshot(self) -> PluginManagementSourceSnapshotV1:
        profile = ConfiguredPluginSourceProfile(
            product_id=self._product_id,
            installation_scope=self._installation_scope,
            scope_id=self.scope_id,
            workspace_root=self.workspace_root,
            source_strings=self._configured_sources(),
            owner_revision_namespace=self._owner_revision_namespace,
        )
        try:
            return project_configured_plugin_sources(profile)
        except ConfiguredPluginSourceIdentityConflict as exc:
            raise self._source_error(str(exc), "source_identity_conflict") from exc

    def _configured_sources(self) -> tuple[str, ...]:
        manager = self.settings_manager
        if manager is None:
            return ()
        if not isinstance(manager, self._settings_port):
            raise self._source_error(
                "configured Plugin Source settings owner is invalid", "sources_owner_invalid"
            )
        settings = getattr(manager, "get_settings")()
        return configured_plugin_strings(
            getattr(settings, "plugin_sources", None),
            invalid=lambda: self._source_error(
                "configured Plugin Sources are invalid", "sources_invalid"
            ),
        )


class CodingPluginManagementCliError(RuntimeError):
    """Stable Product failure while projecting configured Plugin Sources."""

    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@runtime_checkable
class CodingConfiguredPluginSourceSettingsPort(Protocol):
    """Coding settings owner used only to capture the current Source list."""

    def get_settings(self) -> object: ...


@dataclass(frozen=True, slots=True)
class CodingConfiguredPluginSourceProjection(ConfiguredPluginSourceProjection):
    settings_manager: object | None
    scope_id: str
    workspace_root: Path

    _product_id = "coding"
    _installation_scope = "workspace"
    _owner_revision_namespace = "coding-settings"
    _settings_port = CodingConfiguredPluginSourceSettingsPort
    @staticmethod
    def _source_error(message: str, reason: str) -> CodingPluginManagementCliError:
        return CodingPluginManagementCliError(message, code=f"coding_plugin_{reason}")


_seen_coding_source_types: set[int] = set()
for _source_type in (
    CodingPluginManagementCliError,
    CodingConfiguredPluginSourceSettingsPort,
    CodingConfiguredPluginSourceProjection,
):
    _restore_identity(
        _source_type, __name__, "loushang.coding.plugin_management_cli", _seen_coding_source_types,
    )


def resolve_configured_plugin_local_path(
    source: str,
    cwd: str | Path,
    *,
    settings_manager: object | None = None,
) -> Path:
    """Resolve local input against its declaring settings layer or the workspace."""
    path = Path(source).expanduser()
    if path.is_absolute():
        return path.resolve()
    base = None
    if settings_manager is not None:
        # Session-relative paths are anchored at the workspace. Project and
        # global paths use the root of the settings file that declared them.
        for getter_name, base_name in (
            ("get_session_settings", None),
            ("get_project_settings", "project_base_dir"),
            ("get_global_settings", "global_base_dir"),
        ):
            getter = getattr(settings_manager, getter_name, None)
            patch = getter() if callable(getter) else None
            if not isinstance(patch, Mapping):
                continue
            values = patch.get("plugin_sources")
            if not isinstance(values, list | tuple) or source not in values:
                continue
            root = getattr(settings_manager, base_name, None) if base_name is not None else None
            if root is not None:
                base = Path(root).expanduser().resolve()
            break
    return ((base or Path(cwd)) / path).expanduser().resolve()


def configured_plugin_strings(
    raw: object,
    *,
    invalid: Callable[[], Exception],
    trim: bool = False,
) -> tuple[str, ...]:
    """Validate a settings list with the caller's whitespace contract."""
    if not isinstance(raw, (list, tuple)):
        raise invalid()
    result: list[str] = []
    for item in raw:
        if not isinstance(item, str):
            raise invalid()
        value = item.strip() if trim else item
        if not value:
            raise invalid()
        result.append(value)
    return tuple(result)


def read_configured_plugin_selection(
    settings_manager: object | None,
    *,
    cwd: str | Path,
    invalid: Callable[[str], Exception],
) -> tuple[tuple[str, ...], frozenset[str]]:
    """Resolve ordered source input and disabled ids from one settings snapshot."""
    get_settings = getattr(settings_manager, "get_settings", None)
    if not callable(get_settings):
        return (), frozenset()
    settings = get_settings()
    raw_sources = getattr(settings, "plugin_sources", ())
    raw_disabled = getattr(settings, "disabled_plugins", ())
    sources = configured_plugin_strings(
        raw_sources, trim=True, invalid=lambda: invalid("plugin_sources_invalid")
    )
    disabled = configured_plugin_strings(
        raw_disabled, trim=True, invalid=lambda: invalid("disabled_plugins_invalid")
    )
    resolved = dict.fromkeys(
        source
        if is_remote_plugin_source(source)
        else str(
            resolve_configured_plugin_local_path(
                source, cwd, settings_manager=settings_manager
            )
        )
        for source in sources
    )
    return tuple(resolved), frozenset(disabled)


def project_configured_plugin_sources(
    profile: ConfiguredPluginSourceProfile,
) -> PluginManagementSourceSnapshotV1:
    """Inspect configured Sources without publishing or modifying owner state."""

    raw_sources = tuple(sorted(set(profile.source_strings)))
    authority = PluginResolutionAuthority()
    records: dict[PluginInstallationKeyV1, PluginManagementSourceRecordV1] = {}
    for raw_source in raw_sources:
        remote = is_remote_plugin_source(raw_source)
        local_path: Path | None = None
        if remote:
            source = PluginSource(url=raw_source, kind="remote")
            location = raw_source
        else:
            local_path = resolve_configured_plugin_local_path(raw_source, profile.workspace_root)
            source = PluginSource(path=local_path)
            location = str(local_path)
        inspection = authority.inspect(source)
        plugin = inspection.plugin
        if plugin is None:
            if remote:
                plugin_id = remote_plugin_name(raw_source)
            else:
                assert local_path is not None
                plugin_id = local_path.name
            availability: Literal["available", "unavailable"] = "unavailable"
            version = None
            manifest_default = None
        else:
            plugin_id = plugin.manifest.name
            availability = "available" if not inspection.diagnostics else "unavailable"
            version = plugin.manifest.version
            manifest_default = plugin.manifest.enabled
        key = PluginInstallationKeyV1(
            product_id=profile.product_id,
            installation_scope=profile.installation_scope,
            scope_id=profile.scope_id,
            plugin_id=plugin_id,
        )
        if key in records:
            raise ConfiguredPluginSourceIdentityConflict(plugin_id)
        records[key] = PluginManagementSourceRecordV1(
            installation_key=key,
            source_identity=(f"remote:{raw_source}" if remote else f"local:{location}"),
            source_kind="remote" if remote else "local",
            availability=availability,
            source_location=location,
            plugin_version=version,
            manifest_enabled_default=manifest_default,
        )
    ordered = tuple(sorted(records.values(), key=lambda item: item.installation_key))
    revision = hashlib.sha256(
        StrictPluginJsonCodec.encode(
            {
                "records": [item.to_dict() for item in ordered],
                "sources": list(raw_sources),
            }
        )
    ).hexdigest()
    return PluginManagementSourceSnapshotV1(
        owner_revision=f"{profile.owner_revision_namespace}:{revision}",
        records=ordered,
    )


__all__ = [
    "ConfiguredPluginSourceIdentityConflict",
    "ConfiguredPluginSourceProfile",
    "project_configured_plugin_sources",
]


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.configured_sources"
)
