"""Coding launch and terminal bindings for AppHost's managed mux command."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, TextIO

from loushang.apphost.integrations._managed_mux_command import (
    _ManagedMuxCommandLifecycle,
)
from loushang.coding.hosted.managed.process import _MANAGED_LAUNCH
from loushang.coding.hosted.managed.service import ServiceControlError

if TYPE_CHECKING:
    import asyncio

    from loushang.apphost.integrations._managed_mux_command import (
        _ShellFactory,
        _TerminalRunner,
    )
    from loushang.harnesstui.mux.shell import HostedMuxShellV1

    from .observation import ActivityView, ProtocolBindings


def _protocol() -> ProtocolBindings:
    from loushang.appserver.framing import AsyncioStreamTransportV1
    from loushang.appserver.observation.client import ObservationClientV1
    from loushang.appserver.observation.server import (
        ObservationApprovalV1,
        ObservationServerV1,
    )

    from .observation import ProtocolBindings

    def serve(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, view: ActivityView) -> ObservationServerV1:
        pipe = AsyncioStreamTransportV1(reader, writer)
        return ObservationServerV1(pipe, ObservationApprovalV1(pipe, lambda: view), before_read=view.prepare)

    return ProtocolBindings(lambda r, w: ObservationClientV1(AsyncioStreamTransportV1(r, w)), serve)


def observe(stdout: TextIO) -> int:
    from .observation import observe_once

    return observe_once(_protocol(), stdout)


class ManagedMuxCommand(_ManagedMuxCommandLifecycle["HostedMuxShellV1"]):
    """Process-local original owners; retain through all errors and cleanup."""

    _managed_launch = _MANAGED_LAUNCH
    _managed_command_name = "lmux"
    _managed_safe_errors = (ServiceControlError,)

    def _bind_presentation(self) -> tuple[_ShellFactory[HostedMuxShellV1], _TerminalRunner[HostedMuxShellV1]]:
        from loushang.harnesstui.mux.launch import (
            bind_mux_connection_shell,
            load_mux_terminal_runner,
        )

        runner = load_mux_terminal_runner()
        if sys.platform == "linux":
            from .observation import bind_activity

            runner = bind_activity(runner, _protocol)
        return bind_mux_connection_shell(product_id=self._managed_launch.product_id), runner
