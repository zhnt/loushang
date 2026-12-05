"""Coding requirements and closeout policy for an admitted Hosted task."""

from __future__ import annotations

import stat as stat
from functools import partial

from loushang.harnesswork.integrations.repository_task import FrozenRepositoryTaskInputs

from ._goal_repository_task import (
    REPOSITORY_REQUIREMENT_IDS,
    RepositoryTask,
    require_repository_closeout_budget,
)
from ._goal_repository_task import digest as digest


class HostedRepositoryTask(FrozenRepositoryTaskInputs, RepositoryTask):
    _hosted_requirement_ids = REPOSITORY_REQUIREMENT_IDS
    _hosted_requirement_error = "hosted task requires unique RC-01 through RC-06"
    _decode_hosted_closeout_budget = staticmethod(partial(
        require_repository_closeout_budget, invalid="hosted task requires closeout budget",
    ))
