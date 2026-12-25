"""Create editable resource sources and their build and smoke commands."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, Self, TypeVar

from loushang.plugin.artifacts.wheels.resources import (
    authored_resource_wheel_filename,
    require_resource_source_identity,
)
from loushang.plugin.protocol.locators import canonical_plugin_relative_path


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
    name = resource_name if resource_name is not None else resolved_plugin_id
    require_resource_source_identity(resolved_plugin_id, name, version, label=label)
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
        wheel = output / authored_resource_wheel_filename(resolved_plugin_id, version)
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
