"""Product inputs for the shared Hosted Goal invocation."""
from __future__ import annotations

import time
from functools import partial

from loushang.apphost.integrations.session_control import _HostedGoalCloseout
from loushang.coding.adapters.goal import CodingGoal
from loushang.coding.hosted.execution import _HostedGoalInvocation


class GoalInvocation(_HostedGoalInvocation[CodingGoal]):
    def __init__(self, owner, session, setup, execution_id, cancel_requested):
        super().__init__(
            owner, session, execution_id,
            clock=lambda: time.monotonic(), cancel_requested=cancel_requested,
            goal_id=setup.goal_id, profile_id=setup.profile_id, limits=setup.config,
            allowance=setup.allowance, provider_attempts=1,
            initialize=lambda: self.owner._initialize_borrowed(session, setup.allowance, setup.policy),
            create=lambda goal_id, **fields: self.owner.create(goal_id, **fields),
            query=lambda goal_id: self.owner.query(goal_id),
            closeout=_HostedGoalCloseout(
                read_initial_material=self._read_initial_repository,
                current_inventory=lambda: self.setup.repository.task.snapshot(),
                verify_current=lambda goal_id, **fields: self.owner.verify_current(goal_id, **fields),
                request_review=self._review_repository,
            ) if setup.repository is not None else None,
        )
        self.setup = setup

    def _read_initial_repository(self):
        task = self.setup.repository.task
        return task.read_files(task.allowed, task.config["workspace_start"])

    async def _review_repository(self):
        from loushang.coding.adapters._goal_repository_review import REPOSITORY_REVIEW
        from loushang.coding.hosted._repository_work import review_material

        setup, owner = self.setup, self.owner
        config = setup.config
        return await self._request_trusted_goal_review(
            config.max_advances, read_material=partial(review_material, owner, setup.goal_id),
            reviewer=config.reviewer, reviewer_id=config.reviewer_id, record=REPOSITORY_REVIEW,
            read_basis=owner.review_basis, submit_review=owner.submit_review,
        )
