"""Managed service control over the existing admission and lifetime owners.

The control entry admits storage for an explicitly selected service.
ManagedServiceCoordinatorV1 selects no Product and initializes no directories.
It starts/reuses admitted storage; its caller retains the journal/event loop
through close. A cancelled waiter never stops the accepted background service.
"""

from __future__ import annotations

import asyncio
import json
import sqlite3
import sys
from collections.abc import Awaitable, Callable
from contextlib import AsyncExitStack, closing
from functools import partial
from pathlib import Path
from time import monotonic
from typing import Literal

from loushang.appserver.client import AppConnectionClosedError
from loushang.appserver.local_auth import LocalAuthenticationError
from loushang.appserver.local_record import (
    LocalRecordError,
    LocalRecordErrorCodeV1,
    require_endpoint,
)
from loushang.appserver.protocol import AppServiceError, InvalidAppMessageError
from loushang.foundation.platform_paths import resolve_platform_home
from loushang.hosting.errors import HostingError

from ._files import ManagedStorageError, _check_deadline
from .child import _spawn
from .connection import ManagedConnectionLeaseV1, _settled_native
from .contracts import (
    ManagedHandoffPhaseV1,
    ManagedInstanceRefV1,
    ManagedNamespaceV1,
    ManagedServiceKeyV1,
)
from .defaults import ManagedDefaultsV1, resolve_managed_defaults
from .invocation import InstalledManagedLaunchProfile
from .lifecycle import ManagedServiceJournalV1, ManagedServiceStateV1
from .namespace_admission import ManagedNamespaceAdmissionV1
from .paths import resolve_managed_service_paths
from .service_admission import ManagedServiceAdmissionV1
from .starter import ManagedLaunchRequestFactoryV1, ManagedServiceStarterV1
from .stopper import ManagedServiceStopOperationV1

_START_CONTENTION = frozenset({"busy", "conflict", "invalid_record", "unavailable"})


