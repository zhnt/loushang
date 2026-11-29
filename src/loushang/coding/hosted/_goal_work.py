"""One guarded Goal invocation; original Goal/Work remain execution authorities."""
from __future__ import annotations

import time
from functools import partial

from loushang.coding.adapters.goal import CodingGoal
from loushang.coding.hosted.execution import _HostedGoalInvocation


class GoalInvocation(_HostedGoalInvocation[CodingGoal]):
    def __init__(self, owner, session, setup, execution_id, cancel_requested):
        super().__init__(
            owner, session, execution_id,
            clock=lambda: time.monotonic(), cancel_requested=cancel_requested,
            phase_active=setup.repository is not None,
        )
        self.setup = setup

    @property
    def _goal_id(self) -> str:
        return self.setup.goal_id

    def _bind_budget(self):
        setup = self.setup
        if setup.repository is not None:
            config = setup.config
            setup.allowance.bind_hosted_budget(
                dict(version=1, profile=setup.profile_id, deadline_seconds=config.deadline_seconds,
                     closeout_reserve_seconds=config.closeout_reserve_seconds,
                     max_model_calls=config.max_model_calls, max_output_tokens=config.max_output_tokens,
                     max_advances=config.max_advances, provider_attempts=1),
                self.budget_snapshot, self.checkpoint,
            )

    @property
    def model_deadline(self):
        return self.phase_deadline

    @model_deadline.setter
    def model_deadline(self, value):
        self.phase_deadline = value

    @property
    def model_stage(self):
        return self.phase_active

    @model_stage.setter
    def model_stage(self, value):
        self.phase_active = value

    def budget_snapshot(self):
        now = time.monotonic()
        return dict(advances_including_current_command=self.advances,
                    model_seconds_remaining=max(0, int(self.model_deadline - now)),
                    business_seconds_remaining=max(0, int(self.deadline - now)))

    async def _drive(self):
        self.checkpoint()
        self.initializing = True
        self.reason = "initializing"
        try:
            if self.setup.repository is not None:
                task = self.setup.repository.task
                task.read_files(task.allowed, task.config["workspace_start"])
                self.checkpoint()
            await self.owner._initialize_borrowed(self.session, self.setup.allowance, self.setup.policy)
            self.checkpoint()
            self.owner.create(self.setup.goal_id, command_id=f"{self.execution_id}:create")
            self.initialized = True
        finally:
            self.initializing = False
            self.initialization_failed = not self.initialized
        if self.setup.repository is not None:
            from loushang.coding.adapters._goal_repository_review import (
                REPOSITORY_REVIEW,
            )
            from loushang.coding.hosted._repository_work import review_material

            setup, owner = self.setup, self.owner
            config = setup.config
            return await self._drive_verification_closeout(
                config.max_advances,
                query=owner.query,
                allowance=setup.allowance,
                current_inventory=setup.repository.task.snapshot,
                verify_current=owner.verify_current,
                request_review=partial(
                    self._request_trusted_goal_review,
                    config.max_advances,
                    read_material=partial(review_material, owner, setup.goal_id),
                    reviewer=config.reviewer,
                    reviewer_id=config.reviewer_id,
                    record=REPOSITORY_REVIEW,
                    read_basis=owner.review_basis,
                    submit_review=owner.submit_review,
                ),
            )
        return await self._drive_bounded_advances(
            self.setup.config.max_advances, self.owner.query, self.setup.allowance,
        )

    async def run(self, control):
        return await self._run_with_deadline(
            self.setup.config.deadline_seconds,
            getattr(self.setup.config, "closeout_reserve_seconds", 0),
        )
