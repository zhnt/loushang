"""Admit repository task inputs using the existing checked workspace readers."""

from __future__ import annotations

import json
import math
import stat
from collections.abc import Callable, Mapping
from os import stat_result
from pathlib import Path
from types import MappingProxyType
from typing import ClassVar

from loushang.harness.workspace.git import observe_git_inventory
from loushang.harness.workspace.inspection import (
    FrozenWorkspaceTask,
    checked_workspace_bytes,
    checked_workspace_targets,
    verify_protected_inputs,
)
from loushang.harnesswork.goal import GoalError, Requirement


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


def read_repository_planning_limits(
    read_manifest: Callable[[], bytes],
    *,
    defaults: Mapping[str, int],
    decode_closeout: Callable[[object], Mapping[str, int]],
) -> dict[str, int]:
    """Read closeout limits from the checked manifest bytes for both Goal routes."""
    config = json.loads(read_manifest())
    if "closeout_budget" not in config:
        return dict(defaults)
    return {
        **defaults,
        **decode_closeout(config["closeout_budget"]),
        "inspect_intents": 1,
        "repair_intents": 1,
        "verification_intents": 1,
        "review_intents": 1,
        "check_intents": 0,
    }


class RepositoryTaskInputs:
    """An explicitly selected accepted package, never discovered from model text."""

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
            self.root, observe_git_inventory(self.root), self.config["workspace_start"], self.allowed,
            admit_file=is_task_file, error_type=GoalError,
        )

    def material(self):
        return {
            "acceptance": self.config["requirements"],
            "allowed_files": self.allowed,
            "files": self._read_material_files(),
        }

    def _read_material_files(self):
        return self.read_files(self.readable, None)

    def read_files(self, names, snapshot):
        return {name: (self.root / name).read_text() for name in names}


class FrozenRepositoryTaskInputs(RepositoryTaskInputs):
    """Admit the strict Hosted task and hold its frozen workspace sources."""

    _hosted_requirement_ids: ClassVar[frozenset[str]]
    _hosted_requirement_error: ClassVar[str]
    _decode_hosted_closeout_budget: ClassVar[Callable[[object], Mapping[str, int]]]

    def __init__(self, manifest, expected_digest):
        self.path = manifest.resolve()
        self.digest = expected_digest
        raw = self._read_manifest()
        config = json.loads(raw)
        require_accepted_manifest(config)
        rows = config["requirements"]
        self._require_hosted_requirements(rows)
        self._require_closeout_budget(config.get("closeout_budget"))
        if any(not Path(config[k]).is_absolute() for k in ("workspace", "temporary_root", "python")):
            raise GoalError("explicit absolute task roots and interpreter required")
        self.root = Path(config["workspace"]).resolve()
        for key in ("allowed_files", "read_files"):
            if not isinstance(config[key], list) or any(
                not isinstance(n, str) for n in config[key]
            ):
                raise GoalError("invalid file set")
        inspections = config["inspect_files"]
        selectors = config["check_selectors"]
        if not isinstance(inspections, dict) or set(inspections) != {
            "reader",
            "operations",
            "tests",
        }:
            raise GoalError("missing required inspect groups")
        if not isinstance(selectors, dict) or "regression" not in selectors:
            raise GoalError("missing full verification selectors")
        for group in (*inspections.values(), *selectors.values()):
            if (
                not isinstance(group, list)
                or not group
                or any(not isinstance(n, str) for n in group)
            ):
                raise GoalError("invalid task group")
        timeout = config["check_timeout_seconds"]
        if (
            type(timeout) not in (int, float)
            or not math.isfinite(timeout)
            or timeout <= 0
        ):
            raise GoalError("invalid check timeout")
        self.allowed, self.readable = (
            tuple(config["allowed_files"]),
            tuple(config["read_files"]),
        )
        if (
            not self.allowed
            or len(set(self.allowed)) != len(self.allowed)
            or len(set(self.readable)) != len(self.readable)
        ):
            raise GoalError("invalid file set")
        if (
            not set(self.allowed)
            <= set(self.readable)
            <= set(config["workspace_start"])
        ):
            raise GoalError("file sets outside frozen scope")
        if any(
            not set(group) <= set(self.readable)
            for group in config["inspect_files"].values()
        ):
            raise GoalError("inspect outside read scope")
        self.requirements = tuple(Requirement(r["id"], r["text"]) for r in rows)
        self._inputs = FrozenWorkspaceTask(
            self.path, raw, self.root, self.allowed, self.readable,
            required_protected=frozenset({"method.json", "driver.py", "test_contract.py"}),
            admit_file=is_task_file, error_type=GoalError,
        )
        self.verify()
        self.snapshot()
        self.initial = MappingProxyType(
            self.read_files(self.allowed, config["workspace_start"])
        )

    @property
    def config(self):
        return self._inputs.config

    def verify(self):
        self._inputs.verify()

    def read_files(self, names, snapshot):
        return self._inputs.read_files(names, snapshot, observe=self.snapshot)

    def _read_material_files(self):
        return self.read_files(self.readable, self.snapshot())


    def _require_hosted_requirements(self, rows: list[dict[str, object]]) -> None:
        required = self._hosted_requirement_ids
        if len(rows) != len(required) or {row["id"] for row in rows} != required:
            raise GoalError(self._hosted_requirement_error)
        for row in rows:
            text = row["text"]
            if not isinstance(text, str) or not text.strip():
                raise GoalError("invalid requirement text")

    def _require_closeout_budget(self, budget: object) -> None:
        type(self)._decode_hosted_closeout_budget(budget)

    def require_hosted_environment(
        self, *, workspace: Path, data_root: Path, application_root: Path,
        session_roots: tuple[Path, ...], interpreter: str,
    ) -> None:
        config = self.config
        temporary = Path(config["temporary_root"]).resolve()
        roots = (
            workspace, data_root, application_root, self.path.parent, temporary, *session_roots,
        )
        if self.root != workspace or any(
            left.is_relative_to(right) or right.is_relative_to(left)
            for i, left in enumerate(roots)
            for right in roots[i + 1 :]
        ):
            raise ValueError("repository task and storage roots must not overlap")
        if Path(config["python"]).resolve() != Path(interpreter).resolve():
            raise ValueError("task interpreter must be the trusted host interpreter")
        if not temporary.is_dir():
            raise ValueError("dedicated check temporary root required")
