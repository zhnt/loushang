from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol, cast

from loushang.ai.types import ImagePart, TextPart, UserMessage
from loushang.foundation.observability import get_log
from loushang.harness.events.session import (
    QueuedMessageSnapshot,
    QueueKind,
    QueueSnapshot,
)
from loushang.harness.runtime.input_queue import HostInputQueue
from loushang.harness.runtime.turn import TurnInputQueue
from loushang.harness.runtime.types import QueueMode
from loushang.harness.session.execution_admission import SessionExecutionAdmission
from loushang.harness.session.request_evidence import RequestEvidenceRuntimePort

PreflightUserInput = Callable[[str], object]
RejectExtensionCommand = Callable[[str], None]
QueueUpdateEmitter = Callable[[], None]

log = get_log(__name__).bind(component="QueueController")


@dataclass
class _SubmissionEvidence:
    kind: QueueKind
    message: object
    evidence: object
    delivered: object | None = None
    owner: object = field(default_factory=object)


class AgentQueueStatePort(Protocol):
    messages: list[object]


class AgentQueuePort(Protocol):
    state: AgentQueueStatePort
    steering_mode: QueueMode
    follow_up_mode: QueueMode

    def take_user_input(self, steering: tuple[int, ...], follow_up: tuple[int, ...]) -> bool: ...

    def clear_steering_queue(self) -> None: ...

    def clear_all_queues(self) -> None: ...

    def has_queued_messages(self) -> bool: ...

    def steer(self, message: object) -> object: ...

    def follow_up(self, message: object) -> object: ...

    def enqueue_mailbox(self, message: object) -> object: ...


