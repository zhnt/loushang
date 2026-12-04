"""Coding-owned current-generation composition for G13 hosted continuity."""

from __future__ import annotations

from dataclasses import dataclass, field

from loushang.apphost.application import _require_hosted_timeouts
from loushang.apphost.continuity import (
    HostedApplicationContinuityActivationV1,
    _require_continuity_identities,
    _require_continuity_store,
)
from loushang.apphost.integrations._continuity_preparation import (
    _ProductContinuityAttempt,
)
from loushang.appservice import (
    ApplicationContinuityStoreV1,
)
from loushang.coding.hosted.application import (
    _FOREGROUND_BINDING,
    CodingForegroundHostedApplicationRequestV1,
)


@dataclass(frozen=True, slots=True)
class CodingHostedContinuityRequestV1:
    """Exact G13 opt-in layered over the unchanged G12 Coding request."""

    activation: HostedApplicationContinuityActivationV1
    foreground: CodingForegroundHostedApplicationRequestV1
    application_id: str
    owner_epoch: str
    store: ApplicationContinuityStoreV1 = field(repr=False)
    phase_timeout_seconds: float = 10.0

    def __post_init__(self) -> None:
        if type(self.activation) is not HostedApplicationContinuityActivationV1:
            raise TypeError("Coding hosted continuity requires explicit activation")
        if type(self.foreground) is not CodingForegroundHostedApplicationRequestV1:
            raise TypeError("invalid Coding foreground application request")
        label = "Coding hosted continuity"
        _require_continuity_identities(
            self.application_id, self.owner_epoch, self.foreground.managed_mux, label=label
        )
        _require_continuity_store(self.store, label=label)
        _require_hosted_timeouts(self.phase_timeout_seconds, label=label)


class CodingHostedContinuityAttemptV1(
    _ProductContinuityAttempt[CodingForegroundHostedApplicationRequestV1]
):
    """Published owner before Coding catalog admission or continuity acquisition."""

    __slots__ = (
        "_catalog",
        "_close_lock",
        "_close_task",
        "_closed",
        "_continuity",
        "_continuity_runtime",
        "_lease",
        "_open_lock",
        "_open_task",
        "_product_factory",
        "_request",
        "_runtime",
        "_settled",
        "_transferred",
    )
    _attempt_closed_error = "coding_hosted_continuity_attempt_closed"
    _prefix_cleanup_error = "coding_hosted_continuity_cleanup_incomplete"
    _foreground_binding = _FOREGROUND_BINDING

    def __init__(self, request: CodingHostedContinuityRequestV1) -> None:
        if type(request) is not CodingHostedContinuityRequestV1:
            raise TypeError("invalid Coding hosted continuity request")
        self._initialize_product_continuity_state(request)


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
