"""Developer CLI for inert Plugin validation and explicit execution conformance."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence

from loushang.plugin.artifacts.packages.validation import validate_package
from loushang.plugin.authoring.cli import project_commands
from loushang.plugin.authoring.cli.wheel_commands import (
    DataWheelAuthorCli,
    DataWheelCommand,
    register_worker_wheel_command,
    run_worker_wheel_command,
)
from loushang.plugin.authoring.coding.data import (
    PROMPT,
    SKILL,
    THEME,
)
from loushang.plugin.authoring.coding.local_worker import (
    DEFAULT_WORKER_TAGS,
    prepare_coding_local_worker_candidate_wheel,
)
from loushang.plugin.authoring.coding.scaffold import create_coding_data_scaffold
from loushang.plugin.authoring.coding.validation import (
    coding_data_wheel_install_command,
    validate_coding_data_wheel,
)
from loushang.plugin.authoring.conformance import (
    PluginExecutionConformanceError,
    run_execution_conformance,
)

_DATA_AUTHOR_CLI = DataWheelAuthorCli(
    product_id="coding",
    product_label="Coding",
    profiles=(
        DataWheelCommand(
            kind="skill",
            source_help="Markdown SKILL.md; name defaults to its parent directory",
            default_name_help="parent directory",
            build_help="build one Coding data Skill wheel",
            description="Build one data Skill wheel; Product install and Session use are separate checks.",
            default_name=lambda source: source.parent.name,
            wheel_profile=SKILL,
        ),
        DataWheelCommand(
            kind="prompt",
            source_help="Markdown .md file; name defaults to filename stem",
            default_name_help="filename stem",
            build_help="build one Coding data Prompt wheel",
            description="Build one data Prompt wheel; Product install and Session use are separate checks.",
            default_name=lambda source: source.stem,
            wheel_profile=PROMPT,
        ),
        DataWheelCommand(
            kind="theme",
            source_help="bounded Theme JSON file; name defaults to filename stem",
            default_name_help="filename stem",
            build_help="build one Coding Screen Theme candidate wheel; Product rollout remains gated",
            description="Build one Coding Screen Theme candidate wheel; Product rollout remains gated.",
            default_name=lambda source: source.stem,
            wheel_profile=THEME,
            validate=False,
        ),
    ),
    create_scaffold=create_coding_data_scaffold,
    validate_wheel=validate_coding_data_wheel,
    validation_entry="validate-coding-wheel",
    install_command=coding_data_wheel_install_command,
)
_WORKER_COMMAND = "build-coding-worker-candidate"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="loushang-plugin",
        description=(
            "Build or validate inert Plugin artifacts, or explicitly run execution "
            "conformance. Use check to verify a project in a disposable Product."
        ),
    )
    commands = parser.add_subparsers(dest="command", required=True)
    project_commands.register(commands)
    validate_parser = commands.add_parser(
        "validate", help="validate a Plugin package without Product admission"
    )
    validate_parser.add_argument("path")
    _DATA_AUTHOR_CLI.register_validation(
        commands,
        help="inertly validate one Coding Skill or Prompt Wheel without Product admission",
    )
    conformance_parser = commands.add_parser(
        "conformance", help="run explicitly approved execution conformance"
    )
    conformance_parser.add_argument("path")
    conformance_parser.add_argument("--approve-execution", action="store_true")
    _DATA_AUTHOR_CLI.register(commands)
    register_worker_wheel_command(
        commands,
        name=_WORKER_COMMAND,
        native_platforms=tuple(DEFAULT_WORKER_TAGS),
        dependency_help="exact project==version candidate dependency (up to three)",
    )
    args = parser.parse_args(argv)
    if args.command in {"init", "check"}:
        return project_commands.run(args)
    author_status = _DATA_AUTHOR_CLI.dispatch(parser, args)
    if author_status is not None:
        return author_status
    if args.command == "validate":
        result = validate_package(args.path)
        print(
            json.dumps(
                {
                    "diagnostics": [
                        {
                            "code": item.code,
                            "contributionId": item.contribution_id,
                            "message": item.message,
                            "owner": item.owner,
                            "path": item.path,
                        }
                        for item in result.diagnostics
                    ],
                    "manifestPath": result.manifest_path,
                    "pluginId": result.plugin_id,
                    "productAdmission": "not_checked",
                    "productSelection": "not_checked",
                    "productUse": "not_checked",
                    "valid": result.valid,
                },
                ensure_ascii=False,
                sort_keys=True,
            )
        )
        return 0 if result.valid else 1
    if args.command == _WORKER_COMMAND:
        return run_worker_wheel_command(
            parser,
            args,
            default_tag=DEFAULT_WORKER_TAGS.__getitem__,
            prepare=prepare_coding_local_worker_candidate_wheel,
            profile_id="coding-local-worker-candidate-v1",
        )
    try:
        conformance_result = run_execution_conformance(
            args.path,
            execution_approved=args.approve_execution,
        )
    except PluginExecutionConformanceError as exc:
        parser.error(str(exc))
    print(
        json.dumps(
            {
                "executedSources": conformance_result.executed_sources,
                "pluginId": conformance_result.plugin_id,
                "resolvedEntrypoints": conformance_result.resolved_entrypoints,
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0