@dataclass
class QueueController:
    agent: AgentQueuePort
    preflight_user_input: PreflightUserInput
    reject_extension_command: RejectExtensionCommand
    emit_queue_update: QueueUpdateEmitter
    request_evidence: RequestEvidenceRuntimePort | None = None
    admission: SessionExecutionAdmission | None = None
    _queue: TurnInputQueue[object] = field(init=False, repr=False)
    _pending_submission_evidence: dict[int, _SubmissionEvidence] = field(
        default_factory=dict,
        init=False,
        repr=False,
    )
    _queued_evidence_owners: dict[int, _SubmissionEvidence] = field(
        default_factory=dict,
        init=False,
        repr=False,
    )
    _in_flight_evidence_owners: dict[int, tuple[object, object]] = field(
        default_factory=dict,
        init=False,
        repr=False,
    )

    def __post_init__(self) -> None:
        self._queue = TurnInputQueue(
            submit=self._submit,
            clear_delivery_queue=self.agent.clear_all_queues,
            has_delivery_messages=self.agent.has_queued_messages,
            notify=self.emit_queue_update,
            observe=self._observe_queue_event,
            delivery_allowed=lambda: self.admission is None or not self.admission.delivery_held,
        )

    @property
    def pending_message_count(self) -> int:
        return self._queue.pending_count

    @property
    def input_queue(self) -> HostInputQueue[object]:
        """Expose the existing queue to Product-neutral input facades."""

        return self._queue

    def get_steering_messages(self) -> list[str]:
        return self._queue.texts("steering")

    def get_follow_up_messages(self) -> list[str]:
        return self._queue.texts("follow_up")

    def get_queue_snapshot(self) -> QueueSnapshot:
        return self._queue.snapshot()

    def append_next_turn_message(self, message: object) -> None:
        if self.admission is not None:
            self.admission.input_arrived()
        self._queue.append_next_turn(message)

    def drain_next_turn_messages(self) -> list[object]:
        if self.admission is not None and self.admission.delivery_held:
            return []
        return self._queue.drain_next_turn()

    def flush_delivery(self) -> None:
        self._queue.flush_delivery()

    def has_pending_messages(self) -> bool:
        return self._queue.has_pending()

    def has_pending_execution_input(self) -> bool:
        return self._queue.has_pending() or self._queue.has_next_turn_messages

    def steer(self, user_input: str, images: list[ImagePart] | None = None) -> None:
        self.reject_extension_command(user_input)
        preflight = self.preflight_user_input(user_input)
        if getattr(preflight, "consumed", False):
            return
        self.queue_prepared_steering(str(getattr(preflight, "text")), images=images)

    def follow_up(self, user_input: str, images: list[ImagePart] | None = None) -> None:
        self.reject_extension_command(user_input)
        preflight = self.preflight_user_input(user_input)
        if getattr(preflight, "consumed", False):
            return
        self.queue_prepared_follow_up(str(getattr(preflight, "text")), images=images)

    def queue_prepared_steering(
        self,
        text: str,
        images: list[ImagePart] | None = None,
        *,
        request_evidence: object | None = None,
    ) -> None:
        self.queue_steering_message(
            text,
            _user_message(text, images=images),
            request_evidence=request_evidence,
        )

    def queue_prepared_follow_up(
        self,
        text: str,
        images: list[ImagePart] | None = None,
        *,
        request_evidence: object | None = None,
    ) -> None:
        self.queue_follow_up_message(
            text,
            _user_message(text, images=images),
            request_evidence=request_evidence,
        )

    def queue_steering_message(
        self,
        visible_text: str,
        message: object,
        *,
        request_evidence: object | None = None,
    ) -> None:
        self._enqueue(
            "steering",
            visible_text=visible_text,
            message=message,
            request_evidence=request_evidence,
        )

    def queue_follow_up_message(
        self,
        visible_text: str,
        message: object,
        *,
        request_evidence: object | None = None,
    ) -> None:
        self._enqueue(
            "follow_up",
            visible_text=visible_text,
            message=message,
            request_evidence=request_evidence,
        )

    def queue_mailbox_message(self, message: object) -> None:
        """Deliver system input without creating an editable queue snapshot."""

        if self.admission is not None:
            self.admission.input_arrived()
        self.agent.enqueue_mailbox(message)

    def take_user_input(self, expected: QueueSnapshot) -> bool:
        """Withdraw a matching visible queue without cancelling system or future input."""
        if self.get_queue_snapshot() != expected or not self._queue.take_user_input(self.agent.take_user_input):
            return False
        self._discard_queued_evidence()
        return True

    def clear_queue(self) -> dict[str, list[str]]:
        if self.admission is not None:
            self.admission.clear_inputs()
        steering = self.get_steering_messages()
        follow_up = self.get_follow_up_messages()
        self._queue.clear()
        self._discard_queued_evidence()
        log.debug_event(
            "agent", "queue.cleared", steering=len(steering), follow_up=len(follow_up)
        )
        return {"steering": steering, "followUp": follow_up, "follow_up": follow_up}

    def retire_steering(self) -> None:
        """Cancel this run's undelivered input, leaving follow-ups and mailbox intact."""
        self.agent.clear_steering_queue()
        removed = self._queue.drain("steering", "all")
        self._discard_queued_evidence("steering")
        if removed:
            self.emit_queue_update()

    def _discard_queued_evidence(self, kind: QueueKind | None = None) -> None:
        """Include held and partially bound inputs, never owners already in flight."""
        for key, item in tuple(self._queued_evidence_owners.items()):
            if kind is None or item.kind == kind:
                if self.request_evidence is not None:
                    self.request_evidence.discard_owner(item.owner)
                del self._queued_evidence_owners[key]
        for key, item in tuple(self._pending_submission_evidence.items()):
            if kind is None or item.kind == kind:
                del self._pending_submission_evidence[key]

    def mark_message_consumed(self, message: object) -> bool:
        consumed = self._queue.consume_visible(
            message,
            fallback_text=_visible_message_text(message),
        )
        if consumed:
            identity = id(message)
            queued = self._queued_evidence_owners.get(identity)
            if queued is not None and queued.delivered is message:
                self._queued_evidence_owners.pop(identity, None)
                self._in_flight_evidence_owners[identity] = (message, queued.owner)
        return consumed

    def complete_message_evidence(self, message: object) -> None:
        """Release one delivered queue owner after its message commit."""

        identity = id(message)
        in_flight = self._in_flight_evidence_owners.get(identity)
        if in_flight is None or in_flight[0] is not message:
            return
        self._in_flight_evidence_owners.pop(identity, None)
        if self.request_evidence is not None:
            self.request_evidence.discard_owner(in_flight[1])

    def discard_in_flight_evidence(self) -> None:
        """Discard queued messages that started but never reached message_end."""

        owners = tuple(
            owner for _message, owner in self._in_flight_evidence_owners.values()
        )
        self._in_flight_evidence_owners.clear()
        if self.request_evidence is not None:
            for owner in owners:
                self.request_evidence.discard_owner(owner)

    def prepare_continue_run(self) -> bool:
        last_message = (
            self.agent.state.messages[-1] if self.agent.state.messages else None
        )
        return self._queue.prepare_continue(
            previous_turn_completed=getattr(last_message, "role", None) == "assistant",
            steering_mode=cast(QueueMode, self.agent.steering_mode),
            follow_up_mode=cast(QueueMode, self.agent.follow_up_mode),
        )

    def _submit(self, kind: QueueKind, message: object) -> object:
        pending = self._pending_submission_evidence.get(id(message))
        retry_binding = pending is not None and pending.delivered is not None
        if retry_binding:
            assert pending is not None
            delivered = pending.delivered
        elif kind == "steering":
            delivered = self.agent.steer(message)
        else:
            delivered = self.agent.follow_up(message)
        if pending is not None and pending.message is message:
            if self.request_evidence is None:
                raise RuntimeError("queued request evidence has no Session runtime")
            pending.delivered = delivered
            self._queued_evidence_owners[id(delivered)] = pending
            if retry_binding:
                self.request_evidence.discard_owner(pending.owner)
            self.request_evidence.bind(
                delivered,
                pending.evidence,
                owner=pending.owner,
            )
            self._pending_submission_evidence.pop(id(message), None)
        return delivered

    def _enqueue(
        self,
        kind: QueueKind,
        *,
        visible_text: str,
        message: object,
        request_evidence: object | None,
    ) -> None:
        if self.admission is not None:
            self.admission.input_arrived()
        identity = id(message)
        if request_evidence is not None:
            self._pending_submission_evidence[identity] = _SubmissionEvidence(kind, message, request_evidence)
        try:
            self._queue.enqueue(
                kind,
                text=visible_text,
                payload=message,
            )
        except BaseException:
            pending = self._pending_submission_evidence.get(identity)
            if pending is not None and pending.delivered is None:
                self._pending_submission_evidence.pop(identity, None)
            raise

    @staticmethod
    def _observe_queue_event(event: str, item: QueuedMessageSnapshot) -> None:
        _debug_queue_event(f"queue.message_{event}", item)


def _user_message(text: str, images: list[ImagePart] | None = None) -> UserMessage:
    content: list[TextPart | ImagePart] = [TextPart(type="text", text=text)]
    if images:
        content.extend(images)
    return UserMessage(role="user", content=content, timestamp=0.0)


def _visible_message_text(message: object) -> str:
    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            _content_part_text(part) or ""
            for part in content
            if _content_part_type(part) == "text"
        )
    return ""


def _content_part_type(part: object) -> str | None:
    if isinstance(part, dict):
        value = part.get("type")
        return value if isinstance(value, str) else None
    value = getattr(part, "type", None)
    return value if isinstance(value, str) else None


def _content_part_text(part: object) -> str | None:
    if isinstance(part, dict):
        value = part.get("text")
        return value if isinstance(value, str) else None
    value = getattr(part, "text", None)
    return value if isinstance(value, str) else None


def _debug_queue_event(name: str, item: QueuedMessageSnapshot) -> None:
    log.debug_event("agent", name, id=item.id, kind=item.kind, text_len=len(item.text))
