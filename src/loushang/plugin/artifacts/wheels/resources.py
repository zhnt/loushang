"""Strict inert authoring codec for one Plugin-contributed Resource Item."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn

from loushang.plugin.artifacts.wheels.archive import (
    _AUTHOR_PLUGIN_ID,
    _AUTHOR_VERSION,
    AUTHORED_DATA_WHEEL_FILENAME_LIMIT,
    AUTHORED_DATA_WHEEL_MAX_BYTES,
    AUTHORED_DATA_WHEEL_TAG,
    AuthoredWheel,
    distribution_wheel_headers,
    pack_distribution_wheel,
    require_author_wheel_identity,
)
from loushang.plugin.protocol.declarations import (
    PluginContributionReservation,
    PluginDeclarationDocument,
)
from loushang.plugin.protocol.resource_item import ResourceItemPayload

_AUTHOR_RESOURCE_NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")


def require_resource_source_identity(
    plugin_id: str, name: str, version: str, *, label: str
) -> None:
    if _AUTHOR_PLUGIN_ID.fullmatch(plugin_id) is None:
        raise ValueError(f"{label} Plugin ID must be simple lowercase ASCII")
    if _AUTHOR_RESOURCE_NAME.fullmatch(name) is None:
        raise ValueError(f"{label} Resource name must be lowercase kebab-case")
    if _AUTHOR_VERSION.fullmatch(version) is None:
        raise ValueError(f"{label} version must be numeric")


def require_authored_resource_wheel(
    plugin_id: str,
    version: str,
    name: str,
    *,
    label: str,
    name_budget: tuple[int, str],
    filename_limit: int,
) -> None:
    """Check bounded data-Wheel paths before decoding the Resource body."""
    require_author_wheel_identity(plugin_id, version, label=label)
    if not isinstance(name, str) or _AUTHOR_RESOURCE_NAME.fullmatch(name) is None:
        raise ValueError(f"{label} name must be lowercase ASCII")
    if len(name) > name_budget[0]:
        raise ValueError(name_budget[1])
    if len(authored_resource_wheel_filename(plugin_id, version)) > filename_limit:
        raise ValueError(f"{label} wheel filename exceeds Product limit")


def require_author_markdown_document(document: bytes, *, label: str) -> None:
    """Check byte form before authoring a raw Markdown Resource."""
    if not isinstance(document, bytes) or not document:
        raise ValueError(f"{label} document must be nonempty bytes")
    try:
        document.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{label} document must be UTF-8") from exc


@dataclass(frozen=True, slots=True)
class AuthoredResourceWheelProfile:
    """Product rules for compiling one inert Resource Wheel."""

    label: str
    name_limit: int
    locator_pattern: str
    compile_artifacts: Callable[[str, str, str, str], Iterable[tuple[str, bytes]]]
    body_suffix: str = ""
    name_limit_reason: str = "wheel path component budget"
    validate_document: Callable[[bytes], object] | None = None
    filename_limit: int = AUTHORED_DATA_WHEEL_FILENAME_LIMIT
    tree_limit: tuple[int, str] = (1024 * 1024, "1 MiB")
    artifact_limit: tuple[int, str] = (AUTHORED_DATA_WHEEL_MAX_BYTES, "2 MiB")

    def source_body_path(self, name: str) -> str:
        """Resolve the source document location used in this profile's Wheel."""
        return self.resource_locator(name) + self.body_suffix

    def resource_locator(self, name: str) -> str:
        return self.locator_pattern.format(name=name)

    def build(
        self,
        plugin_id: str,
        version: str,
        contribution_id: str,
        name: str,
        document: bytes,
    ) -> bytes:
        """Validate author input, compile the declaration, and pack the Wheel."""
        require_authored_resource_wheel(
            plugin_id,
            version,
            name,
            label=self.label,
            name_budget=(
                self.name_limit,
                f"{self.label} name exceeds {self.name_limit_reason}",
            ),
            filename_limit=self.filename_limit,
        )
        if self.validate_document is None:
            require_author_markdown_document(document, label=self.label)
        else:
            self.validate_document(document)
        locator = self.resource_locator(name)
        return pack_authored_resource_wheel(
            self.compile_artifacts(plugin_id, version, contribution_id, locator),
            plugin_id=plugin_id,
            version=version,
            body_path=locator + self.body_suffix,
            body=document,
            tree_limit=(
                self.tree_limit[0],
                f"{self.label} extracted tree exceeds {self.tree_limit[1]}",
            ),
            artifact_limit=(
                self.artifact_limit[0],
                f"{self.label} wheel exceeds {self.artifact_limit[1]}",
            ),
        )

    def publish(
        self,
        directory: str | Path,
        plugin_id: str,
        version: str,
        contribution_id: str,
        name: str,
        document: bytes,
    ) -> tuple[Path, bytes]:
        """Publish a fresh Wheel and return the exact bytes written."""
        content = self.build(plugin_id, version, contribution_id, name, document)
        artifact = AuthoredWheel(
            authored_resource_wheel_filename(plugin_id, version), content
        )
        return artifact.write(directory), artifact.content

    def write(
        self,
        directory: str | Path,
        plugin_id: str,
        version: str,
        contribution_id: str,
        name: str,
        document: bytes,
    ) -> Path:
        """Publish a fresh Wheel for callers that only need its path."""
        wheel, _ = self.publish(
            directory, plugin_id, version, contribution_id, name, document
        )
        return wheel


