"""One editable Skill or Prompt and the identity needed to rebuild it."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.plugin.artifacts.files.input_capture import (
    VISIBLE_REVISION,
    capture_authoring_input,
)
from loushang.plugin.artifacts.wheels.resources import (
    AuthoredResourceWheelProfile,
    require_authored_resource_wheel,
)
from loushang.plugin.authoring.coding.data import PROMPT, SKILL
from loushang.plugin.authoring.coding.scaffold import create_coding_data_scaffold
from loushang.plugin.protocol.strict_json import StrictPluginJsonCodec

METADATA = "loushang-plugin.json"
_METADATA_LIMIT = 16 * 1024
_FIELDS = {"schemaVersion", "kind", "pluginId", "resourceName", "version"}


class ProjectError(ValueError):
    def __init__(self, code: str, hint: str) -> None:
        super().__init__(hint)
        self.code = code


def _capture(path: Path, limit: int) -> bytes:
    return capture_authoring_input(
        path, maximum_bytes=limit, checks=VISIBLE_REVISION,
        invalid_input="invalid file", changed_before_read="file changed",
        changed_during_read="file changed",
    )


@dataclass(frozen=True, slots=True)
class DataProject:
    kind: Literal["skill", "prompt"]
    plugin_id: str
    resource_name: str
    version: str

    def __post_init__(self) -> None:
        if self.kind not in ("skill", "prompt"):
            raise ProjectError("invalid_template", "Choose skill or prompt.")
        profile = self.profile
        try:
            require_authored_resource_wheel(
                self.plugin_id, self.version, self.resource_name,
                label=profile.label, name_budget=(profile.name_limit, profile.name_limit_reason),
                filename_limit=profile.filename_limit,
            )
        except ValueError as exc:
            raise ProjectError(
                "invalid_identity",
                "Use a lowercase alphanumeric ID starting with a letter, a short kebab-case "
                "resource name and a numeric version such as 1.0.",
            ) from exc

    @property
    def profile(self) -> AuthoredResourceWheelProfile:
        return SKILL if self.kind == "skill" else PROMPT

    @property
    def contribution_id(self) -> str:
        return f"{self.resource_name}-{self.kind}"

    def metadata(self) -> dict[str, object]:
        return {
            "schemaVersion": 1, "kind": self.kind, "pluginId": self.plugin_id,
            "resourceName": self.resource_name, "version": self.version,
        }

    def create(self, root: Path) -> Path:
        encoded = StrictPluginJsonCodec.encode(self.metadata()) + b"\n"
        if len(encoded) > _METADATA_LIMIT:
            raise ProjectError("metadata_too_large", "Shorten the project identifiers.")
        scaffold = create_coding_data_scaffold(
            root, kind=self.kind, plugin_id=self.plugin_id,
            resource_name=self.resource_name, version=self.version,
        )
        with (root / METADATA).open("xb") as stream:
            stream.write(encoded)
        return scaffold.source_path

    @classmethod
    def load(cls, root: Path) -> DataProject:
        return cls.parse(read_metadata(root))

    @classmethod
    def parse(cls, data: dict) -> DataProject:
        if (
            data.keys() != _FIELDS
            or type(data["schemaVersion"]) is not int or data["schemaVersion"] != 1
            or not all(isinstance(data[k], str) for k in _FIELDS - {"schemaVersion"})
        ):
            raise ProjectError("invalid_metadata", "Use schemaVersion 1, kind, pluginId, resourceName and version.")
        return cls(data["kind"], data["pluginId"], data["resourceName"], data["version"])

    def read_source(self, root: Path) -> bytes:
        relative = Path(self.profile.source_body_path(self.resource_name))
        try:
            if any((root / parent).is_symlink() for parent in relative.parents):
                raise ValueError
            document = _capture(root / relative, 1024 * 1024)
        except (ValueError, OSError) as exc:
            raise ProjectError(
                "unreadable_source",
                f"Check {relative}. Supply a nonempty regular file up to 1 MiB without symlinks.",
            ) from exc
        if not document.strip():
            raise ProjectError("empty_source", f"Add Markdown content to {relative}.")
        return document


def read_metadata(root: Path) -> dict:
    try:
        if root.is_symlink() or not root.is_dir():
            raise ValueError
        data = StrictPluginJsonCodec.decode_bytes(_capture(root / METADATA, _METADATA_LIMIT))
        if not isinstance(data, dict) or type(data.get("schemaVersion")) is not int:
            raise ValueError
        return data
    except FileNotFoundError as exc:
        raise ProjectError("missing_metadata", f"Add {METADATA} or use init in a new directory.") from exc
    except (OSError, ValueError) as exc:
        raise ProjectError(
            "invalid_metadata",
            f"Check the project directory and {METADATA} (regular JSON file up to 16 KiB). "
            "Use schemaVersion 1, kind, pluginId, resourceName and version.",
        ) from exc
