"""Private, frozen local repository task inputs; no scheduler or model calls."""

from __future__ import annotations

import hashlib
import json
import stat
from os import stat_result
from pathlib import Path

from loushang.harness.workspace.git import observe_git_inventory as inventory
from loushang.harnesswork.goal import GoalError, Requirement


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def is_task_file(info: stat_result) -> bool:
    return (
        stat.S_ISREG(info.st_mode)
        and info.st_nlink == 1
        and info.st_size <= 1024 * 1024
    )


def require_accepted_manifest(config: dict[str, object]) -> None:
    version = config.get("version")
    if type(version) is not int or version != 1 or config.get("accepted") is not True:
        raise GoalError("repository task package is not accepted")


class RepositoryTask:
    """An explicitly selected accepted package, never discovered from model text."""

    policy_id = "coding-repository-review/v1"

    def __init__(self, manifest: Path, expected_digest: str):
        self.path = manifest.resolve()
        self.digest = expected_digest
        config = self._verified_config()
        require_accepted_manifest(config)
        self.config = config
        self.root = Path(self.config["workspace"]).resolve()
        self.allowed = tuple(self.config["allowed_files"])
        self.readable = tuple(self.config["read_files"])
        if not set(self.allowed) <= set(self.readable):
            raise GoalError("write scope must be readable")
        for name in self.readable:
            path = Path(name)
            if path.is_absolute() or ".." in path.parts or not name:
                raise GoalError("invalid task file scope")
        self.requirements = tuple(
            Requirement(row["id"], row["text"]) for row in self.config["requirements"]
        )

    def verify(self):
        self._verified_config()

    def _read_manifest(self) -> bytes:
        content = self.path.read_bytes()
        if digest(content) != self.digest:
            raise GoalError("task manifest changed")
        return content

    def _verified_config(self):
        config = json.loads(self._read_manifest())
        for name, expected in config["protected"].items():
            path = self.path.parent / name
            if (
                Path(name).is_absolute()
                or ".." in Path(name).parts
                or path.is_symlink()
            ):
                raise GoalError("invalid protected task path")
            if digest(path.read_bytes()) != expected:
                raise GoalError("protected task input changed")
        return config

    def snapshot(self):
        self.verify()
        current = inventory(self.root)
        baseline = self.config["workspace_start"]
        if set(current) != set(baseline):
            raise GoalError("repository file set changed")
        if any(
            current[name] != value
            for name, value in baseline.items()
            if name not in self.allowed
        ):
            raise GoalError("protected repository file changed")
        for name in self.allowed:
            info = (self.root / name).lstat()
            if not is_task_file(info):
                raise GoalError("task target is not a bounded regular file")
        return {name: current[name] for name in self.allowed}

    def material(self):
        return {
            "acceptance": self.config["requirements"],
            "allowed_files": self.allowed,
            "files": self.read_files(self.readable, None),
        }

    def read_files(self, names, snapshot):
        return {name: (self.root / name).read_text() for name in names}
