"""Run repository documentation invariants without pytest or product imports."""

from __future__ import annotations

import argparse
import json
import os
import re
import runpy
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
LINK = re.compile(r"!?\[[^\]]*\]\((<[^>]+>|[^\s)]+)(?:\s+[^)]*)?\)")
LINE_SUFFIX = re.compile(r":\d+$")


def is_governed_doc(path: Path, *, docs_root: Path) -> bool:
    """Return whether a Markdown file belongs to the full-tree link gate."""
    relative = path.relative_to(docs_root)
    return "history" not in relative.parts[:-1]


def check_links(path: Path, *, root: Path = ROOT) -> list[str]:
    errors = []
    text = re.sub(
        r"(?ms)^\s*(```|~~~).*?^\s*\1[^\n]*$", "", path.read_text(encoding="utf-8")
    )
    for raw in LINK.findall(text):
        target = raw.strip("<>")
        parsed = urlsplit(target)
        if parsed.scheme or parsed.netloc or not parsed.path:
            continue
        # Source references such as path/to/file.py:123 point to a line in an
        # existing file; validate the file path without the line suffix.
        file_path = LINE_SUFFIX.sub("", unquote(parsed.path))
        resolved = (path.parent / file_path).resolve()
        if not resolved.is_relative_to(root) or not resolved.exists():
            errors.append(f"{path.relative_to(root)}: invalid repository link {target}")
    return errors


def check_tree_links(*, root: Path = ROOT) -> list[str]:
    """Check local links across governed docs, excluding history/ subtrees."""
    docs_root = root / "docs"
    errors = []
    for path in sorted(docs_root.rglob("*.md")):
        if is_governed_doc(path, docs_root=docs_root):
            errors.extend(check_links(path, root=root))
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--plan-env", action="store_true")
    args = parser.parse_args()
    if args.plan and args.plan_env:
        parser.error("--plan and --plan-env are mutually exclusive")
    # These existing invariants are pure, zero-argument assertions. Reuse them
    # without pytest's collection/conftest or importing the product. Source graph
    # freshness has its own job and is intentionally excluded here.
    namespace = runpy.run_path(
        str(ROOT / "tests/architecture/test_architecture_documentation.py")
    )
    functions = [
        value
        for name, value in namespace.items()
        if name.startswith("test_")
        and callable(value)
        and name != "test_generated_current_package_dependencies_are_fresh"
    ]
    if not functions:
        raise RuntimeError("no documentation invariants found")
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.TestSuite(
            unittest.FunctionTestCase(function) for function in functions
        )
    )
    if not result.wasSuccessful():
        raise SystemExit(1)
    errors = check_tree_links(root=ROOT)
    if args.plan or args.plan_env:
        plan = json.loads(os.environ["CI_PLAN"] if args.plan_env else args.plan.read_text())
        for relative in plan["paths"]:
            path = ROOT / relative
            if (
                path.suffix == ".md"
                and path.is_file()
                and path.is_relative_to(ROOT / "docs")
                and is_governed_doc(path, docs_root=ROOT / "docs")
            ):
                errors.extend(check_links(path))
    if errors:
        raise SystemExit("\n".join(sorted(set(errors))))


if __name__ == "__main__":
    main()
