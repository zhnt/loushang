"""Optional read-only Plugin preview command over the shared Product port."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from loushang.harness.host.rpc.commands._plugin_read import run_scoped_plugin_read
from loushang.harness.host.rpc.output import RpcOutput
from loushang.harness.host.rpc.routing import LegacyRpcHandler
from loushang.harness.plugin_management.current_preview import (
    PluginCurrentPreviewQueryPort,
    PluginCurrentPreviewRequestV1,
    project_plugin_current_preview,
)

_COMMAND = "preview_current_plugins"
_PUBLIC_PRODUCT_CODES = frozenset({
    "plugin_preview_scope_mismatch",
    "plugin_preview_product_not_fenced",
    "plugin_preview_composition_invalid",
    "plugin_preview_owner_unavailable",
    "plugin_preview_settings_unavailable",
    "plugin_preview_platform_unsupported",
})


class RpcPluginPreviewCommands:
    """Bind one optional Product query without borrowing live Session authority."""

    def __init__(
        self,
        *,
        get_cwd: Callable[[], str],
        bind_query: Callable[[str], PluginCurrentPreviewQueryPort],
        output: RpcOutput,
    ) -> None:
        self._get_cwd = get_cwd
        self._bind_query = bind_query
        self._output = output

    def bindings(self) -> tuple[tuple[str, LegacyRpcHandler], ...]:
        return ((_COMMAND, self.preview_current_plugins),)

    def preview_current_plugins(
        self, command_id: str | None, payload: dict[str, Any]
    ) -> None:
        run_scoped_plugin_read(
            command_id,
            payload,
            command=_COMMAND,
            error_prefix="plugin_preview",
            selector_key="compositionSetId",
            public_codes=_PUBLIC_PRODUCT_CODES,
            get_cwd=self._get_cwd,
            bind_query=self._bind_query,
            request_type=PluginCurrentPreviewRequestV1,
            project=project_plugin_current_preview,
            output=self._output,
        )


__all__ = ["RpcPluginPreviewCommands"]
