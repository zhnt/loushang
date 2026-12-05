"""Deterministic author artifacts for Coding's gated external data profiles.

This is an offline authoring recipe. Coding Product admission remains the
authority for a wheel at installation time.
"""

from __future__ import annotations

from pathlib import Path

from loushang.harness.plugin_authoring.resource_item import (
    require_author_markdown_document,
    require_authored_resource_wheel,
)
from loushang.harness.resources.packages._wheel_archive import (
    distribution_wheel_headers,
    pack_distribution_wheel,
    write_new_wheel,
)
from loushang.harness.resources.theme_document import parse_theme_document_v1
from loushang.plugin._authoring import ResourceItemSpec, resource
from loushang.plugin._package import package

_MAX_WHEEL_BYTES = 2 * 1024 * 1024
_MAX_WHEEL_FILENAME = 180
_MAX_TREE_BYTES = 1024 * 1024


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

    require_authored_resource_wheel(
        plugin_id, version, skill_name, label="Coding data Skill",
        name_budget=(255, "Coding data Skill name exceeds wheel path component budget"),
        filename_limit=_MAX_WHEEL_FILENAME,
    )
    require_author_markdown_document(skill_document, label="Coding data Skill")
    return _build_resource_wheel(
        plugin_id=plugin_id,
        version=version,
        resource_spec=resource.skill(
            contribution_id=contribution_id,
            locator=f"skills/{skill_name}",
        ),
        body_path=f"skills/{skill_name}/SKILL.md",
        body=skill_document,
    )


def _build_resource_wheel(
    *,
    plugin_id: str,
    version: str,
    resource_spec: ResourceItemSpec,
    body_path: str,
    body: bytes,
) -> bytes:
    compiled = package(
        id=plugin_id,
        version=version,
        contributions=(resource_spec,),
    )
    files = {f"{plugin_id}/{item.path}": item.content for item in compiled.artifacts}
    files[f"{plugin_id}/{body_path}"] = body
    label = f"Coding data {resource_spec.resource_kind.title()}"
    return pack_distribution_wheel(
        files, distribution=plugin_id, version=version,
        wheel_metadata=distribution_wheel_headers(),
        tree_limit=(_MAX_TREE_BYTES, f"{label} extracted tree exceeds 1 MiB"),
        artifact_limit=(_MAX_WHEEL_BYTES, f"{label} wheel exceeds 2 MiB"),
    )


def build_coding_data_prompt_wheel(
    *,
    plugin_id: str,
    version: str,
    contribution_id: str,
    prompt_name: str,
    prompt_document: bytes,
) -> bytes:
    """Build one inert Prompt wheel for Coding Product's Prompt gate."""

    require_authored_resource_wheel(
        plugin_id, version, prompt_name, label="Coding data Prompt",
        name_budget=(252, "Coding data Prompt name exceeds wheel path component budget"),
        filename_limit=_MAX_WHEEL_FILENAME,
    )
    require_author_markdown_document(prompt_document, label="Coding data Prompt")
    return _build_resource_wheel(
        plugin_id=plugin_id,
        version=version,
        resource_spec=resource.prompt(
            contribution_id=contribution_id,
            locator=f"prompts/{prompt_name}.md",
        ),
        body_path=f"prompts/{prompt_name}.md",
        body=prompt_document,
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

    require_authored_resource_wheel(
        plugin_id, version, theme_name, label="Coding data Theme",
        name_budget=(64, "Coding data Theme name exceeds selection budget"),
        filename_limit=_MAX_WHEEL_FILENAME,
    )
    parse_theme_document_v1(theme_document)
    return _build_resource_wheel(
        plugin_id=plugin_id,
        version=version,
        resource_spec=resource.theme(
            contribution_id=contribution_id,
            locator=f"themes/{theme_name}.json",
        ),
        body_path=f"themes/{theme_name}.json",
        body=theme_document,
    )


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
    return write_new_wheel(Path(directory), f"{plugin_id}-{version}-py3-none-any.whl", wheel)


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
    return write_new_wheel(Path(directory), f"{plugin_id}-{version}-py3-none-any.whl", wheel)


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
    return write_new_wheel(Path(directory), f"{plugin_id}-{version}-py3-none-any.whl", wheel)


__all__ = [
    "build_coding_data_prompt_wheel",
    "build_coding_data_skill_wheel",
    "build_coding_data_theme_wheel",
    "write_coding_data_prompt_wheel",
    "write_coding_data_skill_wheel",
    "write_coding_data_theme_wheel",
]
