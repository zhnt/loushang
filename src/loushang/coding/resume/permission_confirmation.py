"""Coding permission-expansion confirmation through the native Approval owner.

This is one prerequisite of current Resume admission. It does not compute the
actor's current policy or settle activation effects, and grants no Tool scope.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from loushang.harness.approval import (
    ApprovalConfirmation,
    ApprovalRequest,
    InteractiveApprovalResolver,
)
from loushang.harness.authorization import EffectiveExecutionProfile
from loushang.harness.session._resume_continuation import (
    NativeResumePolicy as NativeResumePolicy,
)
from loushang.harness.session._resume_continuation import (
    ResumePermissionRequestBuilder,
)
from loushang.harness.transcript._coding_resume_attempt import CodingActivationAttemptV1

if TYPE_CHECKING:
    from loushang.apphost.integrations.session_control import (
        HostedResumeSubjectControl,
        HostedResumeSubjectScope,
    )
    from loushang.coding.runtime.agent_session_runtime import AgentSessionRuntime

def _embedded_root_type() -> type[AgentSessionRuntime]:
    from loushang.coding.runtime.agent_session_runtime import AgentSessionRuntime

    return AgentSessionRuntime


def _require_hosted_subject(
    attempt: CodingActivationAttemptV1,
    scope: HostedResumeSubjectScope | None,
    control: HostedResumeSubjectControl | None,
) -> None:
    from loushang.apphost.integrations.session_control import (
        require_current_coding_hosted_resume_subject,
    )

    require_current_coding_hosted_resume_subject(attempt, scope, control)


_PERMISSION_APPROVAL: ResumePermissionRequestBuilder[
    CodingActivationAttemptV1, HostedResumeSubjectScope, HostedResumeSubjectControl,
] = ResumePermissionRequestBuilder(
    label="Coding Resume",
    capability="coding.resume.permission-expansion",
    reason_prefix="Confirm the current permissions for this resumed session: ",
    summary="Use these permissions for this exact Resume candidate",
    scope_domain=b"loushang.coding.resume-execution-scope/v1\0",
    request_domain=b"loushang.coding.resume-permission-confirmation/v1\0",
    attempt_type=CodingActivationAttemptV1,
    attempt_document=lambda attempt: attempt.to_data(),
    embedded_label="Coding Embedded Resume",
    embedded_actor="root",
    embedded_owner="coding.embedded-root/v1",
    embedded_root_type=_embedded_root_type,
    hosted_owner="appservice.controller/v1",
    require_hosted_subject=_require_hosted_subject,
)


def coding_resume_permission_request(
    attempt: CodingActivationAttemptV1, *, actor_id: str,
    expansion_codes: tuple[str, ...], action_id: str | None = None,
    execution_profile: EffectiveExecutionProfile | None = None,
    baseline_execution_profile: EffectiveExecutionProfile | None = None,
    policy_evaluator: NativeResumePolicy | None = None,
    hosted_subject_scope: HostedResumeSubjectScope | None = None,
    hosted_subject_control: HostedResumeSubjectControl | None = None,
    embedded_subject_root: AgentSessionRuntime | None = None,
) -> ApprovalRequest:
    """Bind owner-observed expansion to this exact subject, target and candidate.

    Expansion classification and current subject/policy verification belong to
    their original owners. Unknown authority must be represented explicitly,
    rather than treating configuration or historical receipts as confirmation.
    """

    return _PERMISSION_APPROVAL.request(
        attempt,
        actor_id=actor_id,
        action_id=action_id,
        expansion_codes=expansion_codes,
        execution_profile=execution_profile,
        baseline_execution_profile=baseline_execution_profile,
        policy_evaluator=policy_evaluator,
        hosted_subject_scope=hosted_subject_scope,
        hosted_subject_control=hosted_subject_control,
        embedded_subject_root=embedded_subject_root,
    )


@dataclass(frozen=True, slots=True)
class CodingResumePermissionConfirmation:
    """Borrow an exact native confirmation; never persist it as authority."""

    attempt: CodingActivationAttemptV1
    actor_id: str
    expansion_codes: tuple[str, ...]
    owner: InteractiveApprovalResolver
    confirmation: ApprovalConfirmation
    execution_profile: EffectiveExecutionProfile | None = None
    baseline_execution_profile: EffectiveExecutionProfile | None = None
    policy_evaluator: NativeResumePolicy | None = None
    hosted_subject_scope: HostedResumeSubjectScope | None = None
    hosted_subject_control: HostedResumeSubjectControl | None = None
    embedded_subject_root: AgentSessionRuntime | None = None

    def require_current(
        self, attempt: CodingActivationAttemptV1,
        *, current_execution_profile: EffectiveExecutionProfile | None = None,
        current_policy_evaluator: NativeResumePolicy | None = None,
    ) -> None:
        _PERMISSION_APPROVAL.require_current_confirmation(
            self.confirmation, self.owner,
            attempt=attempt,
            confirmed_attempt=self.attempt,
            actor_id=self.actor_id,
            expansion_codes=self.expansion_codes,
            hosted_subject_scope=self.hosted_subject_scope,
            hosted_subject_control=self.hosted_subject_control,
            embedded_subject_root=self.embedded_subject_root,
            current_execution_profile=current_execution_profile,
            execution_profile=self.execution_profile,
            baseline_execution_profile=self.baseline_execution_profile,
            current_policy_evaluator=current_policy_evaluator,
            policy_evaluator=self.policy_evaluator,
        )