def authored_resource_wheel_filename(plugin_id: str, version: str) -> str:
    return f"{plugin_id}-{version}-{AUTHORED_DATA_WHEEL_TAG}.whl"


def is_data_wheel_resource_reservation(
    reservation: PluginContributionReservation,
) -> bool:
    return (
        reservation.kind == "resource_item"
        and reservation.contribution_execution_model == "data_only"
        and reservation.declaration_source.kind == "document"
        and reservation.declaration_source.relative_path.as_posix()
        == "declarations/resources.json"
        and not reservation.requested_authorities
        and not reservation.configuration
        and reservation.worker_configuration is None
    )


def pack_authored_resource_wheel(
    artifacts: Iterable[tuple[str, bytes]],
    *,
    plugin_id: str,
    version: str,
    body_path: str,
    body: bytes,
    tree_limit: tuple[int, str],
    artifact_limit: tuple[int, str],
) -> bytes:
    """Package the compiled Plugin artifacts and its declared Resource body."""
    files = {f"{plugin_id}/{path}": content for path, content in artifacts}
    files[f"{plugin_id}/{body_path}"] = body
    return pack_distribution_wheel(
        files,
        distribution=plugin_id,
        version=version,
        wheel_metadata=distribution_wheel_headers(),
        tree_limit=tree_limit,
        artifact_limit=artifact_limit,
    )


def require_data_wheel_body(
    payload: ResourceItemPayload,
    root: str,
    members: set[str],
    *,
    reject: Callable[[], NoReturn],
) -> str:
    """Match the declared Resource to the wheel's sole content member."""
    kind = payload.resource_kind
    if (
        payload.owner_namespace != f"resources.{kind}"
        or payload.schema_id != f"loushang.resource.{kind}"
    ):
        reject()
    if kind == "skill":
        path = f"{root}/{payload.locator}/SKILL.md"
        valid = (
            payload.locator_kind == "directory"
            and payload.media_type == "text/markdown"
        )
    elif kind in {"prompt", "theme"}:
        suffix = ".md" if kind == "prompt" else ".json"
        media_type = "text/markdown" if kind == "prompt" else "application/json"
        path = f"{root}/{payload.locator}"
        valid = (
            payload.locator_kind == "file"
            and payload.media_type == media_type
            and payload.locator.startswith(f"{kind}s/")
            and len(payload.locator.split("/")) == 2
            and payload.locator.endswith(suffix)
        )
    else:
        reject()
    if not valid or members != {path}:
        reject()
    return path


