"""One explicit Goal operation on the current attachment. No event reader."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from secrets import token_hex
from typing import TYPE_CHECKING, cast, get_args

from loushang.appserver.execution.goal_client import (
    InteractiveGoalClientPortV1,
    InteractiveGoalCommandClientPortV1,
    InteractiveGoalRecoveryClientPortV1,
    InteractiveGoalReviewClientPortV1,
)
from loushang.appserver.execution.goal_model import (
    InteractiveGoalActionV1,
    InteractiveGoalCommandV1,
    InteractiveGoalReviewSubmissionV1,
    InteractiveGoalReviewV1,
)
from loushang.appserver.protocol import AppErrorCodeV1, AppServiceError
from loushang.tui.ui_parts.text_pager import TextPager

from .views import HELP, Origin, evidence, history

if TYPE_CHECKING:
    from ..shell import HostedMuxShellV1


@dataclass(frozen=True, slots=True)
class _Review:
    value: InteractiveGoalReviewV1
    current: Callable[[], bool]
    pager: TextPager
    code: str

    def decide(self, action: str, args: str, origin: Origin) -> InteractiveGoalReviewSubmissionV1:
        code, _, reason = args.partition(" ")
        if (not self.current() or not self.pager.fully_presented or code != self.code
                or action == "accept" and self.value.files_truncated):
            raise ValueError("Read /goal review first")
        goal = self.value.goal_id
        return InteractiveGoalReviewSubmissionV1(
            goal, self.value.review_token, origin.command_id(token_hex(10), goal, action),
            "accept" if action == "accept" else "reject", reason.strip() or None,
        )


class GoalCommands:
    def __init__(self, negotiated: bool) -> None:
        self.negotiated = negotiated
        self.pending = False
        self.review: _Review | None = None

    def submit(self, shell: HostedMuxShellV1, text: str) -> None:
        port = shell._execution_client
        if not self.negotiated or port is None:
            shell.notice = "Goal unavailable on this connection"
            return
        if self.pending:
            return
        if shell.state.active_window is None:
            shell.notice = "Open a session first · /new cwd"
            return
        control, window, current = shell.view_target()
        origin = Origin(port.service_instance_id, shell.state.mux_space_id, window.member_id, window.identity)
        revision = shell.input_revision
        review, self.review = self.review, None
        parts = text.split(maxsplit=2)
        action = parts[1] if len(parts) > 1 else "status"
        args = parts[2] if len(parts) > 2 else ""
        decision = None
        if action in {"accept", "reject"}:
            try:
                if review is None:
                    raise ValueError()
                decision = review.decide(action, args, origin)
            except ValueError:
                shell.notice = "Decision not sent · read /goal review again"
                return
        elif (action not in {"status", "create", "review", "recovery", *get_args(InteractiveGoalActionV1)}
              or action != "status" and bool(args) != (action == "create")):
            shell.screen.show_command_details("Goal help", HELP)
            return

        def bound() -> bool:
            return (current() and not shell.exit_requested and window.identity == origin.identity
                    and window.member_id == origin.member and port.service_instance_id == origin.instance
                    and shell.state.attachment_id == control.attachment_id
                    and shell.state.controller_generation == control.controller_generation)

        def visible() -> bool:
            return bound() and shell.input_revision == revision and not shell.screen.details_visible

        if action == "create" and len(args.encode("utf-8")) > 16_384:
            shell.notice = "Goal target too long (16 KiB maximum)"
            return
        scope = control, origin.instance
        sent = ""

        def sending(command_id: str) -> None:
            nonlocal sent
            sent = command_id
            shell.notice = f"Goal {command_id} pending"

        async def exchange() -> str:
            if action == "recovery" and isinstance(port, InteractiveGoalRecoveryClientPortV1):
                return history(await port.interactive_goal_recovery(*scope))
            if decision and isinstance(port, InteractiveGoalReviewClientPortV1):
                sending(decision.command_id)
                result = await port.submit_interactive_goal_review(*scope, decision)
                return origin.status(result, sent)
            if action == "recovery" or decision or not isinstance(port, InteractiveGoalClientPortV1):
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            view = await port.interactive_goal_status(*scope)
            if not visible() or action == "status":
                return origin.status(view, args)
            if action == "create":
                if view.availability in {"ready", "not_ready"}:
                    sending("create")
                    view = await port.create_interactive_goal(*scope, args)
                return origin.status(view)
            if not view.goal_id:
                return "Action unavailable\n" + origin.status(view)
            if action == "review":
                if not view.review_available or not isinstance(port, InteractiveGoalReviewClientPortV1):
                    return "Review unavailable\n" + origin.status(view)
                value = await port.interactive_goal_review(*scope, view.goal_id)
                if (value.goal_id, value.epoch, value.revision) != (view.goal_id, view.epoch, view.revision):
                    raise ValueError("Review changed")
                if visible():
                    code = token_hex(4)
                    shell.screen.show_command_details("Goal review", evidence(value, code))
                    pager = shell.screen._detail
                    if pager is not None:
                        self.review = _Review(value, bound, pager, code)
                return ""
            if not isinstance(port, InteractiveGoalCommandClientPortV1):
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            command = InteractiveGoalCommandV1(
                view.goal_id, origin.command_id(token_hex(10), view.goal_id, action),
                cast(InteractiveGoalActionV1, action),
            )
            sending(command.command_id)
            return origin.status(await port.control_interactive_goal(*scope, command), sent)

        async def run() -> None:
            try:
                if not visible():
                    return
                body = await exchange()
                if visible() and body:
                    shell.screen.show_command_details("Goal · Esc back", body)
                if bound() and shell.input_revision == revision:
                    shell.notice = "Check /goal status"
            except Exception as error:
                if visible():
                    self._failed(shell, error, sent)
            finally:
                self.pending = False
                if bound() and shell.input_revision != revision:
                    if sent and shell.notice == f"Goal {sent} pending":
                        shell.notice = "Check /goal status" + (f" {sent}" if sent != "create" else "")
                    elif not sent and shell.notice == "Checking Goal…":
                        shell.notice = "Goal request cancelled before submission"

        shell._actions.submit(run, control=action != "create")
        self.pending = True
        shell.notice = "Checking Goal…"

    @staticmethod
    def _failed(shell: HostedMuxShellV1, error: Exception, sent: str) -> None:
        if isinstance(error, AppServiceError):
            if error.code in {AppErrorCodeV1.STALE_ATTACHMENT, AppErrorCodeV1.ATTACHMENT_LAGGED,
                              AppErrorCodeV1.SNAPSHOT_REQUIRED}:
                shell.state.snapshot_required = True
                shell._failed(error)
                return
            if error.code is AppErrorCodeV1.SERVICE_CLOSED:
                shell._failed(error)
            if error.code is AppErrorCodeV1.OPERATION_UNAVAILABLE:
                shell.notice = "Goal action unavailable · check /goal status or /goal recovery"
                return
        shell.notice = (f"Unknown · /goal status {sent if sent != 'create' else ''}" if sent
                        else "Goal unavailable · check /goal status or /goal recovery")
