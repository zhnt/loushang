"""Coding policy and the original Repository Goal task entry points."""

from __future__ import annotations

import hashlib as hashlib

from loushang.harness.workspace.git import observe_git_inventory
from loushang.harness.workspace.inspection import workspace_digest
from loushang.harnesswork.goal.tasks import decode_closeout_budget_v1
from loushang.harnesswork.integrations.repository_task import (
    RepositoryTaskInputs,
)
from loushang.harnesswork.integrations.repository_task import (
    is_task_file as is_task_file,
)
from loushang.harnesswork.integrations.repository_task import (
    require_accepted_manifest as require_accepted_manifest,
)

inventory = observe_git_inventory
REPOSITORY_REQUIREMENT_IDS = frozenset(f"RC-0{i}" for i in range(1, 7))


def require_repository_closeout_budget(value: object, *, invalid: str) -> dict[str, int]:
    return decode_closeout_budget_v1(value, max_work_intents=6, max_planning_intents=2, invalid=invalid)


def digest(value: bytes) -> str:
    return workspace_digest(value)


class RepositoryTask(RepositoryTaskInputs):
    """The local Coding Repository Goal policy over admitted repository inputs."""

    policy_id = "coding-repository-review/v1"
