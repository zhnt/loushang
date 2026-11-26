"""Coding CLI composition over public managed discovery/start/connection owners.

Synchronous admission and selection precede the event loop. No native worker
outlives its borrowed journal; terminal detach closes local resources only.
The thin HostedMuxShell is an interim UI, not the final full conversation view.
"""

from __future__ import annotations

import argparse
import os
import sys
from time import monotonic
from typing import TYPE_CHECKING, TextIO

from loushang.apphost.integrations._managed_mux_command import (
    _ManagedMuxCommandLifecycle,
)
from loushang.apphost.managed._files import (
    ManagedStorageError,
)
from loushang.apphost.managed.defaults import (
    ManagedDefaultsV1,
    resolve_managed_defaults,
)
from loushang.apphost.managed.discovery import (
    ManagedDiscoveryV1,
)
from loushang.coding.hosted.managed.process import (
    APPLICATION_ID,
    ENDPOINT,
    coding_managed_process_request,
)

from .lmux_stop_all import StopAll
from .mux import _bind_coding_mux_shell, _execute

if TYPE_CHECKING:
    from loushang.apphost.integrations._managed_mux_command import (
        _ShellFactory,
        _TerminalRunner,
    )
    from loushang.apphost.managed.starter import ManagedLaunchRequestFactoryV1
    from loushang.harnesstui.mux.shell import HostedMuxShellV1


class ManagedMuxCommand(_ManagedMuxCommandLifecycle["HostedMuxShellV1"]):
    """Process-local original owners; retain through all errors and cleanup."""

    def __init__(
        self,
        defaults: ManagedDefaultsV1,
        environment: dict[str, str],
        *,
        stdin: TextIO,
        stdout: TextIO,
    ) -> None:
        self.defaults, self.environment = defaults, dict(environment)
        self.stdin, self.stdout = stdin, stdout
        super().__init__()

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

    def _execute_probe(self) -> int:
        return _execute(self._run_probe, self._probe_pending)

    def _confirm_yes(self, prompt: str, *, ignore_case: bool = False, end: str = "") -> bool:
        print(prompt, file=self.stdout, end=end, flush=True)
        answer = self.stdin.readline(8)
        if not answer.endswith("\n"):
            return False
        value = answer.strip()
        return (value.lower() if ignore_case else value) == "yes"

    def _confirm_close(self, will_send: bool) -> bool:
        prompt = (
            "This closes only the selected mux; persistent Session files are kept. Continue [yes/No]?"
            if will_send else
            "Query and reconcile only; no close request will be resent. Continue [yes/No]?"
        )
        return self._confirm_yes(prompt, ignore_case=True, end="\n")

    def _prepare_stop_all(self, args: argparse.Namespace, discovery: ManagedDiscoveryV1) -> bool:
        assert self.namespace is not None
        snapshot = self._preview_stop_all(discovery)
        if not args.yes and not self._confirm_yes(
            "Stop these exact instances using one shared 30s budget? Type yes: "
        ):
            return False
        self.deadline = monotonic() + 30
        self.stop_all = StopAll(
            self.namespace, self.defaults, snapshot, deadline=self.deadline, emit=self._emit_value
        )
        return True


def execute(args: argparse.Namespace, *, stdin: TextIO, stdout: TextIO, stderr: TextIO) -> int:
    command = None
    status = 0
    try:
        environment = dict(os.environ)
        defaults = resolve_managed_defaults(environ=environment)
        command = ManagedMuxCommand(defaults, environment, stdin=stdin, stdout=stdout)
        if command.prepare(args):
            status = _execute(command.run, command.finish_native_if_idle)
        status = status or command.result_status
    except KeyboardInterrupt:
        print("lmux_interrupted", file=stderr)
        status = 130
    except ManagedStorageError as error:
        print("lmux_" + error.code, file=stderr)
        status = 1
    except Exception:
        print("lmux_unavailable", file=stderr)
        status = 1
    finally:
        if command is not None:
            if command.active:
                print("lmux_cleanup_incomplete", file=stderr, flush=True)
                os._exit(status or 1)
            try:
                command.close_native()
            except BaseException:
                print("lmux_cleanup_incomplete", file=stderr, flush=True)
                os._exit(status or 1)
    return status
