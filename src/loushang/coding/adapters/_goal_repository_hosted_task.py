"""Coding requirements and closeout policy for an admitted Hosted task."""

from __future__ import annotations

import stat as stat

from loushang.harnesswork.goal import GoalError
from loushang.harnesswork.integrations.repository_task import FrozenRepositoryTaskInputs

from ._goal_repository_task import RepositoryTask, require_repository_closeout_budget
from ._goal_repository_task import digest as digest


class HostedRepositoryTask(FrozenRepositoryTaskInputs, RepositoryTask):
    def _require_hosted_requirements(self, rows) -> None:
        if len(rows) != 6 or {r["id"] for r in rows} != {
            f"RC-0{i}" for i in range(1, 7)
        }:
            raise GoalError("hosted task requires unique RC-01 through RC-06")
        if any(not isinstance(r["text"], str) or not r["text"].strip() for r in rows):
            raise GoalError("invalid requirement text")

    def _require_closeout_budget(self, budget: object) -> None:
        require_repository_closeout_budget(
            budget, invalid="hosted task requires closeout budget",
        )
