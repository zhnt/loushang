"""Small, no-replace source scaffolds for Coding's admitted data profiles."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.harness.plugin_authoring.resource_item import (
    AuthoredResourceScaffold,
)

CodingDataKind = Literal["skill", "prompt", "theme"]

@dataclass(frozen=True, slots=True)
class CodingDataScaffold(AuthoredResourceScaffold[CodingDataKind]):
    kind: CodingDataKind


def create_coding_data_scaffold(
    destination: str | Path,
    *,
    kind: CodingDataKind,
    plugin_id: str | None = None,
    resource_name: str | None = None,
    version: str = "1",
) -> CodingDataScaffold:
    """Create one editable source tree without replacing an existing directory.

    This author convenience has no Package or Product authority. Its output is
    deliberately limited to the currently admitted Skill and Prompt profiles.
    """

    if kind not in {"skill", "prompt", "theme"}:
        raise ValueError("Coding data scaffold kind must be skill, prompt, or theme")
    return CodingDataScaffold.create(
        destination, kind=kind, plugin_id=plugin_id, resource_name=resource_name, version=version,
        label="Coding data", render=lambda name: _render_source(kind, name),
        product_id="coding", author_program="loushang-plugin",
        smoke_program="loushang-coding-plugin-smoke",
    )


def _render_source(kind: CodingDataKind, name: str) -> tuple[Path, str]:
    relative_source = (
        Path("skills") / name / "SKILL.md"
        if kind == "skill"
        else Path("prompts") / f"{name}.md"
        if kind == "prompt"
        else Path("themes") / f"{name}.json"
    )
    source_body = (
        f"---\nname: {name}\ndescription: Describe when to use this Skill.\n"
        f"---\n# {name}\n\nWrite the steps this Skill should guide.\n"
        if kind == "skill"
        else f"# {name}\n\nWrite the task and expected output here.\n"
        if kind == "prompt"
        else '{"schemaVersion":1,"tokens":{"welcome.title":{"color":"red","bold":true}}}\n'
    )
    return relative_source, source_body


__all__ = ["CodingDataKind", "CodingDataScaffold", "create_coding_data_scaffold"]
