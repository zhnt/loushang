"""Stable settings projection under the original workspace locks."""

from __future__ import annotations

import json
import os
import re
import stat
from collections.abc import Callable, Collection, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Literal, NamedTuple, TypeVar

from loushang.foundation.json import _unique_json_object_hook
from loushang.foundation.windows_private_acl import WindowsPrivateDirectoryAcl
from loushang.harness.config.agent import SettingsManager
from loushang.harness.config.store import _read_stable_json_patch
from loushang.harness.package_product._legacy_runtime import (
    LegacySourceScope,
    LegacySourceSelection,
)
from loushang.harness.resources.packages.plugin_lifecycle.windows_epoch_cutover import (
    _PinnedWindowsAuthority,
)
from loushang.harness.resources.packages.product_pre_b_snapshot import (
    hold_legacy_product_projection_root,
)
from loushang.harness.sdk_surface import _restore_module_identities

RecordT = TypeVar("RecordT")


class _ConfiguredSource(NamedTuple):
    scope: Literal["global", "project"]
    path: str


_LEGACY_SOURCE_SCOPES: tuple[LegacySourceScope, ...] = ("global", "project")
_LEGACY_PACKAGE_FILTER_KEYS = frozenset({"extensions", "skills", "prompts", "themes"})
_SOURCE_PROJECTION_DIGEST = re.compile(r"[0-9a-f]{64}\Z")


def _valid_snapshot_package_source(value: object) -> bool:
    if isinstance(value, str):
        return bool(value)
    if not isinstance(value, dict) or not set(value) <= {
        "source",
        *_LEGACY_PACKAGE_FILTER_KEYS,
    }:
        return False
    source = value.get("source")
    if not isinstance(source, str) or not source:
        return False
    return all(
        isinstance(items, list)
        and all(isinstance(item, str) and item for item in items)
        for key, items in value.items()
        if key in _LEGACY_PACKAGE_FILTER_KEYS
    )


