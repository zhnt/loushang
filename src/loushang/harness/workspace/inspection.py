"""Bounded toolchain and change inspection for an admitted workspace."""

from __future__ import annotations

import hashlib
import json
import re
import tomllib
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass
from functools import partial
from os import stat_result
from pathlib import Path
from typing import Any, cast

from loushang.harness.workspace.paths import (
    WorkspaceOperationGuard,
    resolve_checked_workspace_member,
)

WORKSPACE_CHANGE_LIMIT = 60
WORKSPACE_PATCH_MAX_BYTES = 4500
_WORKSPACE_CHANGE_PATH_MAX_BYTES = 320


def workspace_digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def checked_workspace_bytes(
    data: bytes, expected: str, *, error_type: type[Exception], changed: str,
) -> bytes:
    if workspace_digest(data) != expected:
        raise error_type(changed)
    return data


def verify_protected_inputs(
    expected: Mapping[str, str], resolve: Callable[[str], Path], *, error_type: type[Exception],
) -> None:
    for name, value in expected.items():
        checked_workspace_bytes(resolve(name).read_bytes(), value, error_type=error_type,
                                changed="protected task input changed")


def checked_workspace_targets(
    root: Path, current: Mapping[str, str], baseline: Mapping[str, str],
    allowed: Collection[str], *, admit_file: Callable[[stat_result], bool],
    error_type: type[Exception],
) -> dict[str, str]:
    if set(current) != set(baseline):
        raise error_type("repository file set changed")
    if any(current[name] != value for name, value in baseline.items() if name not in allowed):
        raise error_type("protected repository file changed")
    for name in allowed:
        if not admit_file((root / name).lstat()):
            raise error_type("task target is not a bounded regular file")
    return {name: current[name] for name in allowed}


def read_frozen_workspace_text(
    names: Iterable[str], snapshot: Mapping[str, str], *, allowed: Collection[str],
    readable: Collection[str], baseline: Callable[[], Mapping[str, str]],
    member: Callable[[str], Path], verify: Callable[[], None],
    observe: Callable[[], Mapping[str, str]], error_type: type[Exception],
) -> dict[str, str]:
    """Publish material only after rechecking both its authority and the candidate."""
    with WorkspaceOperationGuard(verify):
        result = {}
        frozen = baseline()
        for name in names:
            if name not in readable:
                raise error_type("material outside read scope")
            data = member(name).read_bytes()
            expected = snapshot[name] if name in allowed else frozen[name]
            result[name] = checked_workspace_bytes(
                data, expected, error_type=error_type, changed="material changed during read",
            ).decode("utf-8")
    if observe() != {name: snapshot[name] for name in allowed}:
        raise error_type("candidate changed during material read")
    return result


@dataclass(frozen=True, slots=True)
class FrozenWorkspaceTask:
    """Own the accepted manifest and checked reads for an admitted task."""

    manifest: Path
    accepted_bytes: bytes
    root: Path
    allowed: tuple[str, ...]
    readable: tuple[str, ...]
    required_protected: frozenset[str]
    admit_file: Callable[[stat_result], bool]
    error_type: type[Exception]

    @property
    def config(self) -> dict[str, Any]:
        """Expose a fresh view without lending the accepted manifest."""
        return cast(dict[str, Any], json.loads(self.accepted_bytes))

    def _member(self, root: Path, name: str, *, directory: bool = False) -> Path:
        return resolve_checked_workspace_member(
            root, name, directory=directory, admit_file=self.admit_file,
            error_type=self.error_type,
        )

    def verify(self) -> None:
        if self.manifest.read_bytes() != self.accepted_bytes:
            raise self.error_type("task manifest changed")
        config = self.config
        protected = config["protected"]
        if not self.required_protected <= set(protected):
            raise self.error_type("missing mandatory protected inputs")
        verify_protected_inputs(
            protected, partial(self._member, self.manifest.parent), error_type=self.error_type,
        )
        physical: set[tuple[int, int]] = set()
        for name in self.readable:
            info = self._member(self.root, name).stat()
            identity = (info.st_dev, info.st_ino)
            if identity in physical:
                raise self.error_type("duplicate physical file")
            physical.add(identity)
        for group in config["check_selectors"].values():
            if not isinstance(group, list) or not group:
                raise self.error_type("invalid check selectors")
            for name in group:
                self._member(self.root, name, directory=True)

    def read_files(
        self, names: Iterable[str], snapshot: Mapping[str, str], *,
        observe: Callable[[], Mapping[str, str]],
    ) -> dict[str, str]:
        return read_frozen_workspace_text(
            names, snapshot, allowed=self.allowed, readable=self.readable,
            baseline=lambda: self.config["workspace_start"],
            member=partial(self._member, self.root),
            verify=self.verify, observe=observe, error_type=self.error_type,
        )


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
