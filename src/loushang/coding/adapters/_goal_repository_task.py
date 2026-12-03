"""Private, frozen local repository task inputs; no scheduler or model calls."""

from __future__ import annotations

import hashlib as hashlib
import json
import stat
from os import stat_result
from pathlib import Path

from loushang.harness.workspace.git import observe_git_inventory as inventory
from loushang.harness.workspace.inspection import (
    checked_workspace_bytes,
    checked_workspace_targets,
    verify_protected_inputs,
    workspace_digest,
)
from loushang.harnesswork.goal import GoalError, Requirement
from loushang.harnesswork.goal.tasks import decode_closeout_budget_v1


def require_repository_closeout_budget(value: object, *, invalid: str) -> dict[str, int]:
    return decode_closeout_budget_v1(value, max_work_intents=6, max_planning_intents=2, invalid=invalid)


def digest(value: bytes) -> str:
    return workspace_digest(value)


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
        return checked_workspace_bytes(self.path.read_bytes(), self.digest, error_type=GoalError,
                                       changed="task manifest changed")

    def _verified_config(self):
        config = json.loads(self._read_manifest())

        def protected_member(name: str) -> Path:
            path = self.path.parent / name
            if Path(name).is_absolute() or ".." in Path(name).parts or path.is_symlink():
                raise GoalError("invalid protected task path")
            return path

        verify_protected_inputs(config["protected"], protected_member, error_type=GoalError)
        return config

    def snapshot(self):
        self.verify()
        return checked_workspace_targets(
            self.root, inventory(self.root), self.config["workspace_start"], self.allowed,
            admit_file=is_task_file, error_type=GoalError,
        )

    def material(self):
        return {
            "acceptance": self.config["requirements"],
            "allowed_files": self.allowed,
            "files": self.read_files(self.readable, None),
        }

    def read_files(self, names, snapshot):
        return {name: (self.root / name).read_text() for name in names}
