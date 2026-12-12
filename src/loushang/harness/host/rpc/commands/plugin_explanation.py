"""Optional scoped Plugin operation explanation RPC command."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from loushang.harness.host.rpc.commands._plugin_read import run_scoped_plugin_read
from loushang.harness.host.rpc.output import RpcOutput
from loushang.harness.host.rpc.routing import LegacyRpcHandler
from loushang.harness.plugin_management.operation_explanation import (
    PluginOperationExplanationQueryPort,
    PluginOperationExplanationRequestV1,
    project_plugin_operation_explanation,
)

_COMMAND = "explain_plugin_operation"
_PUBLIC_PRODUCT_CODES = frozenset({
    "plugin_explanation_scope_mismatch",
    "plugin_explanation_product_not_fenced",
    "plugin_explanation_platform_unsupported",
})


class RpcPluginExplanationCommands:
    def __init__(
        self,
        *,
        get_cwd: Callable[[], str],
        bind_query: Callable[[str], PluginOperationExplanationQueryPort],
        output: RpcOutput,
    ) -> None:
        self._get_cwd = get_cwd
        self._bind_query = bind_query
        self._output = output

    def bindings(self) -> tuple[tuple[str, LegacyRpcHandler], ...]:
        return ((_COMMAND, self.explain_plugin_operation),)

    def explain_plugin_operation(
        self, command_id: str | None, payload: dict[str, Any]
    ) -> None:
        run_scoped_plugin_read(
            command_id,
            payload,
            command=_COMMAND,
            error_prefix="plugin_explanation",
            selector_key="operationId",
            public_codes=_PUBLIC_PRODUCT_CODES,
            get_cwd=self._get_cwd,
            bind_query=self._bind_query,
            request_type=PluginOperationExplanationRequestV1,
            project=project_plugin_operation_explanation,
            output=self._output,
        )


__all__ = ["RpcPluginExplanationCommands"]
