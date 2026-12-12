"""Startup handoff from a local application command to its ready deployment."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from collections.abc import Callable, Coroutine
from dataclasses import Field, dataclass, field, replace
from functools import partial
from hashlib import sha256
from pathlib import Path
from secrets import token_hex
from typing import TYPE_CHECKING, Any, ClassVar, Protocol, TypeVar, Unpack, cast

from loushang.appserver.app_tunnel_record import read_app_tunnel_record
from loushang.appserver.local_record import (
    LocalConnectionDirectoryV1,
    LocalConnectionRecordV1,
    LocalRecordScopeV1,
)
from loushang.appserver.managed_mux import ManagedMuxCreatedV1, ManagedMuxCreateV1
from loushang.appserver.protocol.connection_profile import AppConnectionProfileV1
from loushang.appservice.continuity import ApplicationContinuityRecordV1
from loushang.appservice.continuity_file import JsonFileApplicationContinuityStoreV1
from loushang.appservice.managed_mux import CommitMux, ManagedMuxServiceBindingV1
from loushang.foundation.platform_paths import resolve_platform_home
from loushang.harness.machine_resources import prepare_private_directory_chain
from loushang.hosting.foreground_service import foreground_stop_signals
from loushang.hosting.service_launchd import (
    LaunchdUserJob,
    require_stopped_legacy_user_job,
)

from . import local
from .application import HostedApplicationError
from .continuity import HostedApplicationContinuityRuntimeV1
from .local import _LocalStartup, _require_budget, _wait
from .managed._files import ManagedStorageError
from .managed.contracts import ManagedContractError
from .managed.invocation import (
    ManagedChildInvocationV1,
    _require_managed_product_invocation,
)
from .managed.paths import (
    _overlaps,
    _resolve_managed_invocation_paths,
    _session_storage_roots,
    require_separate_managed_session_storage,
)

if TYPE_CHECKING:
    from loushang.agent.types import StreamFn
    from loushang.ai.model import Model, ModelSelection
    from loushang.harness.package_product.product_runtime import (
        PackageProductRuntimeFactoryPort,
    )
    from loushang.harness.tools.core import ToolDefinition

    from .integrations._canonical_transcript_identity import CanonicalTranscriptScope
    from .integrations._continuity_preparation import _ContinuitySessionInputs
    from .integrations._foreground_launch import _ScopedForegroundLaunch
    from .managed.bootstrap import (
        ManagedChildApplicationPreparation,
        ManagedChildBootstrapV1,
    )
    from .managed.child import ManagedChildApplicationPortV1
    from .managed.invocation import InstalledManagedLaunchProfile
    from .managed.output_capture import ManagedOutputCaptureFactory


def publish_local_service_endpoint(endpoint: Path, value: dict[str, object]) -> None:
    """Publish the endpoint after the same deployment has signalled readiness."""
    temporary = endpoint.with_suffix(".tmp")
    temporary.write_text(json.dumps(value) + "\n")
    temporary.replace(endpoint)


@dataclass
class _ForegroundMuxAdmission:
    owner: ForegroundNamedMuxProvisioner
    request: ManagedMuxCreateV1

    async def acquire(self) -> None:
        if self.owner.fenced or self.owner.issued.get(self.request.operation_id) != self.request:
            raise ValueError("foreground_mux_fenced")

    def check_creation(self, previous: ManagedMuxCreatedV1 | None) -> None:
        if previous is not None and (previous.operation_id, previous.name) != (
            self.request.operation_id, self.request.name,
        ):
            raise ValueError("foreground_mux_conflict")

    async def close(self) -> None:
        # This permit borrows process-local authority without a native lease.
        return None


def _foreground_service_id(application_root: Path) -> str:
    return sha256(str(application_root).encode()).hexdigest()


async def import_foreground_continuity(
    root: Path, import_record: Callable[[ApplicationContinuityRecordV1], ApplicationContinuityRecordV1], *,
    application_id: str, service_id: str, attempt_id: str,
) -> None:
    """Import original foreground receipts under their application continuity lease."""
    lease = await JsonFileApplicationContinuityStoreV1(root).acquire(
        application_id=application_id, owner_epoch=attempt_id,
    )
    try:
        record = await lease.load()
        if record is None or record.managed_service_id == service_id:
            return
        if record.managed_service_id != _foreground_service_id(root):
            raise ManagedStorageError("conflict")
        migrated = await asyncio.to_thread(import_record, record)
        await lease.commit(expected_revision=record.record_revision, record=migrated)
    finally:
        await lease.close()


class ForegroundNamedMuxProvisioner:
    """Fenced process-local admission for named Mux continuity and replay."""

    def __init__(self, application_root: Path, *, application_id: str) -> None:
        self.service = _foreground_service_id(application_root)
        self.instance = token_hex(16)
        self.fenced = False
        self.issued: dict[str, ManagedMuxCreateV1] = {}
        self.binding = ManagedMuxServiceBindingV1(
            application_id, self.service, self.instance, self.prepare,
            ensure_named=self.ensure_named,
        )

    def fence(self) -> None:
        self.fenced = True

    def prepare(self, request: ManagedMuxCreateV1) -> _ForegroundMuxAdmission:
        if self.fenced or self.issued.get(request.operation_id) != request:
            raise ValueError("foreground_mux_not_admitted")
        return _ForegroundMuxAdmission(self, request)

    async def ensure_named(self, name: str, commit: CommitMux) -> None:
        operation = sha256(("foreground-named-mux/v1:" + name).encode()).hexdigest()[:32]
        request = self.issued.setdefault(operation, ManagedMuxCreateV1(
            self.service, self.instance, operation, name, token_hex(32),
        ))
        await commit(request)


async def run_foreground_named_mux_application(
    home: Path,
    state: Path,
    *,
    application_id: str,
    endpoint: str,
    session_root: Path,
    make_application: Callable[..., _ManagedApplicationT],
    make_launch: Callable[..., _ManagedLocalLaunchT],
    make_command: Callable[[_ManagedLocalLaunchT], _LocalApplicationStartup],
) -> None:
    """Prepare the launch and retain its named Mux owner through shutdown."""
    connections = state / "connections"
    for directory in (home, state, connections):
        prepare_private_directory_chain(directory)
    application = state / "application"
    provisioner = ForegroundNamedMuxProvisioner(application, application_id=application_id)
    launch = make_launch(
        make_application(home, application, application_id, session_root),
        connections, endpoint, session_discovery=True,
        instance_id=provisioner.instance, managed_mux=provisioner.binding,
    )
    command = make_command(launch)

    def ready() -> None:
        publish_local_service_endpoint(state / "endpoint.json", {
            "pid": os.getpid(), "instanceId": provisioner.instance,
            "recordRoot": str(connections),
        })

    await command.run_under_service_manager(
        ready=ready, include_interrupt=True, fence_external_admission=provisioner.fence,
    )


def run_foreground_named_mux_entry(
    *, description: str | None, run_host: Callable[[Path], Coroutine[object, object, None]],
) -> None:
    """Parse the installed foreground command and run its service lifetime."""
    argparse.ArgumentParser(description=description).parse_args()
    asyncio.run(run_host(resolve_platform_home()))


@dataclass(frozen=True)
class _LocalLaunchFields:
    __slots__ = ()

    application: object
    connection_root: Path = field(repr=False)
    endpoint: str
    session_discovery: bool = field(default=False, kw_only=True)


class _LocalLaunchFacts(Protocol):
    """Only facts consumed by the shared local application lifetime."""

    @property
    def connection_root(self) -> Path: ...

    @property
    def endpoint(self) -> str: ...

    @property
    def session_discovery(self) -> bool: ...

    @property
    def scopes(self) -> tuple[LocalRecordScopeV1, ...]: ...


class _ExplicitLocalLaunch(_LocalLaunchFacts, Protocol):
    @property
    def application(self) -> _ScopedForegroundLaunch[CanonicalTranscriptScope]: ...


def _explicit_local_scopes(launch: _ExplicitLocalLaunch) -> tuple[LocalRecordScopeV1, ...]:
    return tuple(
        LocalRecordScopeV1(scope.scope, scope.fingerprint)
        for scope in launch.application.scopes
    )


def _describe_explicit_local_launch(launch: _ExplicitLocalLaunch) -> dict[str, object]:
    profile = (
        AppConnectionProfileV1.LOCAL_DISCOVERY if launch.session_discovery else AppConnectionProfileV1.LOCAL
    )
    return {**launch.application.describe(profile=profile), "endpoint": launch.endpoint}


class _ManagedApplicationLaunch(Protocol):
    __dataclass_fields__: ClassVar[dict[str, Field[Any]]]

    @property
    def host_root(self) -> Path: ...

    @property
    def application_root(self) -> Path: ...

    @property
    def application_id(self) -> str: ...

    @property
    def session_root(self) -> Path: ...

    @property
    def store_state_root(self) -> Path | None: ...


class _ManagedLocalLaunch(_LocalLaunchFacts, Protocol):
    __dataclass_fields__: ClassVar[dict[str, Field[Any]]]

    @property
    def application(self) -> _ManagedApplicationLaunch: ...

    @property
    def instance_id(self) -> str | None: ...

    @property
    def app_tunnel(self) -> LocalConnectionRecordV1 | None: ...

    @property
    def managed_mux(self) -> ManagedMuxServiceBindingV1 | None: ...


_LocalLaunchT = TypeVar("_LocalLaunchT", bound=_LocalLaunchFacts)
_ManagedApplicationT = TypeVar("_ManagedApplicationT", bound=_ManagedApplicationLaunch)
_ManagedLocalLaunchT = TypeVar("_ManagedLocalLaunchT", bound=_ManagedLocalLaunch)


def _prepare_managed_local_launch(
    invocation: ManagedChildInvocationV1, *, product_id: str, application_id: str,
    endpoint: str, session_root: Path, session_discovery: bool, store_state_root: Path | None,
    managed_mux: ManagedMuxServiceBindingV1 | None,
    make_application: Callable[..., _ManagedApplicationT],
    make_local_launch: Callable[..., _ManagedLocalLaunchT],
) -> _ManagedLocalLaunchT:
    """Admit the original invocation before deriving local Session and tunnel facts."""
    _require_managed_product_invocation(invocation, product_id)
    if managed_mux is not None and (
        type(managed_mux) is not ManagedMuxServiceBindingV1
        or managed_mux.service_id != invocation.service.service_id
        or managed_mux.instance_id != invocation.instance.instance_id
        or managed_mux.application_id != application_id
    ):
        raise ManagedContractError()
    paths = _resolve_managed_invocation_paths(invocation)
    application = make_application(
        Path(invocation.service.host_root), Path(paths.application), application_id, session_root,
        store_state_root=store_state_root,
    )
    require_separate_managed_session_storage(
        invocation, session_root, store_state_root=application.store_state_root,
    )
    home = Path(invocation.namespace.platform_home)
    tunnel = read_app_tunnel_record(home) if invocation.service.host_root == str(home) else None
    return make_local_launch(
        application, Path(paths.connection), endpoint, session_discovery=session_discovery,
        instance_id=invocation.instance.instance_id, managed_mux=managed_mux, app_tunnel=tunnel,
    )


def _prepare_explicit_managed_local_launch(
    invocation: ManagedChildInvocationV1, *, product_id: str, application_id: str,
    endpoint: str, cwd_sessions: Path, home_sessions: Path, session_discovery: bool,
    make_application: Callable[[Path, Path, str, Path, Path], object],
    make_local_launch: Callable[..., _LocalLaunchT],
) -> _LocalLaunchT:
    """Build the explicit local launch, then check its original Session roots."""
    _require_managed_product_invocation(invocation, product_id)
    paths = _resolve_managed_invocation_paths(invocation)
    launch = make_local_launch(
        make_application(
            Path(invocation.service.host_root), Path(paths.application), application_id,
            cwd_sessions, home_sessions,
        ),
        Path(paths.connection), endpoint, session_discovery=session_discovery,
    )
    require_separate_managed_session_storage(invocation, cwd_sessions, home_sessions)
    return launch


def _validate_local_launch(
    launch: _LocalLaunchFacts,
    *,
    host_root: Path,
    durable_roots: tuple[Path, ...],
    application_id: str,
    product_id: str,
    root_error: str,
    overlap_error: str,
    admission_state: Path | None = None,
    instance: str | None = None,
    mux_management: bool = False,
) -> None:
    """Validate private connection roots before projecting the closed listener record."""
    root = launch.connection_root
    if (
        not isinstance(root, Path)
        or not root.is_absolute()
        or root != root.resolve()
        or not root.parent.is_dir()
        or host_root.is_relative_to(root)
    ):
        raise ValueError(root_error)
    if any(_overlaps(root, durable) for durable in durable_roots):
        raise ValueError(overlap_error)
    if admission_state is not None and _overlaps(root, admission_state):
        raise ValueError("managed connection and store admission state must be separate")
    LocalConnectionRecordV1(
        endpoint=launch.endpoint, application_id=application_id, product_id=product_id,
        instance="0" * 32 if instance is None else instance, key=bytes(32), port=1,
        scopes=launch.scopes, mux_management=mux_management,
    )


def _validate_explicit_local_launch(
    launch: _ExplicitLocalLaunch, *,
    application_type: type[_ScopedForegroundLaunch[CanonicalTranscriptScope]], product_id: str,
) -> None:
    """Admit the private listener against the exact foreground application."""
    if type(launch.session_discovery) is not bool:
        raise TypeError("invalid discovery activation")
    application = launch.application
    if type(application) is not application_type:
        raise ValueError("invalid private connection root")
    _validate_local_launch(
        launch, host_root=application.workspace,
        durable_roots=(application.application_root, application.cwd_sessions, application.home_sessions),
        application_id=application.application_id, product_id=product_id,
        root_error="invalid private connection root",
        overlap_error="connection and durable roots must be separate",
    )


def _validate_managed_local_launch(
    launch: _ManagedLocalLaunch,
    *,
    application_type: type[_ManagedApplicationLaunch],
    product_id: str,
) -> None:
    mux = launch.managed_mux
    if mux is not None and (
        type(mux) is not ManagedMuxServiceBindingV1
        or mux.application_id != launch.application.application_id
        or mux.instance_id != launch.instance_id
    ):
        raise ValueError("managed Mux binding must match launch identity")
    application = launch.application
    if type(application) is not application_type or type(launch.session_discovery) is not bool:
        raise ValueError("invalid managed connection root")
    _validate_local_launch(
        launch,
        host_root=application.host_root,
        durable_roots=(
            application.application_root,
            *_session_storage_roots(application.session_root),
        ),
        application_id=application.application_id,
        product_id=product_id,
        root_error="invalid managed connection root",
        overlap_error="managed connection and Session authority must be separate",
        admission_state=application.store_state_root,
        instance=launch.instance_id,
        mux_management=True,
    )


def _legacy_foreground_application_root(
    state_root: Path, managed_root: Path, *, application_id: str, marker_name: str,
) -> Path | None:
    """Select retained foreground state before adopting its continuity receipts."""
    if not (state_root / marker_name).exists():
        return None
    legacy = state_root / "application"
    if not (legacy.exists() or legacy.is_symlink()):
        return None
    if legacy != legacy.resolve() or not legacy.is_dir():
        raise ManagedStorageError("unavailable")
    continuity = managed_root / f"{application_id}.json"
    if continuity.exists() or continuity.is_symlink():
        raise ManagedStorageError("conflict")
    return legacy


@dataclass(frozen=True, slots=True)
class LegacyForegroundApplicationCutover:
    """Use one legacy deployment identity for start admission and continuity."""

    state_directory: str
    marker_name: str
    job_label_prefix: str
    application_id: str

    def require_stopped(
        self, home: Path, *, job_factory: Callable[[str], LaunchdUserJob],
        failure: Callable[[str], Exception],
    ) -> None:
        require_stopped_legacy_user_job(
            home / self.state_directory / self.marker_name,
            make_label=lambda: self.job_label_prefix + _foreground_service_id(home)[:20],
            job_factory=job_factory, failure=failure,
        )

    def application_root(self, home: Path, managed_root: Path) -> Path | None:
        return _legacy_foreground_application_root(
            home / self.state_directory, managed_root,
            application_id=self.application_id, marker_name=self.marker_name,
        )


def _prepare_managed_local_child(
    *,
    profile: InstalledManagedLaunchProfile,
    make_launch: Callable[..., _ManagedLocalLaunchT],
    make_command: Callable[..., ManagedChildApplicationPortV1],
    load_legacy_root: Callable[[], Callable[[Path, Path], Path | None]],
) -> ManagedChildApplicationPreparation:
    """Bind the managed launch and capture to the child's admitted bootstrap."""

    def prepare(
        invocation: ManagedChildInvocationV1,
        session_root: Path,
        bootstrap: ManagedChildBootstrapV1,
        deadline: float,
    ) -> Callable[[], ManagedChildApplicationPortV1]:
        launch = make_launch(
            invocation, application_id=profile.application_id, endpoint=profile.endpoint,
            session_root=session_root, session_discovery=True,
            store_state_root=Path(invocation.namespace.platform_home) / "state/session-stores",
            managed_mux=bootstrap.managed_mux_binding(application_id=profile.application_id),
        )
        if sys.platform == "darwin":
            legacy = load_legacy_root()(launch.application.host_root, launch.application.application_root)
            if legacy is not None:
                asyncio.run(import_foreground_continuity(
                    legacy, partial(bootstrap.import_foreground_muxes, deadline=deadline),
                    application_id=profile.application_id, service_id=invocation.service.service_id,
                    attempt_id=invocation.attempt_id,
                ))
                launch = replace(launch, application=replace(
                    launch.application, application_root=legacy,
                    store_state_root=legacy.parent / "session-stores",
                ))
        return partial(
            make_command, launch,
            output_capture_factory=bootstrap.output_capture_factory(deadline=deadline),
        )

    return prepare


