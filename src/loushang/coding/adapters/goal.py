"""Opt-in Coding Goal compatibility and current-Session bindings.

open owns its original SDK Session; attach borrows the supplied Session and
preserves its baseline configuration. Both use the same Work/Goal bridge and
writer-last resource scope without another execution queue.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Any

from loushang.coding import create_agent_session_runtime
from loushang.coding.adapters._goal_calculator import (
    POLICY_ID,
    REQUIREMENTS,
    CalculatorPolicy,
    initial_metadata,
)
from loushang.coding.adapters._goal_store import (
    GoalJournal,
)
from loushang.coding.adapters._goal_store import (
    goal_journal_path as goal_journal_path,
)
from loushang.coding.adapters._goal_store import (
    open_goal_transcript_reader as _open_goal_transcript_reader,
)
from loushang.coding.adapters._goal_work_sources import (
    GoalWorkSourceCleanupError as GoalWorkSourceCleanupError,
)
from loushang.coding.adapters._goal_work_sources import (
    GoalWorkSourceView as GoalWorkSourceView,
)
from loushang.coding.adapters._goal_work_sources import (
    read_goal_work_sources as read_goal_work_sources,
)
from loushang.coding.adapters._verification_work import (
    _OPERATION,
    CodingVerificationExecutor,
)
from loushang.foundation.platform_paths import (
    resolve_platform_home as resolve_platform_home,
)
from loushang.harness.transcript.source_reader import (
    TranscriptSourceReader as TranscriptSourceReader,
)
from loushang.harnesswork.goal import GoalHeader, GoalState
from loushang.harnesswork.goal.contracts import GoalFacts as GoalFacts
from loushang.harnesswork.goal.records import plain
from loushang.harnesswork.goal.records import replay as replay
from loushang.harnesswork.integrations.goal_store import (
    _open_cold_goal_records as _open_cold_goal_records,
)
from loushang.harnesswork.integrations.goal_store import (
    _read_cold_goal_history as _read_cold_goal_history,
)
from loushang.harnesswork.integrations.goal_store import (
    _read_goal_work_log as _read_goal_work_log,
)
from loushang.harnesswork.integrations.goal_store import (
    goal_work_log_path as _goal_work_log_path,  # noqa: F401
)
from loushang.harnesswork.integrations.goal_store import (
    inspect_cold_goal,
    inspect_goal_in_session,
)
from loushang.harnesswork.integrations.planning import observe_cold_planning_trace
from loushang.harnesswork.integrations.session import SessionWorkRuntime
from loushang.harnesswork.integrations.session_goal import (
    SessionGoalExecutionProfile,
    _SessionGoalLifetime,
)
from loushang.harnesswork.integrations.session_goal import (
    SessionGoalPrompt as SessionGoalPrompt,
)
from loushang.harnesswork.integrations.transcript import (
    WorkTranscriptSource as WorkTranscriptSource,
)

from .harnesswork import CODING_WORK_PROFILE


@dataclass(frozen=True)
class CodingGoalView:
    goal: GoalState
    validity: str
    reason: str
    execution_unresolved: bool = False
    planning: dict[str, object] | None = None


def _view(state, assessment, *, unresolved=False, busy=False) -> CodingGoalView:
    validity = (
        "unknown"
        if unresolved or busy
        else "current"
        if assessment.status == "satisfied"
        else assessment.proof.get("validity", "unknown")
        if assessment.status == "needs_user"
        else "outdated"
        if state.status == "completed"
        else "not_satisfied"
    )
    return CodingGoalView(state, validity, assessment.reason, unresolved)


class GoalConstructionError(RuntimeError):
    """Construction failed and its cleanup owner must be retained for close."""

    def __init__(self, owner: CodingGoal, error: BaseException):
        super().__init__("Goal construction cleanup pending")
        self.owner, self.error = owner, error


_GOAL_EXECUTION_PROFILE = SessionGoalExecutionProfile(
    label="calculator Goal", file_tools=("read", "edit", "write"), command_tool="bash",
)
_validate_goal_session = _GOAL_EXECUTION_PROFILE.require_session


def _ordinary_goal_transport(session):
    from loushang.ai.api import stream

    return _GOAL_EXECUTION_PROFILE.ordinary_transport(session, standard_stream=stream)


class CodingGoal(_SessionGoalLifetime):
    """A retained profile owner. Use open() or attach(); retain failed cleanup owners."""

    _goal_close_task_name = "coding-goal-close"
    _goal_label = "Coding Goal"
    _goal_queued_input_phase = "repair"
    _goal_verification_operation = _OPERATION
    _goal_unprepared_error = "unprepared Coding Goal operation"

    _goal_execution_profile = _GOAL_EXECUTION_PROFILE

    def __init__(self, workspace: Path, data_root: Path):
        super().__init__(workspace, data_root)
        self._session: Any = None
        self._policy: Any = None
        self._work: Any = None
        self._session_work: SessionWorkRuntime | None = None

    @classmethod
    async def open(
        cls,
        *,
        workspace: Path,
        data_root: Path,
        model=None,
        session_id: str | None = None,
        stream_fn=None,
        approval_resolver=None,
        tool_policy_evaluator=None,
        model_planning: bool = False,
        transcript_retained_until: datetime | None = None,
    ) -> CodingGoal:
        return await cls._open(
            workspace=workspace,
            data_root=data_root,
            model=model,
            session_id=session_id,
            stream_fn=stream_fn,
            approval_resolver=approval_resolver,
            tool_policy_evaluator=tool_policy_evaluator,
            model_planning=model_planning,
            transcript_retained_until=transcript_retained_until,
        )

    @classmethod
    async def attach(
        cls, *, session, max_model_calls: int | None = None, max_output_tokens: int | None = None,
    ) -> CodingGoal:
        """Bind the finite planning profile to an existing writable Session.

        The caller retains Session ownership and its baseline configuration.
        This explicit entry creates Goal history, never another Session.
        Optional limits belong to this execution owner, not Session settings.
        """
        return await cls._attach(session=session, max_model_calls=max_model_calls,
                                 max_output_tokens=max_output_tokens)

    @classmethod
    async def _attach(cls, *, session, max_model_calls=None, max_output_tokens=None, profile=None):
        from ._goal_planning_limits import PlanningCallAllowance

        return await cls._attach_current_goal(
            session=session, read_transport=_ordinary_goal_transport,
            new_allowance=lambda transport, checkpoint: PlanningCallAllowance.from_stream(
                transport, total_limit=max_model_calls, max_output_tokens=max_output_tokens,
                checkpoint=checkpoint,
            ),
            error_type=GoalConstructionError, profile=profile,
        )

    @classmethod
    async def _open(
        cls,
        *,
        workspace: Path,
        data_root: Path,
        model=None,
        session_id: str | None = None,
        stream_fn=None,
        approval_resolver=None,
        tool_policy_evaluator=None,
        model_planning: bool = False,
        profile=None,
        transcript_retained_until: datetime | None = None,
    ) -> CodingGoal:
        from ._goal_planning_limits import PlanningCallAllowance

        def open_runtime(directory, transport, policy):
            return create_agent_session_runtime(
                session_dir=directory,
                model=model,
                stream_fn=transport,
                active_tool_names=["read", "edit", "write"],
                allowed_tool_names=["read", "edit", "write", "bash"],
                composition_set="coding-standard",
                enable_multiagent=False,
                approval_resolver=approval_resolver,
                tool_policy_evaluator=policy,
                system_prompt=profile.system_prompt
                if profile is not None
                else (
                    "Pursue the supplied finite Coding Goal. In planning turns, choose "
                    "a next action and revisable route using current evidence; return "
                    "only the required JSON and do not call tools. In Method execution "
                    "turns follow the explicit step, changing only calculator.py. "
                    "Do not modify requirements, tests, Method or permissions. "
                    "Only independent verification can establish Goal completion."
                    if model_planning
                    else "You repair a finite integer calculator using the supplied explicit Method. "
                    "Use read/edit/write file tools only. Change only calculator.py. "
                    "Do not change tests, Method or project paths. Do not claim Goal completion."
                ),
            )

        return await cls._open_owned_goal(
            workspace=workspace, data_root=data_root, session_id=session_id,
            stream_fn=stream_fn, model_planning=model_planning,
            transcript_retained_until=transcript_retained_until,
            approval_resolver=approval_resolver, tool_policy=tool_policy_evaluator,
            policy_id=POLICY_ID, new_allowance=PlanningCallAllowance,
            new_runtime=open_runtime, error_type=GoalConstructionError, profile=profile,
        )

    def _planning_policy_id(self) -> str:
        from ._goal_proposal import POLICY_ID as PLANNING_POLICY_ID

        return self._profile.policy_id if self._profile is not None else PLANNING_POLICY_ID

    def _new_planning_tool_policy(self):
        from ._goal_planning_work import PlanningToolPolicy

        return self._profile.tool_policy(self.workspace) if self._profile is not None else PlanningToolPolicy(self.workspace)

    async def _assemble_session(
        self, *, policy_id, create, planning_tool_policy=None,
        transcript_retained_until=None, approval_resolver=None, additional_tool_policy=None,
    ):
        profile = self._profile

        def new_delegation(blobs, reader, identity):
            from ._goal_delegation import DelegatedSessions

            return DelegatedSessions(
                self, profile, blobs, reader, identity, approval_resolver, additional_tool_policy,
            )

        await self._assemble_goal_session(
            policy_id=policy_id, create=create, work_profile=CODING_WORK_PROFILE,
            new_store=GoalJournal,
            open_reader=_open_goal_transcript_reader, binding_namespace="coding-goal",
            retained_until=transcript_retained_until,
            new_delegation=new_delegation,
            new_verification=lambda blobs, log, cancel: CodingVerificationExecutor(
                session=self._session, blobs=blobs, event_log=log, cancel_command=cancel,
            ),
            planning_tool_policy=planning_tool_policy,
            fixed_policy=CalculatorPolicy,
            read_planning_policy=lambda: _read_planning_policy(profile),
        )

    def create(self, goal_id: str, *, command_id: str, limit: int | None = None):
        def planning_limits():
            from ._goal_proposal import LIMITS

            return self._profile.limits if self._profile is not None else LIMITS

        def make_metadata():
            factory = self._profile.initial_metadata if self._profile is not None else initial_metadata
            return factory(self.workspace, self._policy.blobs)

        return self._create_profile_goal(
            goal_id,
            command_id=command_id,
            limit=limit,
            default_limit=6,
            default_planning_limit=20,
            planning_limits=planning_limits,
            initial_metadata=make_metadata,
            requirements=lambda: (
                self._profile.requirements if self._profile is not None else REQUIREMENTS
            ),
        )

    async def query(self, goal_id: str) -> CodingGoalView:
        return await self._observe_goal(
            goal_id,
            closing=lambda state: CodingGoalView(state, "not_checked", "closing_or_fenced"),
            project=lambda state, assessment, facts: _view(
                state, assessment, unresolved=facts.unresolved, busy=facts.busy
            ),
        )



def _read_planning_policy(profile=None):
    from ._goal_planning import ModelPlanningPolicy

    return profile.policy if profile is not None else ModelPlanningPolicy


def inspect_goal(
    *, workspace: Path, data_root: Path, session_id: str, goal_id: str
) -> CodingGoalView:
    return _inspect_goal(
        workspace=workspace, data_root=data_root, session_id=session_id, goal_id=goal_id
    )


def inspect_session_goal(*, session, goal_id: str) -> CodingGoalView:
    """Read Goal history at the original Session authority without advancing."""
    return inspect_goal_in_session(session=session, goal_id=goal_id, inspect=_inspect_goal)


def _inspect_goal(*, workspace, data_root, session_id, goal_id, profile=None, session_directory=None):
    """Cold read without creating a model Session, dispatching or writing events."""
    def reject(header, actual, state):
        from ._goal_proposal import LIMITS
        from ._goal_proposal import POLICY_ID as PLANNING_POLICY_ID

        supported = actual == header or actual == GoalHeader(
            session_id, session_id, PLANNING_POLICY_ID
        )
        if not supported:
            return CodingGoalView(state, "not_checked", "unsupported_policy")
        if actual.policy_id == PLANNING_POLICY_ID and (
            plain(state.metadata.get("planning_limits")) != LIMITS
            or state.limit != LIMITS["work_intents"]
        ):
            return CodingGoalView(state, "not_checked", "unsupported_planning_limits")
        return None

    def project(directory, history, basis, facts, log, blobs):
        if profile is not None:
            return profile.inspect(workspace, directory, history, basis, facts, log, blobs)
        assessment = CalculatorPolicy.assess_detached(
            basis, facts, workspace=workspace, blobs=blobs, event_log=log,
        )
        view = _view(basis.goal, assessment, unresolved=facts.unresolved)
        from ._goal_proposal import POLICY_ID as PLANNING_POLICY_ID

        if basis.header.policy_id != PLANNING_POLICY_ID:
            return view
        trace = observe_cold_planning_trace(
            _read_planning_policy, basis, facts,
            directory=directory, workspace=workspace, history=history, blobs=blobs, event_log=log,
        )
        return replace(view, planning=trace)

    return inspect_cold_goal(
        data_root=data_root, session_id=session_id, goal_id=goal_id,
        policy_id=profile.policy_id if profile is not None else POLICY_ID,
        new_read_only_store=partial(GoalJournal, read_only=True),
        reject=reject, project=project, session_directory=session_directory,
    )
