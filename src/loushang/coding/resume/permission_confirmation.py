"""Coding permission-expansion confirmation through the native Approval owner.

This is one prerequisite of current Resume admission. It does not compute the
actor's current policy or settle activation effects, and grants no Tool scope.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from loushang.harness.session._resume_continuation import (
    NativeResumePolicy as NativeResumePolicy,
)
from loushang.harness.session._resume_continuation import (
    ResumePermissionConfirmation,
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


coding_resume_permission_request = _PERMISSION_APPROVAL.request


@dataclass(frozen=True, slots=True)
class CodingResumePermissionConfirmation(
    ResumePermissionConfirmation[
        CodingActivationAttemptV1, "HostedResumeSubjectScope", "HostedResumeSubjectControl",
    ],
):
    """Coding binding for the original native Resume approval."""

    embedded_subject_root: AgentSessionRuntime | None = None
    _approval_builder = _PERMISSION_APPROVAL
