"""Optional inherited stdio handoff for a prepared AppHost application."""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Callable
from functools import partial
from typing import TYPE_CHECKING, Generic, TypeVar

from loushang.apphost.continuity import (
    HostedApplicationContinuityRuntimeV1,
    _ContinuityAttemptLifecycle,
)
from loushang.apphost.foreground import HostedForegroundRuntimeV1, _failed, _observe
from loushang.appserver.framing import require_timeout
from loushang.appserver.protocol import AppServiceError
from loushang.appserver.stdio import InheritedStdioTransportV1

from ._foreground_process import run_foreground_process

if TYPE_CHECKING:
    from loushang.agent.types import StreamFn
    from loushang.ai.model import Model, ModelSelection
    from loushang.harness.package_product.product_runtime import (
        PackageProductRuntimeFactoryPort,
    )
    from loushang.harness.tools.core import ToolDefinition



def require_foreground_stdio_configuration(
    *, session_discovery: bool, session_execution: bool,
    connection_timeout: float, settlement_timeout: float,
) -> None:
    if type(session_discovery) is not bool:
        raise TypeError("invalid discovery activation")
    if type(session_execution) is not bool:
        raise TypeError("invalid execution activation")
    require_timeout(connection_timeout)
    require_timeout(settlement_timeout)


_LaunchT = TypeVar("_LaunchT")


class _InheritedStdioForeground(Generic[_LaunchT]):
    """Transfer a prepared application and inherited stdio to the foreground owner."""

    def __init__(
        self,
        load_startup: Callable[[], tuple[Callable[..., _ContinuityAttemptLifecycle], Callable[[_LaunchT], None]]],
        launch: _LaunchT,
        *,
        model: Model | ModelSelection | None = None,
        stream_fn: StreamFn | None = None,
        tools: list[ToolDefinition] | None = None,
        connection_timeout: float = 10.0,
        settlement_timeout: float = 60.0,
        session_discovery: bool = False,
        session_execution: bool = False,
        package_product_runtime_factory_for_session: Callable[..., PackageProductRuntimeFactoryPort] | None = None,
    ) -> None:
        require_foreground_stdio_configuration(
            session_discovery=session_discovery, session_execution=session_execution,
            connection_timeout=connection_timeout, settlement_timeout=settlement_timeout,
        )
        make_attempt, prepare_session_roots = load_startup()
        self._launch = launch
        self._attempt = make_attempt(
            launch, session_discovery=session_discovery, owned_transcripts=session_execution,
            model=model, stream_fn=stream_fn, tools=tools,
            package_product_runtime_factory_for_session=package_product_runtime_factory_for_session,
        )
        self._connection_timeout = connection_timeout
        self._settlement_timeout = settlement_timeout
        self._session_discovery = session_discovery
        self._session_execution = session_execution
        self._prepare_session_roots = partial(prepare_session_roots, launch) if session_execution else None
        self._application: HostedApplicationContinuityRuntimeV1 | None = None
        self._transport: InheritedStdioTransportV1 | None = None
        self._foreground: HostedForegroundRuntimeV1 | None = None
        self._close_task: asyncio.Task[None] | None = None
        self._started = False
        self._closing = False
        self._settled = False

    @property
    def cleanup_pending(self) -> bool:
        return not self._settled

    async def run(self, *, input_fd: int, output_fd: int) -> None:
        if self._started or self._closing:
            raise RuntimeError("hosted_command_closed")
        self._started = True
        try:
            if self._prepare_session_roots is not None:
                await asyncio.to_thread(self._prepare_session_roots)
            self._application = await self._attempt.open()
            self._transport = InheritedStdioTransportV1(
                input_fd=input_fd, output_fd=output_fd
            )
            self._foreground = HostedForegroundRuntimeV1(
                self._application,
                self._transport,
                connection_timeout=self._connection_timeout,
                settlement_timeout=self._settlement_timeout,
                session_discovery=self._session_discovery,
                session_execution=self._session_execution,
            )
            await self._foreground.run()
        finally:
            await self.close()

    async def close(self) -> None:
        self._closing = True
        if self._settled:
            return
        task = self._close_task
        if task is None or _failed(task):
            task = asyncio.create_task(self._close_once())
            task.add_done_callback(_observe)
            self._close_task = task
        await asyncio.shield(task)

    async def _close_once(self) -> None:
        if self._foreground is not None:
            await self._foreground.close()
        else:
            if self._application is not None:
                await self._application.close()
            else:
                await self._attempt.close()
            if self._transport is not None:
                await self._transport.close()
        self._settled = True


def execute_foreground_stdio_command(command: _InheritedStdioForeground[_LaunchT]) -> int:
    """Transfer stdio and report settlement through the existing process owner."""
    from loushang.hosting.user_environment import load_user_environment

    load_user_environment()
    input_fd, output_fd = sys.stdin.fileno(), sys.stdout.fileno()
    return run_foreground_process(
        lambda: command.run(input_fd=input_fd, output_fd=output_fd),
        lambda: command.cleanup_pending,
        reportable_errors=(AppServiceError,),
        interrupted="hosted_interrupted",
        failed="hosted_application_failed",
        cleanup_incomplete="hosted_cleanup_incomplete",
    )
