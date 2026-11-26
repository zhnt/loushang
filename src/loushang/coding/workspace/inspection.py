"""On-demand inspection of a registered Coding workspace."""

from __future__ import annotations

import json
import re
import tomllib
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from loushang.ai.types import ToolResultMessage
from loushang.harness.workspace.git import (
    inspect_git_workspace,
)
from loushang.harness.workspace.git import (
    read_workspace_preview_text as _text,
)


def _toolchains(root: Path) -> list[dict[str, str]]:
    tools = []
    python = _text(root / "pyproject.toml")
    venv = root / ".venv"
    config = "" if venv.is_symlink() else _text(venv / "pyvenv.cfg")
    python_version = _text(root / ".python-version").strip()
    if python or config or python_version or (root / "requirements.txt").is_file():
        try:
            requirement = tomllib.loads(python).get("project", {}).get("requires-python", "")
        except (AttributeError, ValueError):
            requirement = ""
        version = next((line.partition("=")[2].strip() for line in config.splitlines()
                        if line.partition("=")[0].strip() == "version"), "")
        tools.append({"name": "Python", "declared": str(requirement or python_version)[:120],
                      "detected": version[:120], "environment": ".venv" if config else ""})
    package = _text(root / "package.json")
    node_version = (_text(root / ".node-version") or _text(root / ".nvmrc")).strip()
    if package or node_version:
        try:
            node = json.loads(package).get("engines", {}).get("node", "")
        except (AttributeError, ValueError):
            node = ""
        tools.append({"name": "Node.js", "declared": str(node or node_version)[:120]})
    module = _text(root / "go.mod")
    if module:
        version = next((line[3:].strip() for line in module.splitlines() if line.startswith("go ")), "")
        tools.append({"name": "Go", "declared": version[:120]})
    maven = _text(root / "pom.xml")
    if maven or any((root / item).is_file() for item in ("build.gradle", "build.gradle.kts")):
        java = _text(root / ".java-version").strip()
        if not java:
            release = re.search(r"<(maven\.compiler\.release|java\.version)>\s*([\w.-]+)\s*</\1>", maven)
            java = release[2] if release else ""
        tools.append({"name": "Java", "declared": java[:120]})
    return tools


def inspect_workspace(root: Path) -> dict[str, Any]:
    return {"toolchains": _toolchains(root), **inspect_git_workspace(root)}


def inspect_session_changes(root: Path, messages: Iterable[object]) -> dict[str, object]:
    """Summarize recorded tool effects when the project has no Git baseline."""
    files: dict[str, dict[str, object]] = {}
    patches: list[str] = []
    remaining = 4500
    limited = False
    for message in messages:
        if not isinstance(message, ToolResultMessage) or message.is_error:
            continue
        if message.tool_name not in {"write", "edit"} or not isinstance(message.details, dict):
            continue
        path = message.details.get("path")
        if not isinstance(path, str):
            continue
        relative = Path(path)
        if not relative.is_absolute() or ".." in relative.parts or not relative.is_relative_to(root):
            continue
        name = relative.relative_to(root).as_posix()
        if len(json.dumps(name, ensure_ascii=False).encode()) > 320 or (name not in files and len(files) >= 60):
            limited = True
            continue
        patch = message.details.get("diff")
        operation = message.details.get("operation")
        item = files.setdefault(name, {"path": name, "added": 0, "removed": 0, "created": operation == "create"})
        if not isinstance(patch, str) or not patch:
            item["added"] = item["removed"] = None
            continue
        lines = patch.splitlines()
        for key, prefix in (("added", "+"), ("removed", "-")):
            count = item[key]
            if isinstance(count, int):
                item[key] = count + sum(line.startswith(prefix) for line in lines[2:])
        rendered = ("\n".join([f"--- {name}", f"+++ {name}", *lines[2:]]) + "\n").encode()
        if remaining > 0:
            patches.append(rendered[:remaining].decode(errors="ignore"))
        limited |= len(rendered) > remaining
        remaining = max(0, remaining - len(rendered))
    return {"sessionChanges": list(files.values()), "sessionDiff": "".join(patches), "limited": limited}
