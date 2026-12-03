"""Strict server admission and checked material reads for the hosted profile only."""

from __future__ import annotations

import json
import math
import stat as stat
from pathlib import Path
from types import MappingProxyType

from loushang.harness.workspace.inspection import FrozenWorkspaceTask
from loushang.harnesswork.goal import GoalError, Requirement

from ._goal_repository_task import (
    RepositoryTask,
    is_task_file,
    require_accepted_manifest,
    require_repository_closeout_budget,
)
from ._goal_repository_task import (
    digest as digest,
)


class HostedRepositoryTask(RepositoryTask):
    def __init__(self, manifest, expected_digest):
        self.path = manifest.resolve()
        self.digest = expected_digest
        raw = self._read_manifest()
        config = json.loads(raw)
        require_accepted_manifest(config)
        rows = config["requirements"]
        if len(rows) != 6 or {r["id"] for r in rows} != {
            f"RC-0{i}" for i in range(1, 7)
        }:
            raise GoalError("hosted task requires unique RC-01 through RC-06")
        if any(not isinstance(r["text"], str) or not r["text"].strip() for r in rows):
            raise GoalError("invalid requirement text")
        require_repository_closeout_budget(
            config.get("closeout_budget"),
            invalid="hosted task requires closeout budget",
        )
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

    def material(self):
        return {
            "acceptance": self.config["requirements"],
            "allowed_files": self.allowed,
            "files": self.read_files(self.readable, self.snapshot()),
        }
