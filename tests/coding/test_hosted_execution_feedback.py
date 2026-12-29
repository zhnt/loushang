"""Exercise the public-facing classification at the hosted execution boundary."""
from types import SimpleNamespace

import pytest

from loushang.apphost.integrations.session_control import _assistant_outcome


@pytest.mark.parametrize(("info", "expected"), [
    ({"code": "provider", "details": {"exceptionType": "APIConnectionError"}}, "model_connection"),
    ({"code": "rate_limit"}, "model_rate_limit"),
    ({"code": "context_overflow"}, "model_context_overflow"),
    ({"code": "provider", "statusCode": 401}, "model_authentication"),
    ({"code": "secret", "details": {"exceptionType": "private"}}, "assistant_response_error"),
])
def test_only_safe_model_failure_codes_cross_the_boundary(info, expected):
    message = SimpleNamespace(stop_reason="error", error_info=info)
    assert _assistant_outcome(message).error_code == expected


def test_recovery_counts_final_tool_messages_only_and_never_exposes_contents():
    from loushang.ai.types import ToolResultMessage
    from loushang.apphost.integrations.session_control import _TurnActivity

    activity = _TurnActivity()
    for index, code in enumerate(("", "tool_call_superseded", "tool_failed")):
        result = ToolResultMessage("toolResult", str(index), "bash", [], bool(code), 1, {"code": code})
        activity.observe({"type": "message_end", "message": result})
    activity.observe({"type": "agent_end", "messages": []})
    assert activity.results == {"completed": 1, "skipped": 1, "errors": 1}