@dataclass(frozen=True)
class _LegacySourceProjection:
    """Keep the original Settings transaction and native projection alive together.

    Policy is data: recognized keys, scope markers and historical wire names.
    Config owns stable reads; native Resources owners create and settle roots.
    """

    product_id: str
    label: str
    source_keys: frozenset[str]
    key_markers: tuple[str, ...]
    projection_name: str
    prefix: str
    maximum_bytes: int
    disabled_setting: str
    configured_source_keys: Collection[str]
    maximum_local_sources: int
    local_builtin_ids: frozenset[str]
    loaded_fields: tuple[str, ...] = ()

    @contextmanager
    def hold(
        self,
        settings_manager: SettingsManager,
        *,
        global_settings_path: Path,
        project_settings_path: Path,
        projection_parent: Path,
    ) -> Iterator[Path]:
        if os.name not in {"posix", "nt"} or (
            os.name == "posix"
            and not all(
                hasattr(os, name) for name in ("O_DIRECTORY", "O_NOFOLLOW", "O_CLOEXEC")
            )
        ):
            raise RuntimeError("Rooted Source projection is unavailable")
        if not isinstance(settings_manager, SettingsManager):
            raise TypeError(f"{self.label} settings manager is required")
        expected_paths = (
            self.require_path(global_settings_path, name="global settings"),
            self.require_path(project_settings_path, name="project settings"),
        )
        if expected_paths[0] == expected_paths[1]:
            raise ValueError(f"{self.label} Source settings scopes overlap")
        parent = self.require_private_parent(projection_parent)
        with settings_manager.transaction():
            observed_paths = (
                settings_manager.global_settings_path,
                settings_manager.project_settings_path,
            )
            if observed_paths != expected_paths:
                raise ValueError(f"{self.label} Source settings paths changed")
            session = settings_manager.get_session_settings()
            if any(self.looks_like_source_key(key) for key in session):
                raise ValueError(
                    f"{self.label} session Source overrides cannot be backed up"
                )
            layers = {}
            for scope, path, patch in (
                ("global", expected_paths[0], settings_manager.get_global_settings()),
                ("project", expected_paths[1], settings_manager.get_project_settings()),
            ):
                present, raw_digest = self.verify_loaded_settings(path, patch)
                if any(
                    self.looks_like_source_key(key) and key not in self.source_keys
                    for key in patch
                ):
                    raise ValueError(
                        f"{self.label} Source settings include an unmapped key"
                    )
                layers[scope] = {
                    "present": present,
                    "rawSha256": raw_digest,
                    "settingsPath": str(path),
                    "sourcePatch": {
                        key: patch[key]
                        for key in sorted(self.source_keys & patch.keys())
                    },
                }
            contents = self.projection_bytes(
                {"productId": self.product_id, "projectionVersion": 1, "scopes": layers}
            )
            with hold_legacy_product_projection_root(
                parent,
                prefix=self.prefix,
                projection_name=self.projection_name,
                projection_label=f"{self.label} Source projection",
                projection_contents=contents,
            ) as source_root:
                yield source_root

    def require_path(self, path: Path, *, name: str) -> Path:
        if not isinstance(path, Path) or not path.is_absolute() or ".." in path.parts:
            raise ValueError(f"{self.label} {name} path is invalid")
        return path

    def require_private_parent(self, path: Path) -> Path:
        parent = self.require_path(path, name="Source projection parent")
        if os.name == "nt":
            with WindowsPrivateDirectoryAcl() as acl:
                root = _PinnedWindowsAuthority.open(parent, read_control=True)
                try:
                    acl.validate(root.descriptor)
                    root.assert_visible()
                finally:
                    root.close()
            return parent
        metadata = parent.lstat()
        getuid = getattr(os, "getuid", None)
        if (
            not stat.S_ISDIR(metadata.st_mode)
            or stat.S_IMODE(metadata.st_mode) & 0o077
            or (callable(getuid) and metadata.st_uid != getuid())
        ):
            raise ValueError(f"{self.label} Source projection parent is not private")
        return parent

    def verify_loaded_settings(
        self, path: Path, loaded_patch: Mapping[str, object]
    ) -> tuple[bool, str | None]:
        present, digest, decoded = self.read_patch(path)
        if decoded != loaded_patch:
            raise ValueError(f"{self.label} Source settings changed after reload")
        return present, digest

    def read_patch(self, path: Path) -> tuple[bool, str | None, dict[str, object]]:
        """Read a settings patch before a Product owner creates its first lock."""

        self.require_path(path, name="settings")
        return _read_stable_json_patch(
            path,
            maximum_bytes=lambda: self.maximum_bytes,
            label=f"{self.label} Source settings",
        )

    def workspace_has_pre_fence_inputs(
        self, paths: tuple[Path, ...], settings_manager: SettingsManager | None
    ) -> bool:
        """Check effective settings before the ordered on-disk source patches."""
        if settings_manager is not None:
            if not isinstance(settings_manager, SettingsManager):
                raise TypeError(f"{self.label} Product settings manager is invalid")
            if self.has_loaded_pre_fence_inputs(settings_manager):
                return True
            paths = (
                *paths,
                *(
                    path
                    for path in (
                        settings_manager.global_settings_path,
                        settings_manager.project_settings_path,
                    )
                    if path is not None
                ),
            )
        return self.has_pre_fence_inputs(*dict.fromkeys(paths))

    def has_loaded_pre_fence_inputs(self, settings_manager: SettingsManager) -> bool:
        settings = settings_manager.get_settings()
        return any(getattr(settings, field) for field in self.loaded_fields)

    def require_fresh_inputs(self, has_legacy_inputs: bool) -> None:
        if has_legacy_inputs:
            raise RuntimeError(
                f"{self.label} pre-B workspace is unsupported; use a fresh workspace"
            )

    def has_pre_fence_inputs(self, *paths: Path) -> bool:
        """Read settings in order and short-circuit on the first legacy input."""
        for path in paths:
            _, _, patch = self.read_patch(path)
            for key in self.source_keys & patch.keys():
                value = patch[key]
                if not isinstance(value, list) or value:
                    return True
        return False

    def classify(
        self,
        projection: object,
    ) -> LegacySourceSelection:
        """Check the frozen settings wire and report its scoped source choices."""
        if not isinstance(projection, dict) or set(projection) != {
            "productId",
            "projectionVersion",
            "scopes",
        }:
            raise ValueError(f"{self.label} Source projection is invalid")
        if (
            projection["productId"] != self.product_id
            or type(projection["projectionVersion"]) is not int
            or projection["projectionVersion"] != 1
        ):
            raise ValueError(f"{self.label} Source projection version is unsupported")
        scopes = projection["scopes"]
        if not isinstance(scopes, dict) or set(scopes) != set(_LEGACY_SOURCE_SCOPES):
            raise ValueError(f"{self.label} Source projection scopes are invalid")

        disabled: list[tuple[LegacySourceScope, str]] = []
        sources: list[str] = []
        for scope in _LEGACY_SOURCE_SCOPES:
            layer = scopes[scope]
            if not isinstance(layer, dict) or set(layer) != {
                "present",
                "rawSha256",
                "settingsPath",
                "sourcePatch",
            }:
                raise ValueError(f"{self.label} Source projection layer is invalid")
            present, digest, path, patch = (
                layer["present"],
                layer["rawSha256"],
                layer["settingsPath"],
                layer["sourcePatch"],
            )
            if (
                type(present) is not bool
                or (
                    present
                    and (
                        not isinstance(digest, str)
                        or not _SOURCE_PROJECTION_DIGEST.fullmatch(digest)
                    )
                )
                or (not present and digest is not None)
                or not isinstance(path, str)
                or not Path(path).is_absolute()
                or ".." in Path(path).parts
                or not isinstance(patch, dict)
                or not set(patch) <= self.source_keys
                or (not present and patch)
                or ("packages" in patch and "package_sources" in patch)
            ):
                raise ValueError(f"{self.label} Source projection layer is invalid")
            for key, value in patch.items():
                if not isinstance(value, list):
                    raise ValueError(f"{self.label} legacy Source setting is invalid")
                if key == self.disabled_setting:
                    if any(not isinstance(item, str) or not item for item in value):
                        raise ValueError(
                            f"{self.label} legacy disabled Plugin is invalid"
                        )
                    if len(value) != len(set(value)):
                        raise ValueError(
                            f"{self.label} legacy disabled Plugin is duplicated"
                        )
                    disabled.extend((scope, item) for item in value)
                elif key in {"packages", "package_sources"}:
                    if any(not _valid_snapshot_package_source(item) for item in value):
                        raise ValueError(
                            f"{self.label} legacy Package Source is invalid"
                        )
                elif any(not isinstance(item, str) or not item for item in value):
                    raise ValueError(f"{self.label} legacy Source setting is invalid")
                if key in self.configured_source_keys and value:
                    sources.append(f"{scope}:{key}")

        return tuple(disabled), tuple(sources)

    def index_configured_local_sources(
        self,
        projection: object,
        identities: tuple[str, ...],
        *,
        required_identity: str | None = None,
        _classified: LegacySourceSelection | None = None,
    ) -> dict[str, _ConfiguredSource]:
        """Index verified Settings entries by their frozen installed identity.

        Review may supply classification already verified for this projection.
        """
        if (
            type(identities) is not tuple
            or not 0 < len(identities) <= self.maximum_local_sources
            or any(
                type(identity) is not str or not identity.startswith("local:/")
                for identity in identities
            )
            or len(identities) != len(set(identities))
            or (required_identity is not None and required_identity not in identities)
        ):
            raise ValueError("Legacy local data Source set is invalid")
        disabled, configured_keys = (
            self.classify(projection) if _classified is None else _classified
        )
        if any(plugin_id not in self.local_builtin_ids for _, plugin_id in disabled):
            raise ValueError("Legacy local data settings need a separate migration")
        assert isinstance(projection, dict)
        scopes = projection["scopes"]
        configured: dict[str, _ConfiguredSource] = {}
        configured_scopes = 0
        for scope in _LEGACY_SOURCE_SCOPES:
            patch = scopes[scope]["sourcePatch"]
            if set(patch) - {self.disabled_setting, "plugin_sources"}:
                raise ValueError("Legacy local data settings need a separate migration")
            if "plugin_sources" not in patch:
                continue
            values = patch["plugin_sources"]
            if values:
                configured_scopes += 1
            for path in values:
                if (
                    not isinstance(path, str)
                    or not Path(path).is_absolute()
                    or any(part in {".", ".."} for part in path.split("/"))
                    or (identity := f"local:{path}") not in identities
                ):
                    raise ValueError(
                        "Configured Source must be the same installed local Source"
                    )
                if identity in configured:
                    raise ValueError("Legacy Skill configured Sources are duplicated")
                configured[identity] = _ConfiguredSource(scope, path)
        if (
            len(configured) > len(identities)
            or len(configured_keys) != configured_scopes
        ):
            raise ValueError("Legacy local data settings need a separate migration")
        return configured

    def verify_snapshot(
        self,
        raw: bytes,
        *,
        global_settings_path: Path,
        project_settings_path: Path,
        classify: Callable[[object], RecordT],
        maximum_bytes: int,
        error_type: type[ValueError],
    ) -> tuple[RecordT, str]:
        """Verify the captured projection using the same encoder as its writer."""
        label = f"{self.label} Source projection"
        legacy_label = f"{self.label} legacy Source settings"
        if not isinstance(raw, bytes) or not raw or len(raw) > maximum_bytes:
            raise error_type(f"{legacy_label} projection exceeds budget")
        for path in (global_settings_path, project_settings_path):
            if (
                not isinstance(path, Path)
                or not path.is_absolute()
                or ".." in path.parts
            ):
                raise error_type(f"{legacy_label} path is invalid")
        if global_settings_path == project_settings_path:
            raise error_type(f"{legacy_label} scopes overlap")

        def reject_constant(value: str) -> object:
            raise ValueError(f"{label} has invalid constant: {value}")

        try:
            projection = json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=_unique_json_object_hook(
                    lambda: f"{label} has duplicate JSON keys"
                ),
                parse_constant=reject_constant,
            )
            classification = classify(projection)
            if type(projection) is not dict:
                raise ValueError(f"{label} is not an object")
            scopes = projection["scopes"]
            if scopes["global"]["settingsPath"] != str(global_settings_path) or scopes[
                "project"
            ]["settingsPath"] != str(project_settings_path):
                raise ValueError(f"{self.label} Source settings path changed")
            if raw != self.projection_bytes(projection):
                raise ValueError(f"{label} bytes changed")
        except (UnicodeError, ValueError, KeyError, TypeError) as exc:
            raise error_type(f"{legacy_label} projection is invalid") from exc
        return classification, sha256(raw).hexdigest()

    def looks_like_source_key(self, key: str) -> bool:
        return key in self.source_keys or any(
            marker in key for marker in self.key_markers
        )

    @staticmethod
    def projection_bytes(value: object) -> bytes:
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._legacy_local_migration"
)
