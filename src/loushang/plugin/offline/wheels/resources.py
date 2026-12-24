"""Strict inert authoring codec for one Plugin-contributed Resource Item."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, NoReturn, Self, TypeVar

from loushang.plugin.offline.wheels.archive import (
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
from loushang.plugin.protocol.locators import (
    canonical_plugin_relative_path,
)

_AUTHOR_RESOURCE_NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")


def create_author_resource_source(
    destination: str | Path,
    *,
    plugin_id: str | None,
    resource_name: str | None,
    version: str,
    label: str,
    render: Callable[[str], tuple[Path, str]],
) -> tuple[Path, Path, str, str]:
    """Create a single declared Resource source in a new private directory."""
    root = Path(destination).expanduser().absolute()
    resolved_plugin_id = plugin_id if plugin_id is not None else root.name
    if _AUTHOR_PLUGIN_ID.fullmatch(resolved_plugin_id) is None:
        raise ValueError(f"{label} Plugin ID must be simple lowercase ASCII")
    name = resource_name if resource_name is not None else resolved_plugin_id
    if _AUTHOR_RESOURCE_NAME.fullmatch(name) is None:
        raise ValueError(f"{label} Resource name must be lowercase kebab-case")
    if _AUTHOR_VERSION.fullmatch(version) is None:
        raise ValueError(f"{label} version must be numeric")
    if root.exists() or root.is_symlink():
        raise FileExistsError(f"Author source directory already exists: {root}")
    relative_source, source_body = render(name)
    source = root.joinpath(
        *canonical_plugin_relative_path(relative_source.as_posix()).parts
    )
    root.mkdir(mode=0o700)
    source.parent.mkdir(parents=True)
    source.write_text(source_body, encoding="utf-8")
    return root, source, resolved_plugin_id, name


_ScaffoldKindT = TypeVar("_ScaffoldKindT", bound=str)


def author_resource_build_entry(product_id: str, kind: str) -> str:
    return f"build-{product_id}-{kind}"


@dataclass(frozen=True, slots=True)
class AuthoredResourceScaffold(Generic[_ScaffoldKindT]):
    """An editable Resource source with the commands for its exact author artifact."""

    kind: _ScaffoldKindT
    plugin_id: str
    version: str
    resource_name: str
    source_path: Path
    build_command: tuple[str, ...]
    smoke_command: tuple[str, ...]

    @classmethod
    def create(
        cls,
        destination: str | Path,
        *,
        kind: _ScaffoldKindT,
        plugin_id: str | None,
        resource_name: str | None,
        version: str,
        label: str,
        render: Callable[[str], tuple[Path, str]],
        product_id: str,
        author_program: str,
        smoke_program: str,
    ) -> Self:
        root, source, resolved_plugin_id, name = create_author_resource_source(
            destination,
            plugin_id=plugin_id,
            resource_name=resource_name,
            version=version,
            label=label,
            render=render,
        )
        output = root / "dist"
        wheel = output / _authored_resource_wheel_filename(resolved_plugin_id, version)
        return cls(
            kind=kind,
            plugin_id=resolved_plugin_id,
            version=version,
            resource_name=name,
            source_path=source,
            build_command=(
                author_program,
                author_resource_build_entry(product_id, kind),
                str(source),
                "--plugin-id",
                resolved_plugin_id,
                "--version",
                version,
                "--output-dir",
                str(output),
            ),
            smoke_command=(
                smoke_program,
                str(wheel),
                "--kind",
                kind,
                "--plugin-id",
                resolved_plugin_id,
                "--resource-name",
                name,
            ),
        )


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
    if len(_authored_resource_wheel_filename(plugin_id, version)) > filename_limit:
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
            _authored_resource_wheel_filename(plugin_id, version), content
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


def _authored_resource_wheel_filename(plugin_id: str, version: str) -> str:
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
    from loushang.plugin.offline.manifest import PluginManifestParser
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
