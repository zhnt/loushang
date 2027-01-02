"""Local Phase 1 check. Run with the checkout's src on PYTHONPATH."""

from __future__ import annotations

import ast
import inspect
import subprocess
import sys
import typing
from importlib import import_module
from importlib.util import resolve_name
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[2] / "src/loushang/plugin"
SDK = "loushang.plugin"
ARTIFACTS = SDK + ".artifacts"
ARTIFACT_DEPS = (ARTIFACTS, SDK + ".protocol")


def within(name: str, root: str) -> bool:
    return name == root or name.startswith(root + ".")


def allowed(name: str) -> None:
    if name == SDK or name.startswith(SDK + "."):
        return
    if name.partition(".")[0] not in sys.stdlib_module_names:
        raise ValueError(name)


def check_source(source: str, package: str, *, facade: bool = False) -> None:
    """Reject dependencies outside the closed SDK and stdlib, even in dead code."""
    tree = ast.parse(source)

    def check_import(name: str) -> None:
        allowed(name)
        if (
            within(package, ARTIFACTS)
            and within(name, SDK)
            and not any(within(name, root) for root in ARTIFACT_DEPS)
        ):
            raise ValueError(name)

    loaders = {"__import__"}
    dynamic_export = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                check_import(item.name)
        if isinstance(node, ast.ImportFrom):
            name = resolve_name("." * node.level + (node.module or ""), package)
            check_import(name)
            for item in node.names:
                if item.name in {"import_module", "__import__"}:
                    loaders.add(item.asname or item.name)
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and facade
            and ast.unparse(node.targets[0]) == "_EXPORTS"
        ):
            dynamic_export = True
            for target in ast.literal_eval(node.value).values():
                check_import(target)
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        if (isinstance(fn, ast.Name) and fn.id in loaders) or (
            isinstance(fn, ast.Attribute) and fn.attr in {"import_module", "__import__"}
        ):
            if dynamic_export and ast.unparse(node) == "import_module(module)":
                continue
            if (
                not node.args
                or not isinstance(node.args[0], ast.Constant)
                or not isinstance(node.args[0].value, str)
            ):
                raise ValueError(ast.unparse(node))
            check_import(resolve_name(node.args[0].value, package))


class ImportBoundary:
    def __init__(self, name: str) -> None:
        self.artifacts_only = within(name, ARTIFACTS)

    def forbidden(self, name: str) -> bool:
        if within(name, "loushang.harness"):
            return True
        # Python loads the parent package before any leaf.
        return (
            self.artifacts_only
            and name.startswith(SDK + ".")
            and not any(within(name, root) for root in ARTIFACT_DEPS)
        )

    def find_spec(self, fullname: str, *args: object) -> None:
        if self.forbidden(fullname):
            raise AssertionError(fullname)


def inspect_api(value: object, seen: set[int]) -> None:
    if id(value) in seen:
        return
    seen.add(id(value))
    if isinstance(value, (list, tuple)):
        for element in value:
            inspect_api(element, seen)
        return
    if isinstance(value, typing.ForwardRef):
        raise ValueError(value)
    module = getattr(value, "__module__", None)
    if module:
        allowed(module)
    origin = typing.get_origin(value)
    if origin:
        inspect_api(origin, seen)
        for arg in typing.get_args(value):
            inspect_api(arg, seen)
    if isinstance(value, typing.TypeVar):
        inspect_api(value.__bound__, seen)
        inspect_api(value.__constraints__, seen)
    if not module or not module.startswith(SDK):
        return
    if not (inspect.isclass(value) or inspect.isfunction(value)):
        inspect_api(type(value), seen)
        return
    for hint in typing.get_type_hints(value, include_extras=True).values():
        inspect_api(hint, seen)
    if inspect.isclass(value):
        for parent in value.__bases__:
            inspect_api(parent, seen)
        for name, member in vars(value).items():
            if name.startswith("_") and name not in {"__init__", "__call__"}:
                continue
            if isinstance(member, (classmethod, staticmethod)):
                member = member.__func__
            if isinstance(member, property):
                member = member.fget
            if inspect.isfunction(member):
                inspect_api(member, seen)


def probe(name: str) -> None:
    boundary = ImportBoundary(name)
    sys.meta_path.insert(0, boundary)
    mod: ModuleType = import_module(name)
    assert Path(mod.__file__ or "").resolve().is_relative_to(ROOT)
    if name == SDK + ".__main__":
        from tempfile import TemporaryDirectory

        from plugin_sdk_snapshot import artifacts, cli_options

        assert set(cli_options()) == {
            "init", "check", "validate", "validate-coding-wheel", "conformance",
            "init-coding-skill", "init-coding-prompt", "init-coding-theme",
            "build-coding-skill", "build-coding-prompt", "build-coding-theme",
            "build-coding-worker-candidate",
        }
        with TemporaryDirectory() as temp:
            artifacts(Path(temp) / "plugin")
    if name == SDK:
        assert mod._EXPORTS.keys() == set(mod.__all__)
    seen: set[int] = set()
    for key in getattr(mod, "__all__", ()):
        inspect_api(getattr(mod, key), seen)
    assert not any(boundary.forbidden(n) for n in sys.modules)


def main() -> None:
    for statement in (
        "import loushang.harness as host",
        "from ..harness import x",
        "from importlib import import_module as load; load('loushang.harness')",
        "import importlib as i; i.import_module('..harness', __package__)",
        "__import__(unknown)",
        "_EXPORTS = {'x': 'loushang.harness'}",
    ):
        try:
            check_source(statement, SDK, facade=True)
        except ValueError:
            continue
        raise AssertionError(statement)
    check_source("from pathlib import Path; import email.policy", SDK)

    class Host:
        __module__ = "loushang.harness.fixture"

    try:
        inspect_api(typing.Callable[[list[Host]], str], set())
    except ValueError:
        pass
    else:
        raise AssertionError("nested host type accepted")
    for statement in (
        "from loushang.plugin import package",
        "from ...authoring import compiler",
        "if False: import loushang.plugin.sdk as sdk",
        "def f(): import loushang.plugin.runtime",
    ):
        try:
            check_source(statement, ARTIFACTS + ".packages")
        except ValueError:
            continue
        raise AssertionError(statement)
    files = sorted(ROOT.rglob("*.py"))
    assert (ROOT / "artifacts/packages/spec.py") in files
    for path in files:
        mod = ".".join(path.relative_to(ROOT.parents[1]).with_suffix("").parts)
        package = mod.rpartition(".")[0]
        name = mod.removesuffix(".__init__")
        check_source(path.read_text(), package, facade=name == SDK)
        subprocess.run([sys.executable, __file__, name], check=True)
    print(f"Verified {len(files)} isolated modules and negative controls")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        probe(sys.argv[1])
    else:
        main()
