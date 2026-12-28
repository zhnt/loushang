"""CLI presentation for editable projects and disposable verification."""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from pathlib import Path

from loushang.plugin.authoring.coding.bundle import DocumentGroup
from loushang.plugin.authoring.coding.project import DataProject, ProjectError
from loushang.plugin.authoring.coding.verification import (
    CLEANUP_HINT,
    CheckReport,
    check_project,
)


def register(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    init = commands.add_parser("init", help="create an editable Skill or Prompt project")
    init.add_argument("directory", type=Path)
    init.add_argument("--template", choices=("skill", "prompt", "bundle"), required=True)
    init.add_argument("--plugin-id", help="defaults to the directory name")
    init.add_argument("--resource-name", help="defaults to the plugin ID")
    init.add_argument("--version", default="1")

    check = commands.add_parser("check", help="build and prove resource use in a disposable offline Coding workspace")
    check.add_argument("directory", type=Path)
    check.add_argument("--output-dir", type=Path, help="keep the verified Wheel without replacing an existing file")
    check.add_argument("--json", action="store_true", help="emit the versioned verification report")


def _init(args: argparse.Namespace) -> int:
    try:
        root = args.directory.expanduser().absolute()
        plugin_id = root.name if args.plugin_id is None else args.plugin_id
        name = plugin_id if args.resource_name is None else args.resource_name
        project: DocumentGroup | DataProject
        if args.template == "bundle":
            project = DocumentGroup.parse({
                "schemaVersion": 2, "pluginId": plugin_id, "version": args.version,
                "resources": [{"kind": kind, "resourceName": f"{name}-{suffix}"}
                              for kind in ("skill", "prompt") for suffix in ("review", "plan")],
            })
        else:
            project = DataProject(args.template, plugin_id, name, args.version)
        source = project.create(root)
    except ProjectError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except (OSError, ValueError, RuntimeError):
        print("Creation failed. Check for existing or partial files and choose a fresh directory.", file=sys.stderr)
        return 1
    print(f"Edit {str(source)!r}")
    if str(root).isprintable():
        print("Run " + shlex.join(["loushang-plugin", "check", str(root)]))
    else:
        print("Run loushang-plugin check with the new directory.")
    return 0


def _present(report: CheckReport) -> None:
    if isinstance(report.project, DocumentGroup):
        print(f"{report.project.plugin_id} {report.project.version} · bundle")
        for item in report.item_reports():
            print(f"  {item['contributionId']} · {item['productUse']}")
    elif project := report.project:
        print(f"{project.plugin_id} {project.version} · {project.kind} {project.resource_name}")
    for stage, state in report.stages.items():
        if stage != "export" or state != "not_checked":
            print(f"  {stage:<18} {state}")
    if report.digest:
        print(f"Wheel SHA-256  {report.digest}")
    if report.output:
        print(f"Saved {str(report.output)!r}")
    if report.failed_stage:
        print(f"Failed at {report.failed_stage} ({report.error_code}). {report.hint}")
        if report.cleanup_failed and report.failed_stage != "cleanup":
            print(CLEANUP_HINT)
    else:
        print("Verified prepared model input in a disposable offline Coding workspace.")


def run(args: argparse.Namespace) -> int:
    if args.command == "init":
        return _init(args)
    from loushang.plugin.authoring.cli.product_check import check_disposable_product

    report = check_project(args.directory, check_disposable_product, args.output_dir)
    if args.json:
        print(json.dumps(report.to_dict(), sort_keys=True))
    else:
        _present(report)
    return int(report.failed_stage is not None)
