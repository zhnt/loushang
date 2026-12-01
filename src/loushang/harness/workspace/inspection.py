"""Bounded toolchain and change inspection for an admitted workspace."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from typing import Any

WORKSPACE_CHANGE_LIMIT = 60
WORKSPACE_PATCH_MAX_BYTES = 4500
_WORKSPACE_CHANGE_PATH_MAX_BYTES = 320


def workspace_change_name_fits(name: str) -> bool:
    return len(json.dumps(name, ensure_ascii=False).encode()) <= _WORKSPACE_CHANGE_PATH_MAX_BYTES


def read_workspace_preview_text(path: Path, limit: int = 64 * 1024) -> str:
    """Read a bounded regular text file for read-only workspace inspection."""
    try:
        if path.is_symlink() or not path.is_file():
            return ""
        with path.open("rb") as file:
            data = file.read(limit + 1)
        return data.decode("utf-8") if len(data) <= limit and b"\0" not in data else ""
    except (OSError, UnicodeError):
        return ""


def _toolchains(root: Path) -> list[dict[str, str]]:
    tools = []
    python = read_workspace_preview_text(root / "pyproject.toml")
    venv = root / ".venv"
    config = "" if venv.is_symlink() else read_workspace_preview_text(venv / "pyvenv.cfg")
    python_version = read_workspace_preview_text(root / ".python-version").strip()
    if python or config or python_version or (root / "requirements.txt").is_file():
        try:
            requirement = tomllib.loads(python).get("project", {}).get("requires-python", "")
        except (AttributeError, ValueError):
            requirement = ""
        version = next((line.partition("=")[2].strip() for line in config.splitlines()
                        if line.partition("=")[0].strip() == "version"), "")
        tools.append({"name": "Python", "declared": str(requirement or python_version)[:120],
                      "detected": version[:120], "environment": ".venv" if config else ""})
    package = read_workspace_preview_text(root / "package.json")
    node_version = (read_workspace_preview_text(root / ".node-version") or read_workspace_preview_text(root / ".nvmrc")).strip()
    if package or node_version:
        try:
            node = json.loads(package).get("engines", {}).get("node", "")
        except (AttributeError, ValueError):
            node = ""
        tools.append({"name": "Node.js", "declared": str(node or node_version)[:120]})
    module = read_workspace_preview_text(root / "go.mod")
    if module:
        version = next((line[3:].strip() for line in module.splitlines() if line.startswith("go ")), "")
        tools.append({"name": "Go", "declared": version[:120]})
    maven = read_workspace_preview_text(root / "pom.xml")
    if maven or any((root / item).is_file() for item in ("build.gradle", "build.gradle.kts")):
        java = read_workspace_preview_text(root / ".java-version").strip()
        if not java:
            release = re.search(r"<(maven\.compiler\.release|java\.version)>\s*([\w.-]+)\s*</\1>", maven)
            java = release[2] if release else ""
        tools.append({"name": "Java", "declared": java[:120]})
    return tools


def inspect_workspace(root: Path) -> dict[str, Any]:
    from loushang.harness.workspace.git import inspect_git_workspace

    return {"toolchains": _toolchains(root), **inspect_git_workspace(root)}
