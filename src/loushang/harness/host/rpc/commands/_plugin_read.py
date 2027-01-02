"""Scoped requests for read-only Plugin RPC commands."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar

from loushang.harness.host.rpc.arguments import request_exact_string
from loushang.harness.host.rpc.output import RpcOutput

_Query = TypeVar("_Query")
_Request = TypeVar("_Request")


def run_scoped_plugin_read(
    command_id: str | None,
    payload: dict[str, Any],
    *,
    command: str,
    error_prefix: str,
    selector_key: str,
    public_codes: frozenset[str],
    get_cwd: Callable[[], str],
    bind_query: Callable[[str], _Query],
    request_type: Callable[[str, str, str, str], _Request],
    project: Callable[[_Query, _Request], dict[str, object]],
    output: RpcOutput,
) -> None:
    correlation = request_exact_string(payload.get("correlationId", command_id))
    product_id = request_exact_string(payload.get("productId"))
    scope_id = request_exact_string(payload.get("scopeId"))
    selector = request_exact_string(payload.get(selector_key))
    if correlation is None or product_id is None or scope_id is None or selector is None:
        output.error(
            command=command,
            request_id=command_id,
            error=f"{error_prefix}_invalid_request",
            code="invalid_request",
        )
        return

    try:
        cwd = get_cwd()
        if not isinstance(cwd, str) or not cwd:
            raise ValueError("Plugin query has no current workspace")
        request = request_type(correlation, product_id, scope_id, selector)
        document = project(bind_query(cwd), request)
    except Exception as error:
        code = getattr(error, "code", None)
        if code not in public_codes:
            code = f"{error_prefix}_unavailable"
        output.error(command=command, request_id=command_id, error=code, code=code)
        return
    output.success(command=command, request_id=command_id, data=document)
