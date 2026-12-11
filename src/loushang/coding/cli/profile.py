"""Coding's additive CLI grammar.

Select shared Method, Work and Plugin management grammar alongside
Coding's capability, composition and Worker options.
"""

from __future__ import annotations

from argparse import SUPPRESS

from loushang.coding.composition.capabilities import parse_capability_mount
from loushang.harness.cli import STANDARD_CLI_PROFILE, CliArgumentSpec, CliProfile
from loushang.harness.cli.profile import (
    method_work_arguments,
    plugin_management_arguments,
)

_REMOVED_LEGACY_RESOURCE_ARGUMENT_IDS = frozenset(
    {
        "resources.extension",
        "resources.no_extensions",
        "resources.skill",
        "resources.no_skills",
        "resources.prompt_template",
        "resources.no_prompt_templates",
        "resources.theme",
        "resources.no_themes",
    }
)
REMOVED_LEGACY_RESOURCE_ARGUMENTS = tuple(
    argument
    for argument in STANDARD_CLI_PROFILE.root_arguments
    if argument.argument_id in _REMOVED_LEGACY_RESOURCE_ARGUMENT_IDS
)
_CODING_STANDARD_CLI_PROFILE = CliProfile(
    profile_id="coding.standard",
    root_arguments=tuple(
        argument
        for argument in STANDARD_CLI_PROFILE.root_arguments
        if argument.argument_id not in _REMOVED_LEGACY_RESOURCE_ARGUMENT_IDS
    ),
    commands=STANDARD_CLI_PROFILE.commands,
)

CODING_CLI_PROFILE: CliProfile = _CODING_STANDARD_CLI_PROFILE.augment(
    profile_id="coding",
    root_arguments=(
        CliArgumentSpec(
            "coding.capability",
            ("--capability",),
            "capability",
            owner="product",
            action="append",
            type=parse_capability_mount,
            default=[],
            metavar="CAPABILITY=MODE",
            help=("Set a Product capability mount to disabled, on_demand, or always."),
        ),
        *method_work_arguments(
            "coding",
            method_help="Guide one coding turn with a discovered method.",
            no_method_help="Run one coding turn without method guidance.",
            prompt_steps_help="Run a prompt workflow file against a coding session.",
        ),
        *plugin_management_arguments("coding"),
        CliArgumentSpec(
            "coding.composition_set",
            ("--composition-set",),
            "composition_set",
            owner="product",
            choices=("coding-minimal", "coding-standard", "coding-architecture"),
            default=None,
            help="Choose the Coding composition set for a new Session.",
        ),
        CliArgumentSpec(
            "coding.worker_query_plugin",
            ("--worker-query-plugin",),
            "worker_query_plugin",
            owner="product",
            default=None,
            metavar="PLUGIN_ID",
            help=(
                "Explicitly select one approved read-only query Worker for a "
                "new Linux or Windows x86-64 standard print or text Session."
            ),
        ),
        CliArgumentSpec(
            "coding.preview_composition_set",
            ("--preview-composition-set",),
            "preview_composition_set",
            owner="product",
            choices=("coding-minimal", "coding-standard", "coding-architecture"),
            default=None,
            help="Choose the Coding composition set for Plugin preview only.",
        ),
    ),
)


CODING_PRIVATE_CLI_OPTIONS = (
    CliArgumentSpec(
        "coding.agent_invocation_profile",
        ("--agent-invocation-profile",),
        "agent_invocation_profile",
        owner="product",
        choices=("read-only-v1",),
        default=None,
        help=SUPPRESS,
    ),
)

__all__ = ["CODING_CLI_PROFILE"]
