"""Bounded stdout and lifecycle observations for one explicitly selected process."""

from __future__ import annotations

import asyncio
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol

from loushang.foundation._owned_tasks import _try_settle_owned_closes

from .contracts import (
    HostingObservation,
    HostingObservationSink,
    LaunchPreparationPort,
    ProcessExit,
    ProcessHostingPort,
    ProcessLaunchRequest,
    ProcessLease,
    ProcessStderrMode,
    ProcessStdinMode,
    ProcessStdoutMode,
    ProcessStreamSpec,
)


class ProcessHostFactory(Protocol):
    def __call__(
        self, *, observation_sink: HostingObservationSink | None = None
    ) -> ProcessHostingPort: ...


class ProcessProbeOutputError(ValueError):
    def __init__(self, reason: Literal["oversize", "trailing_data", "rejected"]) -> None:
        super().__init__(reason)
        self.reason = reason


class ProcessProbeResultError(ValueError):
    def __init__(self, reason: Literal["child_failed", "observation_invalid"]) -> None:
        super().__init__(reason)
        self.reason = reason


def python_module_probe_request(
    module: str, args: tuple[str, ...], *, cwd: Path,
) -> ProcessLaunchRequest | None:
    """Prepare a bounded-output probe under the installed Python interpreter."""
    # Keep the virtual environment launcher path so the child can import it.
    executable = Path(sys.executable).absolute()
    if not executable.is_absolute() or not executable.is_file():
        return None
    environment = {"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    for name in ("SYSTEMROOT", "WINDIR"):
        value = os.environ.get(name)
        if value:
            environment[name] = value
    return ProcessLaunchRequest(
        argv=(str(executable), "-m", module, *args),
        cwd=str(cwd),
        effective_environment=tuple(sorted(environment.items())),
        streams=ProcessStreamSpec(
            stdin=ProcessStdinMode.CLOSED,
            stdout=ProcessStdoutMode.PIPE,
            stderr=ProcessStderrMode.CAPTURE_TAIL,
        ),
    )


@dataclass(frozen=True, slots=True)
class _ProbePreparation:
    request: ProcessLaunchRequest

    async def verify_current(self) -> None:
        return None

    async def close(self) -> None:
        return None


class _ProbePreparationPort:
    async def prepare(self, request: ProcessLaunchRequest) -> _ProbePreparation:
        return _ProbePreparation(request)


class ProcessProbe:
    """Keep process custody until both the lease and host have settled."""

    def __init__(
        self,
        host_factory: ProcessHostFactory,
        *,
        max_output_bytes: int,
        max_transitions: int,
    ) -> None:
        self._host_factory = host_factory
        self._max_output_bytes = max_output_bytes
        self._max_transitions = max_transitions
        self._host: ProcessHostingPort | None = None
        self._lease: ProcessLease | None = None
        self._close_lock = asyncio.Lock()
        self.closed = False
        self.overflow = False
        self.transitions: list[str] = []
        self._backend_ids: list[str] = []

    def observe(self, observation: HostingObservation) -> None:
        if (
            type(observation) is not HostingObservation
            or len(self.transitions) >= self._max_transitions
        ):
            self.overflow = True
            return
        self.transitions.append(observation.transition.value)
        if (
            observation.backend_id is not None
            and observation.backend_id not in self._backend_ids
        ):
            self._backend_ids.append(observation.backend_id)

    def backend_id(self) -> str | None:
        return self._backend_ids[0] if len(self._backend_ids) == 1 else None

    async def run(
        self,
        request: ProcessLaunchRequest,
        preparation: LaunchPreparationPort,
        *,
        timeout_seconds: float,
    ) -> tuple[bytes, ProcessExit]:
        self._host = self._host_factory(observation_sink=self)
        async with asyncio.timeout(timeout_seconds):
            lease = await self._host.start(request, preparation)
            self._lease = lease
            output = await self._read_stdout(lease)
            exited = await lease.wait()
        return output, exited

    async def run_exact_line(
        self,
        request: ProcessLaunchRequest,
        *,
        line: bytes,
        timeout_seconds: float,
    ) -> None:
        """Verify one bounded line, successful exit and the observed process backend."""
        output, exited = await self.run(
            request, _ProbePreparationPort(), timeout_seconds=timeout_seconds
        )
        if output not in {line + b"\n", line + b"\r\n"}:
            raise ProcessProbeOutputError("rejected")
        if exited.return_code != 0:
            raise ProcessProbeResultError("child_failed")
        self.require_observed_backend()

    def require_observed_backend(self, *transitions: str) -> str:
        if self.overflow:
            raise ProcessProbeResultError("observation_invalid")
        backend = self.backend_id()
        if backend is None or not set(transitions).issubset(self.transitions):
            raise ProcessProbeResultError("observation_invalid")
        return backend

    async def close(self) -> bool:
        async with self._close_lock:
            if self.closed:
                return True
            lease, host = self._lease, self._host
            if not await _try_settle_owned_closes(
                (lambda: lease.close()) if lease is not None else None,
                (lambda: host.close()) if host is not None else None,
            ):
                return False
            self.closed = True
            self._lease = None
            self._host = None
            return True

    async def _read_stdout(self, lease: ProcessLease) -> bytes:
        output = bytearray()
        while len(output) <= self._max_output_bytes and b"\n" not in output:
            chunk = await lease.read_stdout(self._max_output_bytes + 1 - len(output))
            if not chunk:
                break
            output.extend(chunk)
        if len(output) > self._max_output_bytes:
            raise ProcessProbeOutputError("oversize")
        if b"\n" in output and await lease.read_stdout(1):
            raise ProcessProbeOutputError("trailing_data")
        return bytes(output)
