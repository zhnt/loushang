"""Hosted Resume history-first planning and in-place first-input activation."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Unpack, cast

from loushang.agent.types import StreamFn
from loushang.ai.model import Model, ModelSelection
from loushang.ai.types import ImagePart
from loushang.apphost.integrations.resource_tools import (
    HostReferencePolicy,
)
from loushang.apphost.integrations.session_control import (
    _HostedDeferredSession,
    _HostedResumePreparationInput,
)
from loushang.appserver.protocol import SessionSnapshotRequestV1
from loushang.appservice.client_scope import ScopedAppServicePortV1
from loushang.coding.composition.bootstrap import BootstrapServices
from loushang.coding.composition.sets import resolve_coding_composition_set
from loushang.coding.hosted.catalog import (
    CodingHostedCatalogError,
    CodingHostedResumeSourceV1,
)
from loushang.coding.hosted.models import load_workspace_models
from loushang.coding.hosted.service_adapter import (
    CodingHostedEventProjectionV1,
    CodingHostedSnapshotProjectionV1,
    read_interactive_goal_recovery,
)
from loushang.coding.hosted.session import (
    CodingHostedHistoryBindingV1,
    CodingRealHostedSessionV1,
)
from loushang.coding.hosted_workspace import CodingHostedWorkspace
from loushang.coding.package.product_runtime import (
    CodingFencedProductApplicationSelection,
)
from loushang.coding.resume.activation_plan import SessionActivationPlanV1
from loushang.coding.resume.activation_projection_v2 import (
    project_coding_activation_attempt_path_v2,
)
from loushang.coding.resume.first_input import require_first_input_plan
from loushang.coding.resume.input_lookup import (
    CodingResumeInputLookupQueryV1,
    CodingResumeInputLookupResultV1,
    coding_resume_input_record_digest,
)
from loushang.coding.resume.permission_confirmation import NativeResumePolicy
from loushang.coding.runtime.resume_planning import (
    ResumePlanningConfiguration,
    ResumePlanningSlot,
)
from loushang.coding.session.agent_session import AgentSession
from loushang.coding.session.manager import SessionManager
from loushang.foundation.json import JSONValue
from loushang.harness.policy import PolicyEvaluator
from loushang.harness.session.agent_product_runtime import DetachedResumePlanning
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.workspace import workspace_tool_runtime_settings
from loushang.harness.workspace.exec.capture_lease import ExecCaptureFactory

if TYPE_CHECKING:
    from loushang.coding.resume.first_input import CodingFirstResumeInput


class CodingDeferredHostedSessionV1(
    _HostedDeferredSession[
        CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1,
        CodingRealHostedSessionV1, SessionManager, SessionActivationPlanV1,
    ]
):
    """One AppHost binding from detached history through first activation."""

    _approval_action = "Resume approval"
    _approval_publish_rollback = False
    _event_type = CodingHostedEventProjectionV1
    _source: CodingHostedResumeSourceV1

    def __init__(
        self,
        source: CodingHostedResumeSourceV1,
        *,
        services: BootstrapServices,
        model: Model | ModelSelection | None,
        stream_fn: StreamFn | None,
        tools: list[ToolDefinition] | None,
        output_capture_factory: ExecCaptureFactory | None,
        product_owner_selection: CodingFencedProductApplicationSelection,
        hosted_workspace: CodingHostedWorkspace | None = None,
        workspace_policy: PolicyEvaluator | None = None,
        user_choice_enabled: bool = False,
        resource_tools: bool = False,
    ) -> None:
        self._source = source
        self.identity = source.record.identity
        self._services = services
        self._stream_fn = stream_fn
        self._hosted_workspace = hosted_workspace
        self._workspace = hosted_workspace.cwd if hosted_workspace is not None else source.record.scope.cwd
        self._start_detached_presentation(
            self.identity, source.record.scope.session_dir,
            workspace=hosted_workspace,
            read_history=self._resource_history_records,
            tools=tools, resource_tools=resource_tools,
        )
        self._workspace_policy = workspace_policy
        self._user_choice_enabled = user_choice_enabled
        self._output_capture_factory = output_capture_factory
        self._product_owner_selection = product_owner_selection
        self._start_detached_control(
            source=source,
            settings_manager=services.settings_manager,
            model_catalog=services.model_registry,
            initial_model=model, active_model=lambda active: active.current_model,
            open_writer_at_plan=lambda plan: source.manager_type._load_resume_writer(
                source.record.path, plan=plan, current_owner_inputs=plan.owner_inputs,
                _factory=source.writer_factory,
            ),
            read_goal_journals=read_interactive_goal_recovery,
            closed_message="coding_hosted_session_closed",
            invalid_activation=CodingHostedCatalogError,
        )
        self._planning = DetachedResumePlanning(
            slot_factory=ResumePlanningSlot,
            require_source=lambda: self._source.require_current_source(),
            read_history=lambda: self._source.history,
            read_policy=lambda: self._resume_policy(),
            configuration=lambda policy: self._planning_configuration(policy),
            require_plan=require_first_input_plan,
        )

    @property
    def _active(self) -> CodingRealHostedSessionV1 | None:
        return self._control.resume_binding

    def _resume_policy(self) -> NativeResumePolicy:
        policy = workspace_tool_runtime_settings(self._services.settings_manager).policy_engine
        if policy is None:
            raise CodingHostedCatalogError()
        return cast(NativeResumePolicy, policy)

    def _planning_configuration(self, policy: NativeResumePolicy) -> ResumePlanningConfiguration:
        return ResumePlanningConfiguration(
            current_composition=resolve_coding_composition_set("coding-standard"),
            workspace_root=self._workspace,
            resource_loader=self._services.resource_loader,
            subject_digest=partial(self._control.plan_subject_digest, "coding.hosted.resume-plan/v1"),
            policy_digest=lambda: policy.configuration_fingerprint(),
        )

    async def start_background_planning(self) -> None:
        await self._planning.start(
            project_cwd=lambda: (
                self._workspace
                if self._hosted_workspace is None
                else self._hosted_workspace.project_cwd
            ),
            load_workspace_models=partial(load_workspace_models, self._services),
        )

    def _history_presentation(self) -> CodingHostedHistoryBindingV1:
        return self._source.history_binding

    async def lookup_resume_input(
        self, query: CodingResumeInputLookupQueryV1,
    ) -> CodingResumeInputLookupResultV1:
        active = self._active
        if active is not None:
            return await active.lookup_resume_input(query)
        observation = self._control.observe_resume_input(
            query,
            digest=coding_resume_input_record_digest,
            project=project_coding_activation_attempt_path_v2,
        )
        return CodingResumeInputLookupResultV1(query.input_id, *observation)

    async def activate(
        self,
        text: str,
        *,
        scope: ScopedAppServicePortV1,
        subject_control: SessionSnapshotRequestV1,
        subject_digest: str,
        submission_id: str,
        images: list[ImagePart] | None = None,
        input_metadata: Mapping[str, JSONValue] | None = None,
    ) -> _ActivatedHostedResumeV1:
        from loushang.coding.resume.continuation import (
            CodingResumePreparedContinuation,
            prepare_coding_resume_continuation,
        )
        from loushang.coding.resume.first_input import (
            prepare_first_input,
            select_first_input_plugins,
        )

        async def continue_input(
            admitted: _HostedResumePreparationInput[SessionActivationPlanV1, NativeResumePolicy],
            **prepared: Unpack[CodingFirstResumeInput],
        ) -> CodingResumePreparedContinuation:
            plan = admitted.plan
            return await prepare_coding_resume_continuation(
                manager_type=self._source.manager_type,
                session_file=self._source.record.path,
                plan=plan,
                current_owner_inputs=plan.owner_inputs,
                text=text,
                images=images,
                input_metadata=input_metadata,
                services=self._services,
                model=admitted.model,
                stream_fn=self._stream_fn,
                tools=self._tools,
                output_capture_factory=self._output_capture_factory,
                approval_resolver=self._approval,
                no_tools=self._no_tools,
                allowed_tool_names=self._allowed_tool_names,
                tool_policy_evaluator=HostReferencePolicy.bind_workspace(
                    admitted.policy, self._workspace_policy,
                ),
                _hosted_workspace=self._hosted_workspace,
                observe_input_identity=self._control.retain_resume_input,
                product_owner_selection=self._product_owner_selection,
                resume_writer_factory=self._source.writer_factory,
                **prepared,
            )

        def prepare_epoch(workspace: Path, require_subject: Callable[[], None]) -> str:
            hosted = self._hosted_workspace
            return self._product_owner_selection.prepare_resume_epoch(
                hosted.anchor if hosted is not None else workspace,
                require_current_admission=require_subject,
                settings_manager=self._services.settings_manager,
                historical_origin=hosted.legacy_plugin_origin if hosted is not None else None,
                recheck_caller_after_selection=True,
            )

        def bind(continuation: CodingResumePreparedContinuation) -> CodingRealHostedSessionV1:
            return CodingRealHostedSessionV1(
                continuation.session, self.identity, self._approval, workspace=self._workspace,
                resource_access=self._resource_access, user_choice_enabled=self._user_choice_enabled,
            )

        continuation = await self._control.activate_resume_input(
            text,
            scope=scope, subject_control=subject_control, subject_digest=subject_digest,
            submission_id=submission_id, read_policy=self._resume_policy, read_plan=self._current_plan,
            prepare_first_input=prepare_first_input, prepare_epoch=prepare_epoch,
            select_plugins=lambda plan: select_first_input_plugins(
                plan, no_tools=self._no_tools, history=self._source.history,
                session_dir=self._source.record.scope.session_dir,
                settings_manager=self._services.settings_manager,
            ),
            continue_input=continue_input, close_history=lambda: self._source.close(), bind=bind,
        )
        return _ActivatedHostedResumeV1(
            continuation.session, continuation.attempt_id, continuation.input_record_id,
        )


@dataclass(frozen=True, slots=True)
class _ActivatedHostedResumeV1:
    session: AgentSession
    attempt_id: str
    input_record_id: str


__all__ = ["CodingDeferredHostedSessionV1"]
