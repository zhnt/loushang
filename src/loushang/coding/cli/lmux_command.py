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
    from collections.abc import Awaitable, Callable

    from loushang.apphost.integrations._managed_mux_command import (
        _ShellFactory,
        _TerminalRunner,
    )
    from loushang.apphost.managed.connection import ManagedConnectionLeaseV1
    from loushang.harnesstui.mux.shell import HostedMuxShellV1

    from .observation import ActivityView, ProtocolBindings
    from .observation._service import Recipient, Sender, ServiceBindings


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


def _service_protocol(connection: ManagedConnectionLeaseV1 | None) -> ServiceBindings:
    from loushang.appserver.handoff.client import exchange
    from loushang.appserver.local import open_activity_stream
    from loushang.appserver.observation.service_client import Manager, Receiver
    from loushang.appserver.observation.service_wire import Introduction

    from .observation._service import ServiceBindings

    async def claim(raw: bytes, registration: bytes) -> tuple[Recipient, bytes]:
        invitation = Introduction.parse(raw)
        receiver = Receiver(await open_activity_stream(invitation.endpoint))
        return receiver, await receiver.claim(invitation, registration)

    async def offer(
        attachment: str, generation: int, pid: int, sender: bytes, recipient: bytes,
    ) -> tuple[Sender, bytes]:
        assert connection is not None
        control = connection.activity
        manager = Manager(await open_activity_stream(control.endpoint))
        intro = await manager.propose(control, attachment, generation, pid, sender, recipient)
        return manager, intro.encode()

    async def give(
        attachment: str, generation: int, show: Callable[[str], None],
        consent: Callable[[int, str], Awaitable[None]],
    ) -> str:
        assert connection is not None
        control = connection.activity
        return await exchange(
            await open_activity_stream(control.endpoint), control.value, consent,
            attachment=attachment, generation=generation, show=show,
        )

    return ServiceBindings(claim, offer if connection else None, give if connection else None)


def observe_service(stdin: TextIO, stdout: TextIO) -> int:
    from .observation._service import standalone

    return standalone(_service_protocol(None), stdin, stdout)


def observe(stdout: TextIO) -> int:
    from .observation import observe_once

    return observe_once(_protocol(), stdout)


class ManagedMuxCommand(_ManagedMuxCommandLifecycle["HostedMuxShellV1"]):
    """Process-local original owners; retain through all errors and cleanup."""

    _managed_launch = _MANAGED_LAUNCH
    _managed_command_name = "lmux"
    _managed_safe_errors = (ServiceControlError,)

    async def _receive_handoff(self, connection: ManagedConnectionLeaseV1) -> str:
        from loushang.appserver.handoff.client import exchange
        from loushang.appserver.local import open_activity_stream

        from .handoff import receive

        async def claim(code: str, confirm: Callable[[int, str], Awaitable[None]]) -> str:
            control = connection.activity
            return await exchange(await open_activity_stream(control.endpoint), control.value, confirm, code=code)

        return await receive(claim, self.stdin, self.stdout)

    def _bind_presentation(self) -> tuple[_ShellFactory[HostedMuxShellV1], _TerminalRunner[HostedMuxShellV1]]:
        from loushang.harnesstui.mux.launch import (
            bind_mux_connection_shell,
            load_mux_terminal_runner,
        )

        runner = load_mux_terminal_runner()
        if sys.platform == "linux":
            from .observation import bind_activity

            connection = self.creation.connection if self.creation else self.connection
            runner = bind_activity(
                runner, _protocol,
                lambda: _service_protocol(connection if self._service_activity else None),
            )
        return bind_mux_connection_shell(
            product_id=self._managed_launch.product_id, first_prompt=self.first_prompt, enable_goals=True,
        ), runner