def data_wheel_required_files(root: str, version: str) -> set[str]:
    """Return the manifest, declarations, and distribution metadata paths."""
    dist_info = f"{root}-{version}.dist-info"
    return {
        f"{root}/plugin.json",
        f"{root}/declarations/resources.json",
        f"{dist_info}/WHEEL",
        f"{dist_info}/METADATA",
        f"{dist_info}/RECORD",
    }


def read_data_wheel_resource_declaration(
    files: dict[str, bytes],
    *,
    root: str,
    plugin_id: str,
    version: str,
    reject: Callable[[], NoReturn],
) -> tuple[PluginContributionReservation, PluginDeclarationDocument]:
    """Read the inert resource declaration and match it to the manifest reservation."""
    from loushang.plugin.artifacts.packages.manifest import PluginManifestParser
    from loushang.plugin.protocol.declarations import (
        PluginDeclarationDocumentCodec,
    )

    manifest = PluginManifestParser().parse_file_set(
        files, manifest_logical_path=f"{root}/plugin.json"
    )
    if (
        manifest.name != plugin_id
        or manifest.version != version
        or len(manifest.contribution_index.items) != 1
    ):
        reject()
    reservation = manifest.contribution_index.items[0]
    if not is_data_wheel_resource_reservation(reservation):
        reject()
    document = PluginDeclarationDocumentCodec.decode_bytes(
        files[f"{root}/declarations/resources.json"]
    )
    if not document.matches_reservations(plugin_id, (reservation,)):
        reject()
    return reservation, document


@dataclass(frozen=True, slots=True, order=True)
class WheelResource:
    contribution_id: str
    kind: str
    name: str

    @property
    def member(self) -> str:
        return f"skills/{self.name}/SKILL.md" if self.kind == "skill" else f"prompts/{self.name}.md"

    def report(self) -> dict[str, str]:
        return {"contributionId": self.contribution_id, "kind": self.kind, "resourceName": self.name}


def read_document_group(
    files: dict[str, bytes], *, plugin_id: str, version: str, reject: Callable[[], NoReturn],
) -> tuple[WheelResource, ...]:
    """Match a complete, bounded group of inert documents to their reservations."""
    from loushang.plugin.artifacts.packages.manifest import PluginManifestParser
    from loushang.plugin.protocol.declarations import PluginDeclarationDocumentCodec

    manifest = PluginManifestParser().parse_file_set(files, manifest_logical_path=f"{plugin_id}/plugin.json")
    reservations = manifest.contribution_index.items
    if (
        manifest.name != plugin_id
        or manifest.version != version
        or not 2 <= len(reservations) <= 8
        or "manifestVersion" not in manifest.metadata
        or "engine" not in manifest.metadata
        or not all(map(is_data_wheel_resource_reservation, reservations))
    ):
        reject()
    document = PluginDeclarationDocumentCodec.decode_bytes(files[f"{plugin_id}/declarations/resources.json"])
    if not document.matches_reservations(plugin_id, reservations):
        reject()
    expected = data_wheel_required_files(plugin_id, version)
    resources = []
    for declaration in document.declarations:
        payload = ResourceItemPayload.from_dict(dict(declaration.payload))
        kind = payload.resource_kind
        name = payload.relative_path.name if kind == "skill" else payload.relative_path.stem
        item = WheelResource(declaration.contribution_id, kind, name)
        if (kind not in {"skill", "prompt"} or declaration.owner != f"resources.{kind}"
                or payload.schema_version != 1 or not _AUTHOR_RESOURCE_NAME.fullmatch(name) or len(name) > 64
                or item.contribution_id != f"{name}-{kind}"):
            reject()
        path = f"{plugin_id}/{item.member}"
        require_data_wheel_body(payload, plugin_id, {path}, reject=reject)
        if path in expected or not files[path].decode("utf-8").strip():
            reject()
        expected.add(path)
        resources.append(item)
    if files.keys() != expected:
        reject()
    return tuple(sorted(resources))
