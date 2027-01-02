"""Bounded, presentation-only feedback shared by the Hosted adapters."""

from collections.abc import Mapping

from loushang.ai.types import ToolResultMessage


def activity_name(name: object) -> str:
    if type(name) is str and name in {"read", "edit", "write", "bash", "wait_for_work"}:
        return name
    return "tool"


def result_kind(message: ToolResultMessage) -> str:
    details = message.details
    if isinstance(details, Mapping) and details.get("code") == "tool_call_superseded":
        return "skipped"
    return "errors" if message.is_error else "completed"


class ToolNotices:
    """Report observed facts only. No arguments, identifiers or output are retained."""

    def __init__(self) -> None:
        self._remaining = 16

    def observe(self, payload: Mapping[str, object]) -> str | None:
        kind = payload.get("type")
        if kind == "agent_start":
            self._remaining = 16
            return None
        if self._remaining < 0:
            return None
        message = payload.get("message")
        if kind == "tool_execution_start":
            text = f"Tool request started · {activity_name(payload.get('tool_name'))}"
        elif kind == "message_end" and isinstance(message, ToolResultMessage):
            outcome = result_kind(message)
            if message.tool_name == "ask_user" and outcome == "completed":
                text = "User choice requested"
            else:
                label = {
                    "skipped": "Tool request superseded",
                    "errors": "Tool returned an error",
                    "completed": "Tool returned a result",
                }[outcome]
                text = f"{label} · {activity_name(message.tool_name)}"
        else:
            return None
        self._remaining -= 1
        return text if self._remaining >= 0 else "Further tool notices omitted for this turn"
