"""Coding policy and the original Repository Goal task entry points."""

from __future__ import annotations

from functools import partial

from loushang.harnesswork.goal.tasks import (
    TrustedReviewRecord,
    decode_closeout_budget_v1,
)
from loushang.harnesswork.integrations.repository_task import (
    FrozenRepositoryTaskInputs,
    RepositoryTaskInputs,
)

REPOSITORY_REQUIREMENT_IDS = frozenset(f"RC-0{i}" for i in range(1, 7))
REPOSITORY_REVIEW = TrustedReviewRecord(
    requirements=REPOSITORY_REQUIREMENT_IDS,
    approval_coverage=frozenset({"RC-05", "RC-06"}),
)


require_repository_closeout_budget = partial(
    decode_closeout_budget_v1, max_work_intents=6, max_planning_intents=2,
)


class RepositoryTask(RepositoryTaskInputs):
    """The local Coding Repository Goal policy over admitted repository inputs."""

    policy_id = "coding-repository-review/v1"


class HostedRepositoryTask(FrozenRepositoryTaskInputs, RepositoryTask):
    _hosted_requirement_ids = REPOSITORY_REQUIREMENT_IDS
    _hosted_requirement_error = "hosted task requires unique RC-01 through RC-06"
    _decode_hosted_closeout_budget = staticmethod(partial(
        require_repository_closeout_budget, invalid="hosted task requires closeout budget",
    ))
