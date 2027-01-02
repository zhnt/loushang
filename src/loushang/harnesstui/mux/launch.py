"""Shell and stdio bindings for explicit foreground, local, and managed Mux launches."""

from __future__ import annotations

import sys
from collections.abc import Awaitable, Callable
from functools import partial
from typing import Protocol, TextIO

from loushang.appserver.client import AppServicePortV1, SessionDiscoveryPortV1
from loushang.appserver.execution.client import ExecutionPortV1
from loushang.appserver.protocol import MuxSelectorV1, MuxSpaceV1, SessionScopeV1

_MuxScopes = tuple[tuple[SessionScopeV1, str], ...]


class _MuxShellConnection(Protocol):
    @property
    def client(self) -> AppServicePortV1: ...

    @property
    def discovery_client(self) -> SessionDiscoveryPortV1 | None: ...

    @property
    def execution_client(self) -> ExecutionPortV1 | None: ...


class _ForegroundMuxScope(Protocol):
    @property
    def scope(self) -> SessionScopeV1: ...

    @property
    def fingerprint(self) -> str: ...


def bind_mux_connection_shell(
    *, product_id: str, first_prompt: bool = False, enable_goals: bool = False,
) -> Callable[[_MuxShellConnection, MuxSelectorV1, _MuxScopes], HostedMuxShellV1]:
    """Bind terminal presentation to a borrowed local or managed connection."""
    from ..conversation.theme import terminal_transcript_theme
    from .shell import HostedMuxShellV1

    def build(
        connection: _MuxShellConnection, selector: MuxSelectorV1, scopes: _MuxScopes,
    ) -> HostedMuxShellV1:
        return HostedMuxShellV1(
            connection.client, selector=selector, product_id=product_id, scopes=scopes,
            first_prompt=first_prompt, enable_goals=enable_goals,
            discovery_client=connection.discovery_client, execution_client=connection.execution_client,
            transcript_theme=terminal_transcript_theme(),
        )

    return build


def bind_foreground_mux_shell(
    selector_type: type[MuxSelectorV1],
    *,
    product_id: str,
    read_scopes: Callable[[], _MuxScopes],
    read_execution: Callable[[], ExecutionPortV1 | None],
) -> Callable[[AppServicePortV1, MuxSpaceV1, SessionDiscoveryPortV1], HostedMuxShellV1]:
    """Bind the selected mux by id before the foreground terminal takes over."""
    from ..conversation.theme import terminal_transcript_theme
    from .shell import HostedMuxShellV1

    def build(
        client: AppServicePortV1, selected: MuxSpaceV1, discovery: SessionDiscoveryPortV1,
    ) -> HostedMuxShellV1:
        return HostedMuxShellV1(
            client, selector=selector_type(mux_space_id=selected.mux_space_id),
            product_id=product_id, scopes=read_scopes(), discovery_client=discovery,
            close_timeout=20, execution_client=read_execution(), exit_ends_application=True,
            transcript_theme=terminal_transcript_theme(),
        )

    return build


def bind_foreground_mux_presentation(
    connection: _MuxShellConnection,
    *,
    product_id: str,
    read_launch_scopes: Callable[[], tuple[_ForegroundMuxScope, ...]],
) -> Callable[
    [type[MuxSelectorV1]],
    Callable[[AppServicePortV1, MuxSpaceV1, SessionDiscoveryPortV1], HostedMuxShellV1],
]:
    """Borrow live execution and discovery details after foreground startup."""
    return partial(
        bind_foreground_mux_shell, product_id=product_id,
        read_scopes=lambda: tuple((scope.scope, scope.fingerprint) for scope in read_launch_scopes()),
        read_execution=lambda: connection.execution_client,
    )


def load_mux_terminal_runner():
    """Load the terminal loop after the Mux route has been selected."""
    from .terminal import run_hosted_mux_shell

    return run_hosted_mux_shell


def bind_foreground_terminal_presentation(
    connection: _MuxShellConnection,
    *, product_id: str, read_launch_scopes: Callable[[], tuple[_ForegroundMuxScope, ...]],
):
    """Pair the original foreground shell with its lazily loaded terminal runner."""
    return bind_foreground_mux_presentation(
        connection, product_id=product_id, read_launch_scopes=read_launch_scopes,
    ), load_mux_terminal_runner


def bind_local_mux_presentation(*, product_id: str) -> tuple[
    Callable[[_MuxShellConnection, MuxSelectorV1, _MuxScopes], HostedMuxShellV1],
    Callable[[HostedMuxShellV1, TextIO], Awaitable[int]],
]:
    """Pair the borrowed connection's shell with the matching terminal loop."""
    return bind_mux_connection_shell(product_id=product_id), run_local_mux_terminal


async def run_local_mux_terminal(shell: HostedMuxShellV1, output: TextIO) -> int:
    return await load_mux_terminal_runner()(shell, stdin=sys.stdin, stdout=output)


# Resolve annotations after defining the factories that the shell re-exports.
from .shell import HostedMuxShellV1  # noqa: E402

__all__ = [
    "bind_foreground_mux_presentation",
    "bind_foreground_mux_shell",
    "bind_foreground_terminal_presentation",
    "bind_local_mux_presentation",
    "bind_mux_connection_shell",
    "run_local_mux_terminal",
]
