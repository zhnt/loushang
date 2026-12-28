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
