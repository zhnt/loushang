"""Coding's initial Resume continuation sequence over existing owner entries.

The Product caller obtains current admission/confirmation before invoking this
entry. Owner callbacks remain mandatory; this coordinator issues no authority,
settles no external effects and supplies no restart or automatic replay grant.
"""

from __future__ import annotations

import inspect as inspect
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import cast as cast

from loushang.agent import ThinkingLevel
from loushang.agent.types import StreamFn
from loushang.ai.model import Model, ModelSelection
from loushang.ai.types import ImagePart
from loushang.ai.types import UserMessage as UserMessage
from loushang.coding.composition.bootstrap import BootstrapServices, NoToolsMode
from loushang.coding.composition.bootstrap import (
    coding_capability_plugin_state_root as _coding_capability_plugin_state_root,
)
from loushang.coding.composition.bootstrap import (
    create_resume_agent_session as _create_resume_agent_session,
)
from loushang.coding.composition.capability_plugins import CodingResumePluginParents
from loushang.coding.composition.product_capability_plugins import (
    prepare_coding_product_approval_state_root as prepare_coding_product_approval_state_root,
)
from loushang.coding.composition.sets import (
    resolve_coding_composition_set as resolve_coding_composition_set,
)
from loushang.coding.hosted_workspace import CodingHostedWorkspace
from loushang.coding.package.product_runtime import (
    CodingFencedProductApplicationSelection,
)
from loushang.coding.resume._cleanup import (
    CodingResumeContinuationCleanupFailure as CodingResumeContinuationCleanupFailure,
)
from loushang.coding.resume._cleanup import discard_candidate as discard_candidate
from loushang.coding.resume._cleanup import (
    retain_resume_cleanup_failure as retain_resume_cleanup_failure,
)
from loushang.coding.resume.activation_attempt import (
    _V1_ATTEMPT_RECORDS,
    CodingActivationAttemptV1,
)
from loushang.coding.resume.activation_attempt import (
    CodingResumeRecoveryRequired as CodingResumeRecoveryRequired,
)
from loushang.coding.resume.activation_attempt import (
    prepare_coding_activation_attempt_record as prepare_coding_activation_attempt_record,
)
from loushang.coding.resume.activation_attempt_v2 import (
    _V2_ATTEMPT_RECORDS,
    CodingActivationAttemptV2,
)
from loushang.coding.resume.activation_attempt_v2 import (
    prepare_coding_activation_attempt_v2_record as prepare_coding_activation_attempt_v2_record,
)
from loushang.coding.resume.activation_plan import (
    ActivationOwnerInputRefV1,
    SessionActivationPlanV1,
)
from loushang.coding.resume.binding import (
    CodingRuntimeBindingV1 as CodingRuntimeBindingV1,
)
from loushang.coding.resume.binding import (
    coding_user_payload_digest as coding_user_payload_digest,
)
from loushang.coding.resume.binding import (
    inspect_coding_runtime_binding as inspect_coding_runtime_binding,
)
from loushang.coding.resume.binding_v2 import (
    CODING_RUNTIME_BINDING_V2_METADATA_KEY as CODING_RUNTIME_BINDING_V2_METADATA_KEY,
)
from loushang.coding.resume.binding_v2 import (
    CodingRuntimeBindingV2 as CodingRuntimeBindingV2,
)
from loushang.coding.resume.binding_v2 import (
    decode_coding_runtime_binding_v2 as decode_coding_runtime_binding_v2,
)
from loushang.coding.resume.input_lookup import (
    CodingResumeInputLookupQueryV1,
)
from loushang.coding.resume.input_lookup import (
    coding_resume_input_record_digest as coding_resume_input_record_digest,
)
from loushang.coding.session.agent_session import AgentSession
from loushang.coding.session.manager import _RESUME_WRITER_CAPABILITIES, SessionManager
from loushang.foundation.json import JSONValue
from loushang.harness.approval import InteractiveApprovalResolver
from loushang.harness.approval.plugin_activation import (
    PluginActivationJournalError as PluginActivationJournalError,
)
from loushang.harness.approval.plugin_execution import (
    PluginExecutionJournalError as PluginExecutionJournalError,
)
from loushang.harness.capabilities.tools import ToolSelection
from loushang.harness.policy import PolicyEvaluator
from loushang.harness.resume_effects import (
    ResumeEffectParentContextV1,
)
from loushang.harness.resume_effects import (
    select_native_resume_parents as select_native_resume_parents,
)
from loushang.harness.runtime import ResolvedRuntimeProfile, RuntimeProfileBinding
from loushang.harness.session._resume_continuation import (
    ResumeWriterAdmission,
    prepare_resume_continuation,
)
from loushang.harness.session._resume_continuation import (
    require_native_resume_journal_writers as require_native_resume_journal_writers,
)
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.transcript import AgentTranscriptSessionFactory
from loushang.harness.transcript._resume_continuation import (
    resume_intent_matches_plan as resume_intent_matches_plan,
)
from loushang.harness.worker.activation_state_journal import (
    WorkerActivationStateJournal as WorkerActivationStateJournal,
)
from loushang.harness.worker.activation_state_journal import (
    WorkerActivationStateJournalError as WorkerActivationStateJournalError,
)
from loushang.harness.workspace.exec.capture_lease import ExecCaptureFactory


