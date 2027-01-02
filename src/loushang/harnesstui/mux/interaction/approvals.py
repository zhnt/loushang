"""Ordered live approval requests. Only the head is actionable."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.appserver.protocol import (
    AckV1,
    InteractionOutcomeV1,
    InteractionRespondV1,
    SessionEventKindV1,
    SessionEventV1,
)

if TYPE_CHECKING:
    from ..model import HarnessWindowState, HostedMuxState
    from ..shell import HostedMuxShellV1

_MAX_REQUESTS = 16
_MAX_WAITING_BYTES = 1024 * 1024


def apply_approval(state: HostedMuxState, window: HarnessWindowState, event: SessionEventV1) -> None:
    request = event.interaction_id
    assert request is not None
    waiting = window.waiting_approvals
    current = window.pending_interaction_id
    if event.kind is SessionEventKindV1.INTERACTION_DISMISSED:
        if current == request:
            window.approval_epoch += 1
            window.pending_interaction_id = window.pending_interaction_text = None
            if waiting:
                first = next(iter(waiting))
                window.pending_interaction_id = first
                window.pending_interaction_text, size = waiting.pop(first)
                state.waiting_approval_bytes -= size
        elif request in waiting:
            _, size = waiting.pop(request)
            state.waiting_approval_bytes -= size
        return

    if current is None:
        window.approval_epoch += 1
        window.pending_interaction_id = request
        window.pending_interaction_text = event.text
        return
    if current == request or request in waiting:
        previous = window.pending_interaction_text if current == request else waiting[request][0]
        if previous == event.text:
            return
    else:
        size = len((event.text or "").encode("utf-8"))
        if len(waiting) + 1 < _MAX_REQUESTS and state.waiting_approval_bytes + size <= _MAX_WAITING_BYTES:
            waiting[request] = (event.text, size)
            state.waiting_approval_bytes += size
            return
    # Conflicting requests or loss of a pending action cannot be silently ignored.
    state.snapshot_required = True
    state.status_message = "snapshot_required"


def decide(shell: HostedMuxShellV1, *, approve: bool) -> bool:
    """Keep stale drafts visible and publish only for the exact current head."""
    state, window = shell._target()
    if window.pending_interaction_id is None:
        raise ValueError("no active interaction")
    if window.draft and window.draft_approval_epoch != window.approval_epoch:
        shell.notice = "Approval changed. Clear the command and review the current request."
        return True
    if approve and not shell.screen.approval_presented():
        shell.screen.show_approval()
        shell.notice = "Present all approval details, Esc, then /approve"
        return False
    response = InteractionRespondV1(
        state.attachment_id, state.controller_generation, window.member_id,
        window.pending_interaction_id,
        InteractionOutcomeV1.APPROVE if approve else InteractionOutcomeV1.DENY,
    )
    request_id = shell._request_serial + 1

    def target_key() -> tuple[object, ...]:
        return (
            state.mux_space_id, state.attachment_id, state.controller_generation,
            window.member_id, window.session_id,
            window.approval_epoch, window.pending_interaction_id, window.pending_interaction_text,
        )

    key = target_key()

    async def respond() -> None:
        try:
            result = await shell._client.respond_interaction(response)
            if type(result) is not AckV1:
                raise ValueError("invalid request acknowledgement")
        except Exception as error:
            # ShellActions' fallback is deliberately global. Consume this
            # target-specific failure here even when its view has expired.
            # CancelledError still propagates to the original waiter owner;
            # no cancellation or replay is sent to accepted remote work.
            if (
                not shell._closing and not shell._membership_pending
                and shell.state is state and not state.snapshot_required
                and state.active_window is window
                and shell._request_serial == request_id and target_key() == key
            ):
                shell._failed(error)

    shell._actions.submit(respond, control=True)
    # Failed publication leaves the prior request and draft untouched.
    shell._request_serial = request_id
    return False
