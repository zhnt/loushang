"""Coding policy and real compatibility types over shared delegated Work."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

from loushang.coding.composition.bootstrap import (
    create_agent_session_runtime_with_product_policy as _create_agent_session_runtime,
)
from loushang.coding.composition.sets import resolve_coding_composition_set
from loushang.coding.session.multiagent import CodingSubagentFactory
from loushang.harnesswork.goal.records import plain as plain
from loushang.harnesswork.integrations.delegation import (
    DelegatedChildRuntime,
    DelegatedSessionView,
    DelegatedSessionWork,
    SessionGoalDelegation,
)

from ._goal_calculator import put
from ._goal_execution_context import (
    _CONTEXT_HISTORY,
    OPERATION_KIND,
    ROLE,
    TOOLS,
    SessionChoice,
    ref_data,
)
from ._work_evidence import EVIDENCE_CODEC

KEY = "coding_goal_context"
WORKER = "shared_implementation_worker"


_ChildRuntime = DelegatedChildRuntime


@dataclass(frozen=True)
class ExecutionContextView(DelegatedSessionView):
    pass


class DelegatedSessions(SessionGoalDelegation):
    _choice_type = SessionChoice
    _view_type = ExecutionContextView
    _ref_data = staticmethod(ref_data)
    _context_history = _CONTEXT_HISTORY
    _payload_key, _operation_kind = KEY, OPERATION_KIND
    _worker_type, _tools, _phase = WORKER, TOOLS, "repair"
    _report_role = ROLE
    _report_writer = staticmethod(put)
    _evidence_codec = EVIDENCE_CODEC

    def __init__(
        self,
        owner,
        profile,
        blobs,
        reader,
        source_identity,
        approval_resolver,
        additional_tool_policy=None,
    ):
        self.owner, self.profile = owner, profile
        super().__init__(
            session=owner._session,
            work=owner._work,
            allowance=owner._allowance,
            blobs=blobs,
            reader=reader,
            source_identity=source_identity,
            selection=profile.execution_policy.choice,
        )
        self._bind_child_family(
            limits=profile.execution_policy.limits,
            create_factory=partial(
                CodingSubagentFactory,
                session_dir=owner.data_root / "sessions", cwd=owner.workspace,
                approval_resolver=approval_resolver,
            ),
            additional_tool_policy=additional_tool_policy,
        )

    def _new_child_tool_policy(self):
        return self.profile.tool_policy(self.owner.workspace)

    def _create_child_sdk(self, **kwargs):
        return _create_agent_session_runtime(
            composition_set=resolve_coding_composition_set("coding-standard"),
            enable_multiagent=False,
            **kwargs,
        )

    def _validate_child_session(self, session) -> None:
        from .goal import _validate_goal_session

        _validate_goal_session(session, self.owner.workspace, True)

    @property
    def _work_type(self):
        return DelegatedWork

    @property
    def _context_prompt(self):
        return self.profile.system_prompt


class DelegatedWork(DelegatedSessionWork):
    """Original Coding entrypoint for the shared Work-to-round binding."""