@dataclass(frozen=True, slots=True)
class CodingResumePreparedContinuation:
    """Original published Session awaiting its Product slot and model dispatch.

    The caller assumes the original Session's disposal responsibility on return.
    Adopting a Product slot still uses its existing lifecycle/Hosted binding owner.
    Input has been committed; callers must not resubmit it through normal prompt.
    """

    session: AgentSession
    attempt_id: str
    input_record_id: str
    input_lookup_query: CodingResumeInputLookupQueryV1


_WRITER_ADMISSION = ResumeWriterAdmission(
    label="Coding Resume", writer_type=SessionManager, plan_type=SessionActivationPlanV1,
    legacy_records=_V1_ATTEMPT_RECORDS, native_records=_V2_ATTEMPT_RECORDS,
    plugin_parents=CodingResumePluginParents, required_capabilities=_RESUME_WRITER_CAPABILITIES,
    recovery_error=CodingResumeRecoveryRequired,
)


def _prepare_v2_plugin_parents(
    attempt: CodingActivationAttemptV2,
    *,
    worker_candidate_plugin_id: str | None,
) -> tuple[CodingResumePluginParents | None, ResumeEffectParentContextV1 | None]:
    return _WRITER_ADMISSION.native_parents(attempt, worker_candidate_plugin_id)


def _require_v2_native_writer_protocols(
    manager_type: type[SessionManager],
) -> None:
    """Negotiate all accepted v2 writers without opening any durable source."""

    _WRITER_ADMISSION.require_native_writers(manager_type)


