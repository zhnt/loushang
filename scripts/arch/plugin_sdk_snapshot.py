"""Print reproducible Plugin API, package and import observations for local comparison.

Run with the desired checkout's src on PYTHONPATH in a fresh Python process.
This manual characterization tool never changes installed packages or workspaces.
"""

from __future__ import annotations

import ast
import hashlib
import inspect
import json
import re
import sys
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from typing import cast

import loushang.plugin as sdk

ROOT_IMPORTS = sorted(
    name for name in sys.modules if name.split(".")[:2] == ["loushang", "harness"]
)


def imports(root: Path) -> dict[str, list[str]]:
    edges = {}
    for file in sorted(root.rglob("*.py")):
        tree = ast.parse(file.read_text(encoding="utf-8"))
        names: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if node.level:
                    package = ("loushang", "plugin", *file.relative_to(root).parts[:-1])
                    base = ".".join(package[: len(package) - node.level + 1])
                    module = ".".join(filter(None, [base, node.module]))
                else:
                    module = node.module or ""
                names.extend(f"{module}.{item.name}" for item in node.names)
            elif isinstance(node, ast.Import):
                names.extend(item.name for item in node.names)
        targets = sorted(
            n for n in names if n.split(".")[:2] == ["loushang", "harness"]
        )
        if targets:
            edges[file.relative_to(root).as_posix()] = targets
    return edges


def surface(module: ModuleType) -> dict[str, str]:
    result = {}
    for name in sorted(module.__all__):
        value = getattr(module, name)
        if inspect.isclass(value) or inspect.isfunction(value):
            description = str(inspect.signature(value))
        elif isinstance(value, frozenset):
            description = repr(sorted(value))
        else:
            description = repr(value)
        result[name] = re.sub(r" at 0x[0-9a-f]+", "", description)
    return result


def artifacts(root: Path) -> dict[str, object]:
    from loushang.plugin.__main__ import main

    def validate() -> dict[str, object]:
        output = StringIO()
        with redirect_stdout(output):
            status = main(["validate", str(root)])
        return {
            "status": status,
            "result": json.loads(output.getvalue().replace(str(root), "$ROOT")),
        }

    skill = b"---\nname: review\ndescription: Review files\n---\n# Review\n"
    spec = sdk.package(
        id="org.example.review",
        version="1",
        contributions=(
            sdk.resource.skill(contribution_id="review-skill", locator="skills/review"),
        ),
    )
    sdk.write_package_tree(root, spec, content_files={"skills/review/SKILL.md": skill})
    files = {
        file.relative_to(root).as_posix(): hashlib.sha256(file.read_bytes()).hexdigest()
        for file in sorted(root.rglob("*"))
        if file.is_file()
    }
    wheel = sdk.build_coding_data_skill_wheel(
        plugin_id="reviewpack",
        version="1",
        contribution_id="review-skill",
        skill_name="review",
        skill_document=skill,
    )
    valid = validate()
    try:
        sdk.write_package_tree(root, spec)
    except FileExistsError as error:
        collision = type(error).__name__
    else:
        raise RuntimeError("existing package overwritten")
    (root / "plugin.json").write_bytes(b'{"name":"a","name":"b"}')
    return {
        "files": files,
        "wheel": hashlib.sha256(wheel).hexdigest(),
        "valid": valid,
        "duplicate": validate(),
        "collision": collision,
    }


def cli_options() -> dict[str, list[str]]:
    from loushang.plugin.__main__ import main

    def help_text(args: list[str]) -> str:
        output = StringIO()
        with redirect_stdout(output):
            try:
                main([*args, "--help"])
            except SystemExit as exc:
                if exc.code != 0:
                    raise
            else:
                raise RuntimeError("help did not exit")
        return output.getvalue()

    commands = help_text([]).split("{", 1)[1].split("}", 1)[0].split(",")
    return {
        command: sorted(set(re.findall(r"--[a-z][a-z0-9-]*", help_text([command]))))
        for command in commands
    }


def invalid_inputs() -> dict[str, str]:
    from loushang.plugin import provider_runtime as abi

    result = {}
    for name, operation in (
        ("empty_facet", lambda: abi.CapabilityFacetBinding("", None)),
        (
            "foreign_bundle_member",
            lambda: abi.CapabilityBundleValue(
                (cast(abi.CapabilityFacetBinding, object()),)
            ),
        ),
        ("missing_facet", lambda: abi.CapabilityBundleValue(()).require("read")),
    ):
        try:
            operation()
        except (ValueError, TypeError, KeyError) as error:
            result[name] = repr(error)
        else:
            raise RuntimeError(f"accepted invalid input: {name}")
    return result


def main() -> None:
    from loushang.plugin import provider_runtime

    with TemporaryDirectory() as tmp:
        snapshot = {
            "root_order": list(sdk.__all__),
            "provider_order": list(provider_runtime.__all__),
            "cli_options": cli_options(),
            "invalid_inputs": invalid_inputs(),
            "exports": surface(sdk),
            "provider": surface(provider_runtime),
            "artifacts": artifacts(Path(tmp) / "plugin"),
            "imports": imports(Path(sdk.__file__).parent),
            "root_harness_count": len(ROOT_IMPORTS),
        }
    print(json.dumps(snapshot, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
