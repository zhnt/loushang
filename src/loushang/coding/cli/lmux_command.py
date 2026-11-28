"""Coding launch and terminal bindings for AppHost's managed mux command."""

from __future__ import annotations

import argparse
import sys
from typing import TYPE_CHECKING, TextIO

from loushang.apphost.integrations._managed_mux_command import (
    _ManagedMuxCommandLifecycle,
)
from loushang.coding.hosted.managed.process import (
    APPLICATION_ID,
    ENDPOINT,
    coding_managed_process_request,
)

from .mux import _bind_coding_mux_shell

if TYPE_CHECKING:
    from loushang.apphost.integrations._managed_mux_command import (
        _ShellFactory,
        _TerminalRunner,
    )
    from loushang.apphost.managed.starter import ManagedLaunchRequestFactoryV1
    from loushang.harnesstui.mux.shell import HostedMuxShellV1


class ManagedMuxCommand(_ManagedMuxCommandLifecycle["HostedMuxShellV1"]):
    """Process-local original owners; retain through all errors and cleanup."""

    _managed_product_id = "coding"
    _managed_command_name = "lmux"

    @property
    def _managed_application_id(self) -> str:
        return APPLICATION_ID

    @property
    def _managed_endpoint(self) -> str:
        return ENDPOINT

    @property
    def _managed_request_factory(self) -> ManagedLaunchRequestFactoryV1:
        return lambda invocation, descriptor: coding_managed_process_request(
            invocation, descriptor, executable=sys.executable, environment=self.environment,
        )

    def _bind_shell(self) -> _ShellFactory[HostedMuxShellV1]:
        return _bind_coding_mux_shell()

    def _bind_terminal_runner(self) -> _TerminalRunner[HostedMuxShellV1]:
        from loushang.harnesstui.mux.terminal import run_hosted_mux_shell

        return run_hosted_mux_shell


def execute(args: argparse.Namespace, *, stdin: TextIO, stdout: TextIO, stderr: TextIO) -> int:
    return ManagedMuxCommand.run_command(args, stdin=stdin, stdout=stdout, stderr=stderr)
