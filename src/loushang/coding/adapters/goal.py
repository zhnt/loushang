"""Opt-in Coding Goal compatibility and current-Session bindings.

open owns its original SDK Session; attach borrows the supplied Session and
preserves its baseline configuration. Both use the same Work/Goal bridge and
writer-last resource scope without another execution queue.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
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
from loushang.harness.artifacts import resolve_session_blob_data_root
from loushang.harness.transcript.source_reader import (
    TranscriptSourceReader as TranscriptSourceReader,
)
from loushang.harnesswork.goal import GoalError, GoalHeader, GoalState
from loushang.harnesswork.goal.contracts import GoalBasis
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
from loushang.harnesswork.types import WorkRecordingPolicy

from .harnesswork import CODING_WORK_PROFILE, create_coding_work_runtime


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
        self._planning_tool_policy = planning_tool_policy

        def new_delegation(blobs, reader, identity):
            from ._goal_delegation import DelegatedSessions

            return DelegatedSessions(
                self, profile, blobs, reader, identity, approval_resolver, additional_tool_policy,
            )

        def new_policy(**inputs):
            if not self._model_planning:
                return CalculatorPolicy(**inputs)
            from ._goal_planning import ModelPlanningPolicy

            factory = profile.policy if profile is not None else ModelPlanningPolicy
            return factory(
                **inputs, allowance=self._allowance, tool_policy=planning_tool_policy,
                history=lambda: self.controller.history,
            )

        await self._assemble_goal_session(
            policy_id=policy_id, create=create, work_profile=CODING_WORK_PROFILE,
            new_store=GoalJournal, before_prompt=self._before_goal_prompt, stop=self._stop_goal_session,
            new_work=lambda log, timeout: create_coding_work_runtime(
                session=self._session, event_log=log, recording_policy=WorkRecordingPolicy(),
                cancellation_timeout=timeout,
            ),
            open_reader=_open_goal_transcript_reader, binding_namespace="coding-goal",
            retained_until=transcript_retained_until,
            new_delegation=new_delegation if getattr(profile, "execution_policy", None) is not None else None,
            new_verification=lambda blobs, log, cancel: CodingVerificationExecutor(
                session=self._session, blobs=blobs, event_log=log, cancel_command=cancel,
            ),
            verification_policy=planning_tool_policy if self._model_planning else None,
            new_policy=new_policy,
        )

    def create(self, goal_id: str, *, command_id: str, limit: int | None = None):
        self._open_for_commands()
        planning_limit = (
            self._profile.limits["work_intents"]
            if self._model_planning and self._profile
            else 20
        )
        limit = (
            (planning_limit if self._model_planning else 6) if limit is None else limit
        )
        if self._model_planning and limit != planning_limit:
            raise GoalError(
                f"model-planning profile fixes the total Work limit at {planning_limit}"
            )
        if self._delegation is not None and any(
            old != goal_id for old in self.controller.history.goals
        ):
            raise GoalError("delegated profile requires a fresh owner for a new Goal")
        prior = self.controller.history.commands.get(command_id)
        metadata = (
            json.loads(prior.request)["data"]["metadata"]
            if prior is not None
            else (
                self._profile.initial_metadata(self.workspace, self._policy.blobs)
                if self._profile is not None
                else initial_metadata(self.workspace, self._policy.blobs)
            )
        )
        if self._model_planning and prior is None:
            from ._goal_proposal import LIMITS

            metadata = {
                **metadata,
                "profile": self.controller.header.policy_id,
                "planning_limits": self._profile.limits
                if self._profile is not None
                else LIMITS,
            }
        if prior is None and self._allowance is not None and self._allowance.hosted_limits is not None:
            metadata = {**metadata, "hosted_execution_limits": dict(self._allowance.hosted_limits)}
        return self.controller.create(
            goal_id,
            (self._profile.requirements if self._profile is not None else REQUIREMENTS),
            command_id=command_id,
            limit=limit,
            metadata=metadata,
        )

    async def query(self, goal_id: str) -> CodingGoalView:
        return await self._observe_goal(
            goal_id,
            closing=lambda state: CodingGoalView(state, "not_checked", "closing_or_fenced"),
            project=lambda state, assessment, facts: _view(
                state, assessment, unresolved=facts.unresolved, busy=facts.busy
            ),
        )

    def planning_trace(self, goal_id: str) -> dict[str, object]:
        """Inspect original facts; never advance, call a model or authorize work."""
        if not self._model_planning:
            raise GoalError("this Goal does not use model planning")
        self._open_for_commands()
        core = self.controller
        state, facts = core.query(goal_id), core.facts()
        return self._policy.trace(
            GoalBasis(core.header, state, core.history.sequence), facts
        )

    def _open_for_commands(self) -> None:
        if self._closing or self._closed or self.controller.fenced:
            raise GoalError("Coding Goal closing or fenced")
        if self._allowance is not None and self._allowance.fenced:
            raise GoalError("Coding Goal planning configuration fenced")

    def _before_goal_prompt(self, execution):
        self._check_current_transport()
        return _GOAL_EXECUTION_PROFILE.configure_prompt(
            self._session, execution, model_planning=self._model_planning,
            planning_tool_policy=self._planning_tool_policy,
        )

    def _stop_goal_session(self):
        _GOAL_EXECUTION_PROFILE.stop(self._session)


def inspect_goal(
    *, workspace: Path, data_root: Path, session_id: str, goal_id: str
) -> CodingGoalView:
    return _inspect_goal(
        workspace=workspace, data_root=data_root, session_id=session_id, goal_id=goal_id
    )


def inspect_session_goal(*, session, goal_id: str) -> CodingGoalView:
    """Read Goal history at the original Session authority without advancing."""
    manager = session.session_manager
    directory = Path(manager.get_session_dir()).resolve()
    return _inspect_goal(
        workspace=Path(manager.get_cwd()), data_root=resolve_session_blob_data_root(directory),
        session_id=session.session_id, goal_id=goal_id, session_directory=directory,
    )


def _inspect_goal(*, workspace, data_root, session_id, goal_id, profile=None, session_directory=None):
    """Cold read without creating a model Session, dispatching or writing events."""
    header = GoalHeader(
        session_id, session_id, profile.policy_id if profile is not None else POLICY_ID
    )
    directory = data_root.resolve() / "sessions" if session_directory is None else session_directory
    store = GoalJournal(directory, header, read_only=True)

    def reject(actual, state):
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

    def project(history, basis, facts, log, blobs):
        if profile is not None:
            return profile.inspect(workspace, directory, history, basis, facts, log, blobs)
        policy = CalculatorPolicy(
            workspace=workspace.resolve(),
            session=SimpleNamespace(pending_message_count=0),
            blobs=blobs,
            event_log=log,
            prepared={},
            policy_id=basis.header.policy_id,
        )
        assessment = policy.assess_now(basis, facts)
        view = _view(basis.goal, assessment, unresolved=facts.unresolved)
        from ._goal_proposal import POLICY_ID as PLANNING_POLICY_ID

        if basis.header.policy_id != PLANNING_POLICY_ID:
            return view
        try:
            from loushang.harnesswork.integrations.planning import (
                observe_cold_planning_policy,
                read_planning_transcript,
            )

            from ._goal_planning import ModelPlanningPolicy

            manager = read_planning_transcript(history, directory, session_id, blobs)
            trace = observe_cold_planning_policy(
                ModelPlanningPolicy, lambda reader: reader.trace(basis, facts), workspace=workspace.resolve(),
                session=SimpleNamespace(session_id=session_id, session_manager=manager),
                history=history, blobs=blobs, event_log=log,
            )
        except (ValueError, OSError, KeyError) as error:
            trace = {"status": "unknown", "reason": str(error)}
        return replace(view, planning=trace)

    return store.inspect_goal(goal_id, data_root, reject=reject, project=project)
