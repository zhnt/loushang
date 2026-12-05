"""Developer CLI for inert Plugin validation and explicit execution conformance."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence

from loushang.harness.plugin_authoring.cli import (
    DataWheelAuthorCli,
    DataWheelCommand,
    register_worker_wheel_command,
    run_worker_wheel_command,
)
from loushang.plugin._coding_data_scaffold import create_coding_data_scaffold
from loushang.plugin._coding_data_skill_wheel import (
    write_coding_data_prompt_wheel,
    write_coding_data_skill_wheel,
    write_coding_data_theme_wheel,
)
from loushang.plugin._coding_data_wheel_validation import validate_coding_data_wheel
from loushang.plugin._coding_local_worker_wheel import (
    write_coding_local_worker_candidate_wheel,
)
from loushang.plugin._conformance import (
    PluginExecutionConformanceError,
    run_execution_conformance,
)
from loushang.plugin._validation import validate_package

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
            write=write_coding_data_skill_wheel,
        ),
        DataWheelCommand(
            kind="prompt",
            source_help="Markdown .md file; name defaults to filename stem",
            default_name_help="filename stem",
            build_help="build one Coding data Prompt wheel",
            description="Build one data Prompt wheel; Product install and Session use are separate checks.",
            default_name=lambda source: source.stem,
            write=write_coding_data_prompt_wheel,
        ),
        DataWheelCommand(
            kind="theme",
            source_help="bounded Theme JSON file; name defaults to filename stem",
            default_name_help="filename stem",
            build_help="build one Coding Screen Theme candidate wheel; Product rollout remains gated",
            description="Build one Coding Screen Theme candidate wheel; Product rollout remains gated.",
            default_name=lambda source: source.stem,
            write=write_coding_data_theme_wheel,
            validate=False,
        ),
    ),
    create_scaffold=create_coding_data_scaffold,
    validate_wheel=validate_coding_data_wheel,
    validation_entry="validate-coding-wheel",
    install_command=lambda path: [
        "loushang", "--install-package", str(path), "--package-scope", "project",
    ],
)
_WORKER_COMMAND = "build-coding-worker-candidate"
_WORKER_TAGS = {
    "linux-x86_64": "py3-none-manylinux_2_17_x86_64",
    "windows-amd64": "py3-none-win_amd64",
}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="loushang-plugin",
        description=(
            "Build or validate inert Plugin artifacts, or explicitly run execution "
            "conformance. Product admission and Session use require separate checks."
        ),
    )
    commands = parser.add_subparsers(dest="command", required=True)
    validate_parser = commands.add_parser(
        "validate", help="validate a Plugin package without Product admission"
    )
    validate_parser.add_argument("path")
    wheel_validate_parser = commands.add_parser(
        "validate-coding-wheel",
        help="inertly validate one Coding Skill or Prompt Wheel without Product admission",
    )
    wheel_validate_parser.add_argument("path")
    conformance_parser = commands.add_parser(
        "conformance", help="run explicitly approved execution conformance"
    )
    conformance_parser.add_argument("path")
    conformance_parser.add_argument("--approve-execution", action="store_true")
    _DATA_AUTHOR_CLI.register(commands)
    register_worker_wheel_command(
        commands, name=_WORKER_COMMAND, native_platforms=tuple(_WORKER_TAGS),
        dependency_help="exact project==version candidate dependency (up to three)",
    )
    args = parser.parse_args(argv)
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
    if args.command == "validate-coding-wheel":
        validation_report = validate_coding_data_wheel(args.path)
        print(json.dumps(validation_report, ensure_ascii=False, sort_keys=True))
        return 0 if validation_report["valid"] else 1
    if args.command == _WORKER_COMMAND:
        return run_worker_wheel_command(
            parser, args, default_tag=_WORKER_TAGS.__getitem__,
            write=write_coding_local_worker_candidate_wheel,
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


if __name__ == "__main__":
    raise SystemExit(main())
