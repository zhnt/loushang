"""One guarded Goal invocation; original Goal/Work remain execution authorities."""
from __future__ import annotations

import time

from loushang.appservice.execution_contract import ExecutionOutcomeV1, ExecutionStatusV1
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

    def _recording_available(self):
        try:
            for batch in self.owner.controller.history.batches:
                if batch.not_submitted:
                    continue
                run = self.owner._work.get_run_for_operation(batch.operation_id)
                if run is None:
                    return False
                record = self.owner._work.get_recording(run.run_id)
                if record.contract is None or record.run.status != run.status:
                    return False
            return True
        except Exception:
            return False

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
            from loushang.coding.hosted._repository_work import drive_repository
            return await drive_repository(self)
        for index in range(self.setup.config.max_advances):
            self.checkpoint()
            if not self._recording_available():
                self.reason = "work_recording_unavailable"
                return ExecutionOutcomeV1(ExecutionStatusV1.FAILED, self.reason)
            state = self.owner.controller.query("calculator")
            if state.status != "active":
                break
            self.reason = "advancing"
            self.advances += 1
            await self.owner.advance("calculator", command_id=f"{self.execution_id}:{index}",
                                     revision=state.revision, epoch=state.epoch)
            self.checkpoint()
            view = await self.owner.query("calculator")
            if not self._recording_available():
                self.reason = "work_recording_unavailable"
                return ExecutionOutcomeV1(ExecutionStatusV1.FAILED, self.reason)
            if view.goal.status == "completed":
                if view.validity == "current" and not view.execution_unresolved:
                    self.reason = "goal_completed"
                    return ExecutionOutcomeV1(ExecutionStatusV1.SUCCEEDED)
                self.reason = "goal_evidence_unavailable"
                return ExecutionOutcomeV1(ExecutionStatusV1.FAILED, self.reason)
            if self.owner.controller.fenced or self.setup.allowance.fenced:
                break
        self.reason = "goal_stopped" if self.advances < self.setup.config.max_advances else "advance_budget_exhausted"
        return ExecutionOutcomeV1(ExecutionStatusV1.FAILED, self.reason)

    async def run(self, control):
        return await self._run_with_deadline(
            self.setup.config.deadline_seconds,
            getattr(self.setup.config, "closeout_reserve_seconds", 0),
        )