class _ApplicationAttempt(Protocol):
    async def open(self) -> HostedApplicationContinuityRuntimeV1: ...
    async def close(self) -> None: ...


class _LocalApplicationStartup(_LocalStartup):
    """Own an application attempt until its existing local deployment adopts it.

    This is the same command instance and retained tasks, never a second owner.
    Product subclasses select launch facts, attempt construction and root policy.
    """

    _launch: _LocalLaunchFacts
    _directory: LocalConnectionDirectoryV1
    _attempt: _ApplicationAttempt
    _output_capture_factory: ManagedOutputCaptureFactory | None = None
    _uses_managed_launch = False
    _session_execution = False
    _launch_type: ClassVar[type[_LocalLaunchFacts]]
    _invalid_launch: ClassVar[str]

    _budget_exceeds_bound: ClassVar[str]

    _make_attempt: ClassVar[staticmethod[..., _ApplicationAttempt]]

    def __init__(
        self,
        launch: _LocalLaunchFacts,
        *,
        model: Model | ModelSelection | None = None,
        stream_fn: StreamFn | None = None,
        tools: list[ToolDefinition] | None = None,
        startup_timeout: float = 30.0,
        settlement_timeout: float = 30.0,
        output_capture_factory: ManagedOutputCaptureFactory | None = None,
        package_product_runtime_factory_for_session: Callable[..., PackageProductRuntimeFactoryPort] | None = None,
    ) -> None:
        if output_capture_factory is not None and not self._uses_managed_launch:
            raise TypeError("output capture requires a managed local launch")
        self._initialize_local_application(
            launch, startup_timeout=startup_timeout, settlement_timeout=settlement_timeout,
            capture_factory=output_capture_factory,
            model=model, stream_fn=stream_fn, tools=tools,
            package_product_runtime_factory_for_session=package_product_runtime_factory_for_session,
        )

    def _initialize_local_application(
        self, launch: _LocalLaunchFacts, *, startup_timeout: float, settlement_timeout: float,
        capture_factory: ManagedOutputCaptureFactory | None = None,
        **session: Unpack[_ContinuitySessionInputs],
    ) -> None:
        if type(launch) is not self._launch_type:
            raise TypeError(self._invalid_launch)
        require_budget = partial(_require_budget, exceeds_bound=self._budget_exceeds_bound)
        for timeout in (startup_timeout, settlement_timeout):
            require_budget(timeout)
        self._launch = launch
        self._managed_launch = cast(_ManagedLocalLaunch, launch) if self._uses_managed_launch else None
        self._require_launch_budget = require_budget
        self._output_capture_factory = capture_factory
        self._directory = LocalConnectionDirectoryV1(launch.connection_root)
        make_attempt = type(self)._make_attempt
        if self._managed_launch is None:
            self._attempt = make_attempt(
                cast(_ExplicitLocalLaunch, launch).application,
                session_discovery=launch.session_discovery,
                owned_transcripts=True,
                **session,
            )
        else:
            self._attempt = make_attempt(
                self._managed_launch.application,
                session_discovery=launch.session_discovery,
                managed_mux=self._managed_launch.managed_mux,
                output_capture_factory=self._output_capture_factory,
                **session,
            )
        super().__init__(startup_timeout, settlement_timeout)
        self._application: HostedApplicationContinuityRuntimeV1 | None = None
        self._local: local.HostedLocalRuntimeV1 | None = None

    def _startup_accepting(self) -> bool:
        return self._local is not None and self._local.accepting

    def _prepare_session_roots(self) -> None:
        if self._managed_launch is None:
            from .integrations._foreground_launch import (
                prepare_scoped_foreground_session_roots,
            )

            prepare_scoped_foreground_session_roots(
                cast(_ExplicitLocalLaunch, self._launch).application,
            )

    @property
    def cleanup_pending(self) -> bool:
        if not self._settled:
            return True
        capture = self._output_capture_factory
        return capture is not None and not capture.settled

    async def _start_once(self) -> None:
        self._remaining_startup()
        await asyncio.to_thread(self._prepare_session_roots)
        self._remaining_startup()
        self._application = await self._attempt.open()
        self._remaining_startup()
        managed = self._managed_launch
        self._local = local.HostedLocalRuntimeV1(
            self._application,
            self._directory,
            self._launch.endpoint,
            scopes=self._launch.scopes,
            settlement_timeout=self._timeout,
            session_discovery=self._launch.session_discovery,
            session_execution=self._session_execution,
            connection_instance=managed.instance_id if managed is not None else None,
            mux_management=managed is not None and managed.managed_mux is not None,
            app_tunnel=managed.app_tunnel if managed is not None else None,
        )
        self._application = None  # AppHost has adopted both application and directory.
        await self._local.prepare(deadline=self._startup_deadline)
        self._remaining_startup()
        self._prepared = True

    async def _activate_once(self) -> None:
        self._remaining_startup()
        assert self._local is not None
        await self._local.activate()
        self._remaining_startup()

    async def wait_closed(self) -> None:
        if self._local is None:
            raise HostedApplicationError(f"{self._startup_error_prefix}_not_ready")
        await self._local.wait_closed()
        await self.close()

    async def run(self, *, ready: Callable[[], None] | None = None) -> None:
        try:
            await self.start()
            if ready is not None:
                ready()
            await self.wait_closed()
        finally:
            await self.close()

    async def run_under_service_manager(
        self, *, ready: Callable[[], None], include_interrupt: bool = False,
        fence_external_admission: Callable[[], None] | None = None,
    ) -> None:
        """Fence this startup on native stop and settle its original owner."""
        task = asyncio.current_task()
        assert task is not None
        stopping = False

        def stop() -> None:
            nonlocal stopping
            if stopping and not include_interrupt:
                return
            stopping = True
            if fence_external_admission is not None:
                fence_external_admission()
            self.fence()
            task.cancel()

        with foreground_stop_signals(stop, include_interrupt=include_interrupt):
            try:
                await self.run(ready=ready)
            except asyncio.CancelledError:
                if not stopping:
                    raise
                if fence_external_admission is None:
                    await self.close()
            finally:
                if fence_external_admission is not None:
                    fence_external_admission()
                    await self.close()

    async def close(self, *, retry_timeout: float | None = None) -> None:
        if retry_timeout is not None:
            self._require_launch_budget(retry_timeout)
        if not self._settled:
            self.fence()
            if self._deadline is None:
                self._deadline = asyncio.get_running_loop().time() + self._timeout
            await asyncio.shield(
                self._schedule_close(lambda: self._close_once(retry_timeout), retry_timeout)
            )
        if self._output_capture_factory is not None:
            await self._output_capture_factory.close()

    def fence(self) -> None:
        """Revoke startup and client admission without creating a cleanup task."""
        self._closing = True
        if self._local is not None:
            # Fence lower-level activation before scheduling our close task.
            # An already queued activate must not publish in the intervening turn.
            self._local.fence()

    async def _close_once(self, retry_timeout: float | None) -> None:
        assert self._deadline is not None
        if self._local is not None:
            # Do not await the outer startup task first: it can itself be
            # waiting for this adopted deployment's start/close settlement.
            await self._local.close(retry_timeout=retry_timeout)
        await self._wait_for_startup_settlement(self._deadline)
        if self._local is None:
            self._directory.close()
            await self._phase(
                "application",
                self._application.close
                if self._application is not None
                else self._attempt.close,
            )
        self._settled = True

    async def _phase(
        self, name: str, operation: Callable[[], Coroutine[object, object, None]]
    ) -> None:
        assert self._deadline is not None
        await self._run_local_phase(name, operation, self._deadline)

    async def _wait_for_phase(self, task: asyncio.Task[None], deadline: float) -> None:
        await _wait(task, deadline, error_prefix=self._startup_error_prefix)