async def prepare_coding_resume_continuation(
    *,
    manager_type: type[SessionManager],
    session_file: str | Path,
    plan: SessionActivationPlanV1,
    current_owner_inputs: Sequence[ActivationOwnerInputRefV1],
    attempt: CodingActivationAttemptV1,
    input_record_id: str,
    text: str,
    created_at: datetime,
    require_current_admission: Callable[[CodingActivationAttemptV1], None],
    require_current_epoch_settlement: Callable[
        [CodingActivationAttemptV1, Mapping[str, object]], None
    ],
    images: list[ImagePart] | None = None,
    input_metadata: Mapping[str, JSONValue] | None = None,
    services: BootstrapServices | None = None,
    model: Model | ModelSelection | None = None,
    thinking_level: ThinkingLevel | None = None,
    stream_fn: StreamFn | None = None,
    tools: list[ToolDefinition] | None = None,
    output_capture_factory: ExecCaptureFactory | None = None,
    no_tools: NoToolsMode | bool | None = None,
    allowed_tool_names: list[str] | ToolSelection | None = ToolSelection.ALL,
    approval_resolver: InteractiveApprovalResolver | None = None,
    tool_policy_evaluator: PolicyEvaluator | None = None,
    observe_input_identity: Callable[[CodingResumeInputLookupQueryV1], None]
    | None = None,
    product_owner_selection: CodingFencedProductApplicationSelection | None = None,
    resume_writer_factory: AgentTranscriptSessionFactory[
        ResolvedRuntimeProfile,
        RuntimeProfileBinding,
    ]
    | None = None,
    _hosted_workspace: CodingHostedWorkspace | None = None,
    worker_candidates: bool = False,
    worker_candidate_plugin_id: str | None = None,
) -> CodingResumePreparedContinuation:
    """Prepare one initial input, commit it once, then publish original owners.

    There is no retry, model dispatch or Product slot replacement here. Failure
    releases the undelivered original candidate/Writer without erasing history.
    Commit uncertainty requires original logical-input lookup, not another input.
    """

    resume_plugin_parents, resume_worker_parent, resume_effect_owner_ids = _WRITER_ADMISSION.prepare(
        manager_type, plan, attempt, worker_candidates=worker_candidates,
        worker_plugin_id=worker_candidate_plugin_id,
        require_selection=lambda: CodingFencedProductApplicationSelection.require_resume_selection(
            product_owner_selection, worker_candidates, worker_candidate_plugin_id,
        ),
    )

    async def open_writer() -> SessionManager:
        return await manager_type._load_resume_writer(
            session_file,
            plan=plan,
            current_owner_inputs=current_owner_inputs,
            required_writer_capabilities=(
                _RESUME_WRITER_CAPABILITIES
                if resume_effect_owner_ids is not None
                else frozenset()
            ),
            _factory=resume_writer_factory,
            **({"_hosted_workspace": _hosted_workspace} if _hosted_workspace is not None else {}),
        )

    def prepare_plugin_state_root(manager: SessionManager) -> Path:
        return prepare_coding_product_approval_state_root(
            _coding_capability_plugin_state_root(manager, session_id=attempt.session_id)
        )

    async def build_session(manager: SessionManager) -> AgentSession:
        return await _create_resume_agent_session(
            session_manager=manager,
            attempt_id=attempt.attempt_id,
            composition_set=resolve_coding_composition_set(
                plan.composition_comparison.candidate_set_id
            ),
            require_current_admission=require_current_admission,
            services=services,
            model=model,
            thinking_level=thinking_level,
            stream_fn=stream_fn,
            tools=tools,
            output_capture_factory=output_capture_factory,
            no_tools=no_tools,
            allowed_tool_names=allowed_tool_names,
            approval_resolver=approval_resolver,
            tool_policy_evaluator=tool_policy_evaluator,
            product_owner_selection=product_owner_selection,
            worker_candidates=worker_candidates,
            worker_candidate_plugin_id=worker_candidate_plugin_id,
            resume_plugin_parents=resume_plugin_parents,
            resume_worker_parent=resume_worker_parent,
            resume_effect_owner_ids=resume_effect_owner_ids,
        )

    return await prepare_resume_continuation(
        product_label="Coding Resume",
        attempt=attempt,
        input_record_id=input_record_id,
        text=text,
        images=images,
        input_metadata=input_metadata,
        created_at=created_at,
        require_current_admission=require_current_admission,
        require_current_epoch_settlement=require_current_epoch_settlement,
        open_writer=open_writer,
        build_session=build_session,
        plugin_parents=resume_plugin_parents,
        prepare_plugin_state_root=prepare_plugin_state_root,
        composition_comparison=plan.composition_comparison,
        input_query=CodingResumeInputLookupQueryV1,
        observe_input_identity=observe_input_identity,
        retained_cleanup_error=CodingResumeContinuationCleanupFailure,
        deliver=CodingResumePreparedContinuation,
    )