class ManagedServiceCoordinatorV1:
    """Own one generated operation ID and at most one native start attempt.

    Competing callers may converge on one instance. Once selected, replacement
    is refused; neither absent endpoints nor failed authentication starts another
    child. Only read/connection attempts and the original birth registration are
    retried. This is not durable historical operation deduplication or recovery.
    """

    def __init__(
        self, journal: ManagedServiceJournalV1, namespace: ManagedNamespaceV1,
        service: ManagedServiceKeyV1, *, runtime_root: str, endpoint: str,
        request_factory: ManagedLaunchRequestFactoryV1,
        check_start: Callable[[], None] | None = None,
        temporary_override: str | None = None,
        trace_deadline_ms: int | None = None, activity: bool = False,
    ) -> None:
        require_endpoint(endpoint)
        self._starter = ManagedServiceStarterV1(
            journal, namespace, service, runtime_root=runtime_root, request_factory=request_factory,
            check_start=check_start,
            temporary_override=temporary_override,
            trace_deadline_ms=trace_deadline_ms,
        )
        self._journal, self._namespace, self._service = journal, namespace, service
        self._runtime_root, self._endpoint = runtime_root, endpoint
        self._activity = activity
        self._trace_deadline_ms = trace_deadline_ms
        self._instance: ManagedInstanceRefV1 | None = None
        self._connection: ManagedConnectionLeaseV1 | None = None
        self._task: asyncio.Task[None] | None = None
        self._close_task: asyncio.Task[None] | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._deadline: float | None = None
        self._closing = self._ready = self._settled = False

    @property
    def operation_id(self) -> str:
        return self._starter._attempt

    @property
    def instance(self) -> ManagedInstanceRefV1 | None:
        return self._instance

    @property
    def cleanup_pending(self) -> bool:
        return not self._settled

    def _bind_loop(self) -> None:
        loop = asyncio.get_running_loop()
        if self._loop is None:
            self._loop = loop
        elif self._loop is not loop:
            raise ManagedStorageError("conflict")

    def _check(self, deadline: float) -> None:
        _check_deadline(deadline)
        if self._closing:
            raise ManagedStorageError("closed")

    async def ensure_started(self, *, deadline: float) -> ManagedConnectionLeaseV1:
        """Start/reuse, then return a borrowed exact-instance connection lease.

        Rejoining this operation uses its original deadline, never a new budget.
        Closing the returned lease does not transfer ownership from this object.
        """
        self._bind_loop()
        self._check(deadline)
        if self._task is None:
            self._deadline = deadline
            self._task = _spawn(self._ensure_once(deadline))
        elif deadline != self._deadline:
            raise ManagedStorageError("conflict")
        await asyncio.shield(self._task)
        self._check(deadline)
        if not self._ready or self._connection is None:
            raise ManagedStorageError("unavailable")
        # A borrower may have explicitly closed its lease between joins.
        # Rejoining observes that closure; it never silently reconnects.
        _ = self._connection.client
        return self._connection

    async def _read(self, deadline: float) -> ManagedServiceStateV1 | None:
        while True:
            self._check(deadline)
            try:
                return await _settled_native(lambda: self._journal.read(deadline=deadline))
            except ManagedStorageError as error:
                if error.code != "busy":
                    raise
                await self._pause(deadline)

    async def observe_requested_trace(
        self, *, deadline: float,
    ) -> Literal["applied", "expired", "not_applied_reused_instance", "not_confirmed"]:
        """Read the exact startup fact; never install, restart or extend trace.

        Uses the original startup budget. Missing/late evidence is unknown,
        not proof of non-application. Applied describes a historical fact.
        """
        self._bind_loop()
        if self._trace_deadline_ms is None or not self._ready or self._instance is None or self._closing:
            raise ManagedStorageError("conflict")
        if self._deadline is None or deadline > self._deadline:
            raise ManagedStorageError("conflict")
        while True:
            try:
                state = await self._read(deadline)
            except ManagedStorageError as error:
                if error.code == "busy" and monotonic() >= deadline:
                    return "not_confirmed"
                raise
            if state is None or state.handoff.instance != self._instance:
                raise ManagedStorageError("conflict")
            if state.handoff.attempt_id != self.operation_id:
                return "not_applied_reused_instance"
            receipt = state.trace_application
            if receipt is not None:
                if receipt.deadline_ms != self._trace_deadline_ms:
                    raise ManagedStorageError("conflict")
                return "expired" if monotonic() * 1000 >= receipt.deadline_ms else "applied"
            if state.handoff.stop_requested or monotonic() * 1000 >= self._trace_deadline_ms:
                return "not_confirmed"
            if monotonic() >= deadline:
                return "not_confirmed"
            await asyncio.sleep(min(0.05, max(0, deadline - monotonic())))

    async def _pause(self, deadline: float, *, interval: float = 0.05) -> None:
        self._check(deadline)
        await asyncio.sleep(min(interval, max(0.0, deadline - monotonic())))
        self._check(deadline)

    async def _ensure_once(self, deadline: float) -> None:
        state = await self._read(deadline)
        if state is not None:
            state = await _settled_native(partial(self._journal.recover_exited, state, deadline=deadline))
        if state is None or state.reusable:
            self._check(deadline)
            try:
                state = await _settled_native(lambda: self._starter.start(expected=state, deadline=deadline))
            except ManagedStorageError as error:
                if error.code not in {"busy", "conflict", "unavailable"}:
                    raise
                # Observe after unknown/CAS contention; never replay start.
                state = await self._read(deadline)
                # A competing start can hold the control lock before its
                # generation becomes durable. Keep observing that same
                # attempt's original budget instead of treating one empty
                # read as proof that no winner exists.
                while (state is None or state.reusable) and error.code in {"busy", "conflict"}:
                    await self._pause(deadline)
                    state = await self._read(deadline)
                if state is None or state.reusable:
                    raise error
        assert state is not None
        self._instance = state.handoff.instance
        while True:
            self._check(deadline)
            if (state.handoff.instance != self._instance or state.handoff.stop_requested
                    or state.handoff.phase is ManagedHandoffPhaseV1.ABORTING or state.reusable):
                conflict = ManagedStorageError("conflict")
                conflict.add_note(
                    "managed_start_observation "
                    f"instance_changed={state.handoff.instance != self._instance} "
                    f"own_attempt={state.handoff.attempt_id == self.operation_id} "
                    f"phase={state.handoff.phase.value} "
                    f"stop_requested={state.handoff.stop_requested} "
                    f"native_identity_present={state.native_identity is not None} "
                    f"process_exited={state.evidence.process_exited} "
                    f"process_scope_settled={state.evidence.process_scope_settled} "
                    f"cleanly_stopped={state.cleanly_stopped}"
                )
                raise conflict
            process = self._starter._process
            if (state.handoff.attempt_id == self.operation_id and state.native_identity is None
                    and process is not None and process.identity is not None):
                try:
                    state = await _settled_native(lambda: self._starter.register_birth(deadline=deadline))
                except ManagedStorageError as error:
                    if error.code != "busy":
                        raise
            if state.handoff.phase is ManagedHandoffPhaseV1.COMMITTED:
                self._connection = ManagedConnectionLeaseV1(
                    self._journal, self._namespace, self._service, self._instance,
                    runtime_root=self._runtime_root, endpoint=self._endpoint, activity=self._activity,
                )
                try:
                    await self._connection.prepare(deadline=deadline)
                except (LocalRecordError, ConnectionRefusedError, AppConnectionClosedError, ManagedStorageError) as error:
                    if (getattr(self._connection, "goal_negotiation_started", False) is True
                            or self._activity and self._connection.activity_attempted):
                        raise
                    if isinstance(error, LocalRecordError) and error.code is not LocalRecordErrorCodeV1.NOT_FOUND:
                        raise
                    if isinstance(error, ManagedStorageError) and error.code != "busy":
                        raise
                    # Read-only readiness retry, only after original cleanup.
                    await self._connection.close()
                    self._connection = None
                else:
                    self._check(deadline)
                    self._ready = True
                    return
            # The child's recovery holds this same lifecycle fence. Leave
            # room for it to take the lock before another parent read.
            interval = 1.0 if state.handoff.phase is ManagedHandoffPhaseV1.PROVISIONAL else 0.05
            await self._pause(deadline, interval=interval)
            current = await self._read(deadline)
            if current is None:
                raise ManagedStorageError("unavailable")
            state = current

    def fence(self) -> None:
        """Prevent further startup/reuse work without closing borrowed delivery."""
        self._bind_loop()
        self._closing = True
        self._ready = False
        self._starter.fence()

    async def close(self) -> None:
        self.fence()
        task = self._close_task
        if task is None or (task.done() and (task.cancelled() or task.exception() is not None)):
            task = self._close_task = _spawn(self._close_once())
        await asyncio.shield(task)

    async def _close_once(self) -> None:
        if self._task is not None:
            await asyncio.gather(self._task, return_exceptions=True)
        errors: list[BaseException] = []
        if self._connection is not None:
            try:
                await self._connection.close()
            except BaseException as error:
                errors.append(error)
            else:
                self._connection = None
        try:
            await _settled_native(self._starter.close)
        except BaseException as error:
            errors.append(error)
        if errors:
            raise errors[0]
        self._settled = True


