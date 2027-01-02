"""Version two editable document groups compiled as one inert release."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from loushang.plugin.artifacts.wheels.archive import (
    AuthoredWheel,
    distribution_wheel_headers,
    pack_distribution_wheel,
)
from loushang.plugin.artifacts.wheels.resources import (
    WheelResource,
    authored_resource_wheel_filename,
)
from loushang.plugin.authoring.coding.project import METADATA, DataProject, ProjectError
from loushang.plugin.authoring.coding.scaffold import _render_source
from loushang.plugin.authoring.compiler import package
from loushang.plugin.protocol.strict_json import StrictPluginJsonCodec
from loushang.plugin.sdk.resources import resource


@dataclass(frozen=True, slots=True)
class DocumentGroup:
    items: tuple[DataProject, ...]
    kind: ClassVar[str] = "bundle"

    @classmethod
    def parse(cls, data: dict) -> DocumentGroup:
        if (set(data) != {"schemaVersion", "pluginId", "version", "resources"}
                or type(data["schemaVersion"]) is not int or data["schemaVersion"] != 2):
            raise ProjectError("invalid_bundle", "Use schemaVersion 2, pluginId, version and resources.")
        resources = data["resources"]
        if not isinstance(resources, list) or not 2 <= len(resources) <= 8:
            raise ProjectError("invalid_count", "Declare two to eight resources.")
        items: dict[str, DataProject] = {}
        for index, spec in enumerate(resources, 1):
            try:
                if not isinstance(spec, dict) or set(spec) != {"kind", "resourceName"}:
                    raise ValueError
                item = DataProject(spec["kind"], data["pluginId"], spec["resourceName"], data["version"])
                if len(item.resource_name) > 64 or item.contribution_id in items:
                    raise ValueError
                items[item.contribution_id] = item
            except (TypeError, ValueError) as exc:
                raise ProjectError("invalid_resource", f"Check resource {index}, its kind, unique name and identity.") from exc
        return cls(tuple(items[key] for key in sorted(items)))

    @property
    def plugin_id(self) -> str:
        return self.items[0].plugin_id

    @property
    def version(self) -> str:
        return self.items[0].version

    @property
    def resources(self) -> tuple[WheelResource, ...]:
        return tuple(WheelResource(item.contribution_id, item.kind, item.resource_name) for item in self.items)

    def metadata(self) -> dict[str, object]:
        return {"schemaVersion": 2, "pluginId": self.plugin_id, "version": self.version,
                "resources": [{"kind": item.kind, "resourceName": item.resource_name} for item in self.items]}

    def create(self, root: Path) -> Path:
        metadata = StrictPluginJsonCodec.encode(self.metadata()) + b"\n"
        if len(metadata) > 16384:
            raise ValueError("Metadata too large")
        root.mkdir(parents=True, exist_ok=False)
        for item in self.items:
            relative, body = _render_source(item.kind, item.resource_name)
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(body.encode())
        with (root / METADATA).open("xb") as stream:
            stream.write(metadata)
        return root / METADATA

    def read_source(self, root: Path) -> tuple[bytes, ...]:
        bodies = []
        for item in self.items:
            try:
                body = item.read_source(root)
                body.decode("utf-8")
                bodies.append(body)
            except (ValueError, UnicodeError) as exc:
                raise ProjectError("invalid_document", f"Check Markdown for {item.contribution_id}.") from exc
        return tuple(bodies)

    def publish(self, directory: Path, bodies: tuple[bytes, ...]) -> tuple[Path, bytes]:
        compiled = package(id=self.plugin_id, version=self.version, contributions=[
            (resource.skill if item.kind == "skill" else resource.prompt)(
                contribution_id=item.contribution_id, locator=item.profile.resource_locator(item.resource_name),
            ) for item in self.items
        ])
        files = {f"{self.plugin_id}/{artifact.path}": artifact.content for artifact in compiled.artifacts}
        files.update({f"{self.plugin_id}/{item.member}": body for item, body in zip(self.resources, bodies, strict=True)})
        content = pack_distribution_wheel(
            files, distribution=self.plugin_id, version=self.version, wheel_metadata=distribution_wheel_headers(),
            tree_limit=(1024 * 1024, "Bundle exceeds tree budget"),
            artifact_limit=(2 * 1024 * 1024, "Bundle exceeds archive budget"),
        )
        artifact = AuthoredWheel(authored_resource_wheel_filename(self.plugin_id, self.version), content)
        return artifact.write(directory), content
