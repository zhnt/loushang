"""Deterministic author artifacts for Coding's gated external data profiles.

This is an offline authoring recipe. Coding Product admission remains the
authority for a wheel at installation time.
"""

from __future__ import annotations

from collections.abc import Iterable
from functools import partial
from pathlib import Path
from typing import Protocol

from loushang.harness.plugin_authoring.resource_item import (
    AuthoredResourceWheelProfile,
    publish_authored_resource_wheel,
)
from loushang.harness.resources.theme_document import parse_theme_document_v1
from loushang.plugin._authoring import ResourceItemSpec, resource
from loushang.plugin._package import package


class _ResourceFactory(Protocol):
    def __call__(self, *, contribution_id: str, locator: str) -> ResourceItemSpec: ...


def _compile_artifacts(
    make_resource: _ResourceFactory,
    plugin_id: str,
    version: str,
    contribution_id: str,
    locator: str,
) -> Iterable[tuple[str, bytes]]:
    resource_spec = make_resource(contribution_id=contribution_id, locator=locator)
    compiled = package(id=plugin_id, version=version, contributions=(resource_spec,))
    return ((item.path, item.content) for item in compiled.artifacts)


_SKILL = AuthoredResourceWheelProfile(
    "Coding data Skill",
    255,
    "skills/{name}",
    partial(_compile_artifacts, resource.skill),
    body_suffix="/SKILL.md",
)
_PROMPT = AuthoredResourceWheelProfile(
    "Coding data Prompt",
    252,
    "prompts/{name}.md",
    partial(_compile_artifacts, resource.prompt),
)
_THEME = AuthoredResourceWheelProfile(
    "Coding data Theme",
    64,
    "themes/{name}.json",
    partial(_compile_artifacts, resource.theme),
    name_limit_reason="selection budget",
    validate_document=parse_theme_document_v1,
)


def build_coding_data_skill_wheel(
    *,
    plugin_id: str,
    version: str,
    contribution_id: str,
    skill_name: str,
    skill_document: bytes,
) -> bytes:
    """Build one installable, data-only Skill wheel without Product authority.

    This profile intentionally excludes actions, code, dependencies, and every
    Resource kind other than Skill. Product rechecks the final wheel and scope.
    """

    return _SKILL.build(plugin_id, version, contribution_id, skill_name, skill_document)


def build_coding_data_prompt_wheel(
    *,
    plugin_id: str,
    version: str,
    contribution_id: str,
    prompt_name: str,
    prompt_document: bytes,
) -> bytes:
    """Build one inert Prompt wheel for Coding Product's Prompt gate."""

    return _PROMPT.build(
        plugin_id, version, contribution_id, prompt_name, prompt_document
    )


def build_coding_data_theme_wheel(
    *,
    plugin_id: str,
    version: str,
    contribution_id: str,
    theme_name: str,
    theme_document: bytes,
) -> bytes:
    """Build one style-only Theme wheel for Coding's explicit TUI selection."""

    return _THEME.build(plugin_id, version, contribution_id, theme_name, theme_document)


def write_coding_data_skill_wheel(
    directory: str | Path,
    *,
    plugin_id: str,
    version: str,
    contribution_id: str,
    skill_name: str,
    skill_document: bytes,
) -> Path:
    """Write a new wheel without replacing an existing author artifact."""

    wheel = build_coding_data_skill_wheel(
        plugin_id=plugin_id,
        version=version,
        contribution_id=contribution_id,
        skill_name=skill_name,
        skill_document=skill_document,
    )
    return publish_authored_resource_wheel(directory, plugin_id, version, wheel)


def write_coding_data_prompt_wheel(
    directory: str | Path,
    *,
    plugin_id: str,
    version: str,
    contribution_id: str,
    prompt_name: str,
    prompt_document: bytes,
) -> Path:
    """Write a new Prompt wheel without replacing an existing artifact."""

    wheel = build_coding_data_prompt_wheel(
        plugin_id=plugin_id,
        version=version,
        contribution_id=contribution_id,
        prompt_name=prompt_name,
        prompt_document=prompt_document,
    )
    return publish_authored_resource_wheel(directory, plugin_id, version, wheel)


def write_coding_data_theme_wheel(
    directory: str | Path,
    *,
    plugin_id: str,
    version: str,
    contribution_id: str,
    theme_name: str,
    theme_document: bytes,
) -> Path:
    """Write a new Theme wheel without replacing an existing artifact."""

    wheel = build_coding_data_theme_wheel(
        plugin_id=plugin_id,
        version=version,
        contribution_id=contribution_id,
        theme_name=theme_name,
        theme_document=theme_document,
    )
    return publish_authored_resource_wheel(directory, plugin_id, version, wheel)


__all__ = [
    "build_coding_data_prompt_wheel",
    "build_coding_data_skill_wheel",
    "build_coding_data_theme_wheel",
    "write_coding_data_prompt_wheel",
    "write_coding_data_skill_wheel",
    "write_coding_data_theme_wheel",
]