_HostControl = Callable[[str, str | None], Awaitable[dict[str, object]]]


async def _run_installed_web(binary: Path, action: str) -> dict[str, object]:
    try:
        child = await asyncio.create_subprocess_exec(
            str(binary), f"--managed-{action}", stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            output, _ = await asyncio.wait_for(child.communicate(), 14)
        finally:
            if child.returncode is None:
                child.kill()
                await child.wait()
        if child.returncode == 0:
            result = json.loads(output)
            if isinstance(result, dict):
                return result
    except (OSError, TimeoutError, ValueError):
        pass
    return {"state": "unknown", "errorCode": f"web_{action}_failed"}


async def control_installed_web_service(
    host: _HostControl, binary: Path, operation: str, expected: str | None,
    *, instance_changed: Callable[[str], RuntimeError],
) -> dict[str, object]:
    """Coordinate the optional frontend through the original managed service control."""
    if operation == "status":
        return {**await host(operation, expected), "web": await _run_installed_web(binary, "status")}

    state = resolve_platform_home() / "state"
    state.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    state.mkdir(mode=0o700, exist_ok=True)
    with closing(sqlite3.connect(state / "frontend-service.sqlite3", timeout=1)) as lease:
        try:
            lease.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode != sqlite3.SQLITE_BUSY:
                raise
            raise instance_changed("service_busy") from error
        return await _transition_installed_web(host, binary, operation, expected, instance_changed)


async def _transition_installed_web(
    host: _HostControl, binary: Path, operation: str, expected: str | None,
    error: Callable[[str], RuntimeError],
) -> dict[str, object]:
    web: dict[str, object] = {}
    if operation in {"stop", "restart"}:
        current = await host("status", None)
        instance = current.get("instanceId")
        if (expected is not None and expected != instance) or (
            operation == "restart" and not isinstance(instance, str)
        ):
            raise error("instance_changed")
        if isinstance(instance, str):
            expected = instance
        web = await _run_installed_web(binary, "stop")
    reply = await host(operation, expected)
    if operation in {"start", "restart"} and reply.get("state") == "running":
        web = await _run_installed_web(binary, "start") if "errorCode" not in web else web
    return {**reply, "web": web}


def bind_installed_managed_service(
    launch: InstalledManagedLaunchProfile, *, error_factory: Callable[[str], Exception],
) -> Callable[..., Awaitable[dict[str, object]]]:
    """Use a published launch profile for the installed service commands."""
    async def control(
        operation: str, expected: str | None, *,
        request_factory: ManagedLaunchRequestFactoryV1 | None = None,
    ) -> dict[str, object]:
        return await control_installed_managed_service(
            operation, expected, service_alias=launch.product_id,
            application_id=launch.application_id, endpoint=launch.endpoint,
            select_request_factory=lambda: request_factory or launch.request_factory(),
            error_factory=error_factory, check_host_start=launch.check_start,
        )

    return control


async def control_installed_managed_service(
    operation: str,
    expected: str | None,
    *,
    service_alias: str,
    application_id: str,
    endpoint: str,
    select_request_factory: Callable[[], ManagedLaunchRequestFactoryV1],
    error_factory: Callable[[str], Exception],
    check_host_start: Callable[[str], None] | None = None,
) -> dict[str, object]:
    """Run the installed service operation with the host budget and safe errors."""
    try:
        timeout = 60.0 if operation == "restart" else 30.0
        if sys.platform == "win32" and operation in {"start", "restart"}:
            timeout += 15.0  # Reserve additional time for Windows child admission.
        deadline = monotonic() + timeout
        defaults = resolve_managed_defaults()
        return await control_managed_service(
            operation, expected, defaults=defaults,
            check_start=(partial(check_host_start, defaults.namespace.platform_home) if check_host_start else None),
            service_alias=service_alias, application_id=application_id, endpoint=endpoint,
            deadline=deadline, select_request_factory=select_request_factory,
            error_factory=error_factory, observe_start_contention=True,
        )
    except LocalAuthenticationError as error:
        raise error_factory("authentication_failed") from error
    except AppConnectionClosedError as error:
        raise error_factory("connection_failed") from error
    except InvalidAppMessageError as error:
        raise error_factory("protocol_incompatible") from error
    except (AppServiceError, LocalRecordError) as error:
        raise error_factory(error.code.value) from error
    except ManagedStorageError as error:
        raise error_factory(error.code) from error
    except HostingError as error:
        raise error_factory(error.category.value) from error


async def control_managed_service(
    operation: str,
    expected: str | None,
    *,
    defaults: ManagedDefaultsV1,
    service_alias: str,
    application_id: str,
    endpoint: str,
    deadline: float,
    select_request_factory: Callable[[], ManagedLaunchRequestFactoryV1],
    error_factory: Callable[[str], Exception],
    check_start: Callable[[], None] | None = None,
    observe_start_contention: bool = False,
) -> dict[str, object]:
    """Control one explicitly selected service and settle its local owners.

    The caller selects Product identity, deadline, launch policy and safe error
    type. The start check runs only for a new launch, before its durable claim.
    Closing local owners never implies stopping an accepted background service.
    With contention observation enabled, a start may observe the winner.
    """
    control = partial(
        _control_managed_service_once, defaults=defaults, service_alias=service_alias,
        application_id=application_id, endpoint=endpoint,
        select_request_factory=select_request_factory, error_factory=error_factory, check_start=check_start,
    )
    try:
        return await control(operation, expected, deadline=deadline)
    except ManagedStorageError as error:
        if (
            not observe_start_contention or operation != "start"
            or error.code not in _START_CONTENTION or getattr(error, "__notes__", False)
        ):
            raise
        # Admission by a concurrent caller is visible only once it has settled.
        # Observe the original instance only, without replaying start.
        observe_until = monotonic() + 2.0
        while monotonic() < observe_until:
            try:
                observed = await control("status", None, deadline=observe_until)
            except LocalRecordError as record_error:
                # The winning start can commit before the endpoint record is published.
                # Only observe readiness again, never replay start or ignore an invalid record.
                if record_error.code is not LocalRecordErrorCodeV1.NOT_FOUND or getattr(record_error, "__notes__", False):
                    raise
                observe_until = max(observe_until, deadline)
            except ManagedStorageError as observation:
                if observation.code not in _START_CONTENTION:
                    raise
            else:
                state = observed["state"]
                if state == "running":
                    return observed
                if state == "starting":
                    observe_until = max(observe_until, deadline)
                elif state not in {"not_running", "exited"}:
                    break
            await asyncio.sleep(0.05)
        raise


async def _control_managed_service_once(
    operation: str,
    expected: str | None,
    *,
    defaults: ManagedDefaultsV1,
    service_alias: str,
    application_id: str,
    endpoint: str,
    deadline: float,
    select_request_factory: Callable[[], ManagedLaunchRequestFactoryV1],
    error_factory: Callable[[str], Exception],
    check_start: Callable[[], None] | None,
) -> dict[str, object]:
    def _absent(operation: str, expected: str | None) -> dict[str, object]:
        if expected is not None or operation == "restart":
            raise error_factory("instance_changed")
        return {"state": "not_running"}

    def _recorded_state(state: ManagedServiceStateV1 | None) -> str:
        if state is None or state.cleanly_stopped:
            return "not_running"
        if state.reusable:
            return "exited"
        if state.evidence.process_exited:
            raise error_factory("unclean_exit")
        if state.handoff.stop_requested:
            return "stopping"
        return {
            ManagedHandoffPhaseV1.COMMITTED: "running",
            ManagedHandoffPhaseV1.ABORTING: "unknown",
        }.get(state.handoff.phase, "starting")

    def _running(connection: ManagedConnectionLeaseV1, state: ManagedServiceStateV1 | None) -> dict[str, object]:
        if connection.application_id != application_id or connection.execution_client is None:
            raise error_factory("protocol_incompatible")
        return {
            "state": "running",
            "instanceId": connection.instance.instance_id,
            "serviceInstanceId": connection.execution_client.service_instance_id,
            "recordRoot": str(connection.record_root),
            "pid": state.native_identity.pid if state and state.native_identity else None,
        }

    namespace = defaults.namespace
    service = ManagedServiceKeyV1(service_alias, namespace.platform_home)
    runtime = str(defaults.platform.runtime)
    paths = resolve_managed_service_paths(namespace, service, runtime_root=runtime)
    admission = ManagedNamespaceAdmissionV1(namespace, runtime_root=runtime, create_if_missing=operation == "start")

    async with AsyncExitStack() as owners:
        owners.push_async_callback(_settled_native, admission.close)
        try:
            registry = await _settled_native(lambda: admission.open(deadline=deadline, wait_for_lock=True))
            if operation == "start":
                admitted = ManagedServiceAdmissionV1(admission, service)
                owners.push_async_callback(_settled_native, admitted.close)
                journal = await _settled_native(lambda: admitted.open(deadline=deadline, wait_for_lock=True))
            else:
                journal = ManagedServiceJournalV1(registry, namespace, service, Path(paths.lifecycle), defer_open=True)
                owners.push_async_callback(_settled_native, journal.close)
                await _settled_native(lambda: journal.open(deadline=deadline, wait_for_lock=True))
        except ManagedStorageError as storage_error:
            if storage_error.code == "not_found" and operation != "start":
                return _absent(operation, expected)
            raise

        state = await _settled_native(lambda: journal.read(deadline=deadline, wait_for_lock=True))
        if operation in {"stop", "restart"}:
            if state is None or state.cleanly_stopped:
                return _absent(operation, expected)
            instance = state.handoff.instance
            if expected is not None and expected != instance.instance_id:
                raise error_factory("instance_changed")
            stopper = ManagedServiceStopOperationV1(journal, namespace, service, instance, runtime_root=runtime)
            try:
                stopped = await stopper.run(deadline=deadline)
            finally:
                await stopper.close()
            if not stopped.cleanly_stopped:
                # 增强诊断信息：明确指出哪些清理步骤未完成
                evidence = stopped.evidence
                error = error_factory("cleanup_incomplete")
                if hasattr(error, 'add_note'):
                    error.add_note(
                        f"cleanup_incomplete_details: process_exited={evidence.process_exited}, "
                        f"application_cleanup_completed={evidence.application_cleanup_completed}, "
                        f"process_scope_settled={evidence.process_scope_settled}, "
                        f"instance_id={instance.instance_id}"
                    )
                raise error
            if operation == "stop":
                return {"state": "not_running", "cleanlyStopped": True}

        if operation in {"start", "restart"}:
            starter = ManagedServiceCoordinatorV1(
                journal, namespace, service, runtime_root=runtime, endpoint=endpoint,
                temporary_override=defaults.temporary_override,
                request_factory=select_request_factory(),
                check_start=check_start,
            )
            owners.push_async_callback(starter.close)
            ready = await starter.ensure_started(deadline=deadline)
            return _running(ready, await _settled_native(lambda: journal.read(deadline=deadline, wait_for_lock=True)))

        if state is not None:
            state = await _settled_native(partial(journal.recover_exited, state, deadline=deadline))
        status = _recorded_state(state)
        if status != "running":
            return {"state": status}
        assert state is not None
        connection = ManagedConnectionLeaseV1(
            journal, namespace, service, state.handoff.instance, runtime_root=runtime, endpoint=endpoint,
        )
        owners.push_async_callback(connection.close)
        await connection.prepare(deadline=deadline)
        return _running(connection, state)


__all__ = ["ManagedServiceCoordinatorV1", "control_installed_managed_service", "control_managed_service"]
