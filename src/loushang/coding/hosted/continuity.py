"""Coding-owned current-generation composition for G13 hosted continuity."""

from __future__ import annotations

from loushang.apphost.integrations._continuity_preparation import (
    _ProductContinuityAttempt,
    _ProductContinuityRequest,
)
from loushang.appservice import (
    ApplicationContinuityStoreV1 as ApplicationContinuityStoreV1,
)
from loushang.coding.hosted.application import (
    _FOREGROUND_BINDING,
    CodingForegroundHostedApplicationRequestV1,
)
from loushang.foundation.dataclass_records import compatibility_record


@compatibility_record
class CodingHostedContinuityRequestV1(
    _ProductContinuityRequest[CodingForegroundHostedApplicationRequestV1]
):
    """Exact G13 opt-in layered over the unchanged G12 Coding request."""

    foreground: CodingForegroundHostedApplicationRequestV1

    _foreground_type = CodingForegroundHostedApplicationRequestV1
    _continuity_label = "Coding hosted continuity"
    _foreground_label = "Coding foreground application"


class CodingHostedContinuityAttemptV1(
    _ProductContinuityAttempt[CodingForegroundHostedApplicationRequestV1]
):
    """Published owner before Coding catalog admission or continuity acquisition."""

    __slots__ = ()
    _attempt_closed_error = "coding_hosted_continuity_attempt_closed"
    _prefix_cleanup_error = "coding_hosted_continuity_cleanup_incomplete"
    _foreground_binding = _FOREGROUND_BINDING
    _request_type = CodingHostedContinuityRequestV1
    _invalid_request = "invalid Coding hosted continuity request"

    def __init__(self, request: CodingHostedContinuityRequestV1) -> None:
        super().__init__(request)


def create_coding_hosted_continuity_attempt(
    request: CodingHostedContinuityRequestV1,
) -> CodingHostedContinuityAttemptV1:
    """Publish the Coding G13 owner before the first admission effect."""

    return CodingHostedContinuityAttemptV1(request)


__all__ = [
    "CodingHostedContinuityAttemptV1",
    "CodingHostedContinuityRequestV1",
    "create_coding_hosted_continuity_attempt",
]
